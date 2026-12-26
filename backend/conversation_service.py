
import asyncio
import hashlib
import re

from datetime import datetime, timezone
from uuid import uuid4
from localization import localize_reply
from sqlalchemy import select

from database import SessionLocal

from models import (
    Shipment,
    NDREvent,
    Conversation,
    Message,
    AuditLog
)

from tms_client import TMSClient
from agent import NDRAgent
from action_service import ActionService

from schemas import (
    AgentResponse,
    Intent,
    AddressDetails
)

from state_machine import (
    ConversationContext,
    ConversationStateMachine,
    CONFIRM_WORDS,
    CANCEL_WORDS
)

from safety import normalize_text, is_opt_out


# ==========================================================
# IN-MEMORY SESSION MANAGEMENT
# ==========================================================

SESSION_KEYS = {}
SESSION_LOCKS = {}


class ConversationNotFound(Exception):
    pass


# ==========================================================
# CONVERSATION SERVICE
# ==========================================================

class ConversationService:

    def __init__(self):

        self.machine = ConversationStateMachine()


    # ======================================================
    # TENANT ISOLATION
    # ======================================================

    @staticmethod
    def tenant_scope(api_key):

        return hashlib.sha256(
            api_key.encode("utf-8")
        ).hexdigest()


    # ======================================================
    # LANGUAGE NORMALIZATION
    # ======================================================

    @staticmethod
    def normalize_language(language):

        mapping = {
            "english": "en",
            "en": "en",
            "hindi": "hi",
            "hi": "hi",
            "hinglish": "hinglish",
            "tamil": "ta",
            "ta": "ta"
        }

        return mapping.get(
            str(language or "en").lower(),
            "en"
        )


    # ======================================================
    # AUDIT LOGGING
    # ======================================================

    @staticmethod
    def audit(
        db,
        shipment_id,
        event_type,
        details
    ):

        db.add(
            AuditLog(
                shipment_id=shipment_id,
                event_type=event_type,
                masked_details=details
            )
        )


    # ======================================================
    # START CONVERSATION
    # ======================================================

    async def start_conversation(
        self,
        awb,
        api_key
    ):

        scope = self.tenant_scope(api_key)

        tms = TMSClient(api_key=api_key)

        try:

            shipment_data = await tms.get_shipment(
                awb
            )

            ndr_response = await tms.get_ndr_events(
                status="open",
                awb=awb
            )

        finally:

            await tms.close()

        events = ndr_response.get("data", [])

        if not events:

            raise ConversationNotFound(
                "No open NDR found for this shipment."
            )

        event = events[0]

        reason = event.get(
            "reason_code",
            "CUSTOMER_NOT_REACHABLE"
        )

        language = self.normalize_language(
            event.get("language", "en")
        )

        agent = NDRAgent()

        try:

            initial_message = agent.initial_message(
                reason,
                language
            )

        finally:

            await agent.close()

        with SessionLocal() as db:

            shipment = db.scalar(
                select(Shipment).where(
                    Shipment.awb == awb,
                    Shipment.tenant_scope == scope
                )
            )

            if shipment is None:

                shipment = Shipment(
                    tenant_scope=scope,
                    awb=awb
                )

                db.add(shipment)
                db.flush()

            shipment.brand = shipment_data.get(
                "brand"
            )

            shipment.status = shipment_data.get(
                "status"
            )

            shipment.payment_mode = shipment_data.get(
                "payment_mode"
            )

            shipment.cod_amount = shipment_data.get(
                "cod_amount"
            )

            shipment.opted_out = bool(
                shipment.opted_out
                or shipment_data.get(
                    "opted_out",
                    False
                )
            )

            ndr_id = str(event["ndr_id"])

            ndr = db.scalar(
                select(NDREvent).where(
                    NDREvent.shipment_id == shipment.id,
                    NDREvent.ndr_id == ndr_id
                )
            )

            if ndr is None:

                ndr = NDREvent(
                    shipment_id=shipment.id,
                    ndr_id=ndr_id,
                    reason_code=reason,
                    status="open"
                )

                db.add(ndr)
                db.flush()

            conversation = Conversation(
                shipment_id=shipment.id,
                ndr_event_id=ndr.id,
                language=language,
                state=(
                    "opted_out"
                    if shipment.opted_out
                    else "started"
                ),
                status=(
                    "closed"
                    if shipment.opted_out
                    else "active"
                ),
                context={}
            )

            db.add(conversation)
            db.flush()

            conversation_id = conversation.id

            messages = []

            if not shipment.opted_out:

                db.add(
                    Message(
                        conversation_id=conversation_id,
                        role="assistant",
                        text=initial_message
                    )
                )

                messages.append({
                    "text": initial_message
                })

            self.audit(
                db,
                shipment.id,
                "conversation_started",
                {
                    "conversation_id": conversation_id,
                    "reason": reason,
                    "language": language
                }
            )

            db.commit()

        SESSION_KEYS[conversation_id] = api_key

        return {
            "conversation_id": conversation_id,
            "messages": messages
        }


    # ======================================================
    # STRUCTURED ADDRESS PARSING
    # ======================================================

    @staticmethod
    def parse_address(text):

        fields = {}

        allowed_fields = {
            "line1",
            "landmark",
            "city",
            "pincode"
        }

        for part in re.split(r"[\n;]+", text):

            if ":" not in part:
                continue

            key, value = part.split(":", 1)

            key = key.strip().lower()
            value = value.strip()

            if key in allowed_fields:

                fields[key] = value

        try:

            address = AddressDetails.model_validate(
                fields
            )

            return address.model_dump()

        except ValueError:

            return None


    # ======================================================
    # PINCODE SERVICEABILITY VALIDATION
    # ======================================================

    async def check_address_serviceability(
        self,
        api_key,
        pincode
    ):

        tms = TMSClient(api_key=api_key)

        try:

            result = await tms.check_pincode(
                pincode
            )

            if not isinstance(result, dict):

                return False, (
                    "We could not verify your pincode "
                    "right now. Please try again."
                )

            if result.get("valid") is not True:

                return False, (
                    "The provided pincode is invalid. "
                    "Please enter a valid pincode."
                )

            if result.get("serviceable") is not True:

                return False, (
                    "This pincode is not serviceable. "
                    "Please provide a serviceable "
                    "delivery address."
                )

            return True, (
                "Pincode is serviceable."
            )

        except Exception:

            return False, (
                "We could not verify your pincode "
                "right now. Please try again."
            )

        finally:

            await tms.close()


    # ======================================================
    # STORE SAFE VALIDATION RESPONSE
    # ======================================================

    def validation_response(
        self,
        conversation_id,
        reply,
        event_type
    ):

        with SessionLocal() as db:

            conversation = db.get(
                Conversation,
                conversation_id
            )

            if conversation is None:

                raise ConversationNotFound()

            reply = localize_reply(
                reply,
                conversation.language
            )

            if conversation.contacted_at is None:

                conversation.contacted_at = datetime.now(
                    timezone.utc
                )

            db.add(
                Message(
                    conversation_id=conversation_id,
                    role="customer",
                    text="[Address validation request]"
                )
            )

            db.add(
                Message(
                    conversation_id=conversation_id,
                    role="assistant",
                    text=reply
                )
            )

            self.audit(
                db,
                conversation.shipment_id,
                event_type,
                {
                    "state": conversation.state
                }
            )

            db.commit()

        return {
            "messages": [
                {
                    "text": reply
                }
            ]
        }


    # ======================================================
    # PROCESS CUSTOMER MESSAGE
    # ======================================================

    async def process_message(
        self,
        conversation_id,
        customer_text
    ):

        if conversation_id not in SESSION_KEYS:

            raise ConversationNotFound(
                "Conversation session is unavailable."
            )

        lock = SESSION_LOCKS.setdefault(
            conversation_id,
            asyncio.Lock()
        )

        async with lock:

            return await self._process_message(
                conversation_id,
                customer_text
            )


    # ======================================================
    # INTERNAL MESSAGE PROCESSING
    # ======================================================

    async def _process_message(
        self,
        conversation_id,
        customer_text
    ):

        api_key = SESSION_KEYS[conversation_id]

        scope = self.tenant_scope(api_key)

        with SessionLocal() as db:

            conversation = db.get(
                Conversation,
                conversation_id
            )

            if conversation is None:

                raise ConversationNotFound()

            shipment = db.get(
                Shipment,
                conversation.shipment_id
            )

            if (
                shipment is None
                or shipment.tenant_scope != scope
            ):

                raise ConversationNotFound()

            ndr = db.get(
                NDREvent,
                conversation.ndr_event_id
            )

            reason = ndr.reason_code

            language = conversation.language

            stored_context = (
                conversation.context or {}
            )

            context = ConversationContext(
                state=conversation.state,
                language=language,
                pending_action=stored_context.get(
                    "pending_action"
                ),
                payload=stored_context.get(
                    "payload",
                    {}
                )
            )

            if shipment.opted_out:

                return {
                    "messages": []
                }

        normalized = normalize_text(
            customer_text
        )


        # ==================================================
        # PRIORITY 1: STOP / OPT-OUT
        # ==================================================

        if is_opt_out(customer_text):

            analysis = AgentResponse(
                language=language,
                intent=Intent.OPT_OUT,
                reply="Opt-out request received."
            )

            result = self.machine.process(
                context,
                customer_text,
                analysis
            )


        # ==================================================
        # PRIORITY 2: HUMAN ASSISTANCE
        # ==================================================

        elif self.is_human_request(customer_text):

            analysis = AgentResponse(
                language=language,
                intent=Intent.HUMAN_HELP,
                reply="Human assistance requested."
            )

            result = self.machine.process(
                context,
                customer_text,
                analysis
            )


        # ==================================================
        # PRIORITY 3: ADDRESS COLLECTION
        # ==================================================

        elif (
            context.pending_action == "address"
            and context.state == "collecting_details"
            and normalized not in CANCEL_WORDS
        ):

            address = self.parse_address(
                customer_text
            )

            if address is None:

                return self.validation_response(
                    conversation_id,
                    (
                        "Please enter your address using:\n"
                        "line1: ...\n"
                        "landmark: ...\n"
                        "city: ...\n"
                        "pincode: ..."
                    ),
                    "invalid_address_format"
                )

            # Check actual TMS serviceability.

            serviceable, validation_message = (
                await self.check_address_serviceability(
                    api_key,
                    address["pincode"]
                )
            )

            if not serviceable:

                return self.validation_response(
                    conversation_id,
                    validation_message,
                    "address_serviceability_rejected"
                )

            analysis = AgentResponse(
                language=language,
                intent=Intent.UPDATE_ADDRESS,
                reply="Address details received."
            )

            result = self.machine.submit_address(
                context,
                address
            )


        # ==================================================
        # PRIORITY 4: CUSTOMER CONFIRMATION / AI ANALYSIS
        # ==================================================

        else:

            if normalized in CONFIRM_WORDS:

                # Recheck address serviceability immediately
                # before executing a confirmed address update.

                if (
                    context.state == "awaiting_confirmation"
                    and context.pending_action == "address"
                ):

                    pincode = context.payload.get(
                        "pincode"
                    )

                    if not pincode:

                        return self.validation_response(
                            conversation_id,
                            "Address details are incomplete. "
                            "Reply NO and enter your address again.",
                            "address_confirmation_invalid"
                        )

                    serviceable, validation_message = (
                        await self.check_address_serviceability(
                            api_key,
                            pincode
                        )
                    )

                    if not serviceable:

                        return self.validation_response(
                            conversation_id,
                            validation_message
                            + " Reply NO to change your address.",
                            "address_confirmation_rejected"
                        )

                analysis = AgentResponse(
                    language=language,
                    intent=Intent.CONFIRM,
                    reply="Confirmation received."
                )

            elif normalized in CANCEL_WORDS:

                analysis = AgentResponse(
                    language=language,
                    intent=Intent.CANCEL,
                    reply="Cancellation received."
                )

            else:

                agent = NDRAgent()

                try:

                    analysis = await agent.analyze(
                        customer_message=customer_text,
                        reason=reason,
                        language=language,
                        state=context.state
                    )

                finally:

                    await agent.close()

            result = self.machine.process(
                context,
                customer_text,
                analysis
            )


        # ==================================================
        # PERSIST CONVERSATION STATE
        # ==================================================

        request_id = str(uuid4())

        with SessionLocal() as db:

            conversation = db.get(
                Conversation,
                conversation_id
            )

            conversation.state = result.state

            conversation.language = (
                analysis.language.value
            )

            conversation.context = {
                "pending_action": context.pending_action,
                "payload": context.payload
            }

            if conversation.contacted_at is None:

                conversation.contacted_at = datetime.now(
                    timezone.utc
                )

            if result.state == "escalated":

                conversation.human_takeover = True

                conversation.status = "escalated"

            elif result.state == "closed":

                conversation.status = "closed"

            # Do not store raw customer messages in the
            # conversation transcript.

            db.add(
                Message(
                    conversation_id=conversation_id,
                    role="customer",
                    text=(
                        "[Customer intent: "
                        + analysis.intent.value
                        + "]"
                    )
                )
            )

            self.audit(
                db,
                conversation.shipment_id,
                "customer_message_processed",
                {
                    "intent": analysis.intent.value,
                    "state": result.state
                }
            )

            db.commit()


        # ==================================================
        # EXECUTE CONFIRMED TMS ACTION
        # ==================================================

        reply = result.reply

        if result.action:

            tms = TMSClient(api_key=api_key)

            actions = ActionService(tms)

            try:

                action_id = actions.create_action(
                    conversation_id=conversation_id,
                    action_type=result.action,
                    payload=result.payload,
                    request_id=request_id
                )

                execution = await actions.execute_action(
                    action_id,
                    scope
                )

                if execution["success"]:

                    replies = {

                        "reattempt": (
                            "Your delivery has been "
                            "rescheduled."
                        ),

                        "address": (
                            "Your corrected address has "
                            "been updated."
                        ),

                        "payment_mode": (
                            "Your request to switch to "
                            "prepaid has been recorded. "
                            "Payment is pending."
                        ),

                        "rto": (
                            "Your return request has "
                            "been recorded."
                        ),

                        "opt_out": (
                            "Your opt-out request has "
                            "been recorded."
                        )
                    }

                    reply = replies[result.action]

                else:

                    reply = (
                        "Your request has been recorded, "
                        "but the TMS update could not "
                        "yet be confirmed."
                    )

            finally:

                await tms.close()
                reply = localize_reply(
                             reply,
                       analysis.language.value
                         )                    

        reply = localize_reply(
            reply,
            analysis.language.value
        )

        # ==================================================
        # STORE ASSISTANT RESPONSE
        # ==================================================

        with SessionLocal() as db:

            conversation = db.get(
                Conversation,
                conversation_id
            )

            if reply:

                db.add(
                    Message(
                        conversation_id=conversation_id,
                        role="assistant",
                        text=reply
                    )
                )

            if conversation.state in {
                "resolved",
                "opted_out",
                "closed"
            }:

                conversation.context = {}

            self.audit(
                db,
                conversation.shipment_id,
                "conversation_state_updated",
                {
                    "state": conversation.state,
                    "action": result.action
                }
            )

            db.commit()

        if reply:

            return {
                "messages": [
                    {
                        "text": reply
                    }
                ]
            }

        return {
            "messages": []
        }


    # ======================================================
    # HUMAN ASSISTANCE DETECTION
    # ======================================================

    @staticmethod
    def is_human_request(text):

        from safety import is_human_help

        return is_human_help(text)
