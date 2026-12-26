from datetime import datetime, timezone, date
from uuid import uuid4

from sqlalchemy import select

from database import SessionLocal
from models import TMSAction, Conversation, Shipment
from schemas import AddressDetails
from validators import (
    validate_delivery_date,
    validate_delivery_slot
)


class ActionService:

    SUPPORTED_ACTIONS = {
        "reattempt",
        "address",
        "payment_mode",
        "rto",
        "opt_out"
    }

    def __init__(self, tms_client):
        self.tms = tms_client

    @staticmethod
    def validate_payload(action_type, payload):

        if action_type == "reattempt":

            delivery_date = date.fromisoformat(
                payload["date"]
            )

            valid, message = validate_delivery_date(
                delivery_date
            )

            if not valid:
                raise ValueError(message)

            valid, message = validate_delivery_slot(
                payload["slot"]
            )

            if not valid:
                raise ValueError(message)

        elif action_type == "address":

            AddressDetails.model_validate(payload)

        elif action_type == "payment_mode":

            if payload.get("mode") != "prepaid":
                raise ValueError(
                    "Only prepaid switching is supported."
                )

        elif action_type == "rto":

            if not payload.get("reason"):
                raise ValueError("RTO reason is required.")

        elif action_type == "opt_out":

            if payload:
                raise ValueError(
                    "Opt-out payload must be empty."
                )

        else:
            raise ValueError("Unsupported action type.")

    def create_action(
        self,
        conversation_id,
        action_type,
        payload,
        request_id
    ):

        self.validate_payload(action_type, payload)

        if not request_id:
            raise ValueError("Request ID is required.")

        with SessionLocal() as db:

            conversation = db.get(
                Conversation,
                conversation_id,
                with_for_update=True
            )

            if conversation is None:
                raise ValueError(
                    "Conversation not found."
                )

            key = (
                f"ndr-{conversation_id}-{request_id}"
            )

            existing = db.scalar(
                select(TMSAction).where(
                    TMSAction.idempotency_key == key
                )
            )

            if existing:

                if (
                    existing.action_type != action_type
                    or existing.payload != payload
                ):
                    raise ValueError(
                        "Request ID reused with different payload."
                    )

                return existing.id

            shipment = db.get(
                Shipment,
                conversation.shipment_id
            )

            if shipment is None:
                raise ValueError("Shipment not found.")

            if action_type != "opt_out":

                if shipment.opted_out:
                    raise ValueError(
                        "Customer has opted out."
                    )

                if conversation.state != "executing_action":
                    raise ValueError(
                        "Action requires customer confirmation."
                    )

            else:
                # Persist local opt-out immediately.
                shipment.opted_out = True
                conversation.state = "opted_out"
                conversation.status = "closed"

            action = TMSAction(
                id=str(uuid4()),
                conversation_id=conversation_id,
                action_type=action_type,
                idempotency_key=key,
                payload=dict(payload),
                status="pending",
                attempts=0
            )

            db.add(action)
            db.commit()

            return action.id

    async def dispatch(
        self,
        awb,
        action_type,
        payload,
        idempotency_key
    ):

        if action_type == "reattempt":

            return await self.tms.schedule_reattempt(
                awb=awb,
                date=payload["date"],
                slot=payload["slot"],
                note="Customer confirmed via NDR Rescue AI",
                idempotency_key=idempotency_key
            )

        if action_type == "address":

            return await self.tms.update_address(
                awb=awb,
                address=payload,
                idempotency_key=idempotency_key
            )

        if action_type == "payment_mode":

            return await self.tms.switch_to_prepaid(
                awb=awb,
                idempotency_key=idempotency_key
            )

        if action_type == "rto":

            return await self.tms.confirm_rto(
                awb=awb,
                reason=payload["reason"],
                idempotency_key=idempotency_key
            )

        if action_type == "opt_out":

            return await self.tms.opt_out(
                awb=awb,
                idempotency_key=idempotency_key
            )

        raise ValueError("Unsupported TMS action.")

    async def execute_action(
        self,
        action_id,
        tenant_scope
    ):

        with SessionLocal() as db:

            action = db.get(
                TMSAction,
                action_id,
                with_for_update=True
            )

            if action is None:
                raise ValueError("Action not found.")

            conversation = db.get(
                Conversation,
                action.conversation_id
            )

            shipment = db.get(
                Shipment,
                conversation.shipment_id
            )

            if shipment.tenant_scope != tenant_scope:
                raise ValueError("Action not found.")

            if action.status == "succeeded":

                return {
                    "success": True,
                    "status": "succeeded",
                    "action_id": action.id,
                    "duplicate": True
                }

            if action.status == "processing":

                return {
                    "success": False,
                    "status": "processing",
                    "action_id": action.id
                }

            if (
                shipment.opted_out
                and action.action_type != "opt_out"
            ):

                action.status = "cancelled"
                db.commit()

                return {
                    "success": False,
                    "status": "cancelled",
                    "action_id": action.id
                }

            if action.status not in {
                "pending",
                "needs_reconciliation"
            }:
                raise ValueError("Action cannot be executed.")

            awb = shipment.awb
            action_type = action.action_type
            payload = dict(action.payload)
            key = action.idempotency_key

            # Validate fresh requests again.
            # Uncertain writes must retain the original key
            # and payload for reconciliation.
            if action.status == "pending":
                self.validate_payload(
                    action_type,
                    payload
                )

            action.status = "processing"
            action.attempts += 1

            db.commit()

        # The database transaction is closed
        # before the external API request.
        try:

            await self.dispatch(
                awb,
                action_type,
                payload,
                key
            )

        except Exception:

            # A failed response does not prove
            # that the external write failed.
            with SessionLocal() as db:

                action = db.get(TMSAction, action_id)

                action.status = "needs_reconciliation"

                action.error_message = (
                    "TMS result could not be confirmed."
                )

                db.commit()

            return {
                "success": False,
                "status": "needs_reconciliation",
                "action_id": action_id
            }

        with SessionLocal() as db:

            action = db.get(TMSAction, action_id)

            conversation = db.get(
                Conversation,
                action.conversation_id
            )

            shipment = db.get(
                Shipment,
                conversation.shipment_id
            )

            action.status = "succeeded"

            # Do not store raw TMS responses containing PII.
            action.result = {
                "acknowledged": True,
                "action_type": action_type
            }

            action.error_message = None
            action.completed_at = datetime.now(
                timezone.utc
            )

            if action_type == "opt_out":

                shipment.opted_out = True
                conversation.state = "opted_out"
                conversation.status = "closed"
                conversation.outcome = "opted_out"

            elif not shipment.opted_out:

                conversation.state = "resolved"
                conversation.status = "resolved"
                conversation.outcome = action_type

                conversation.resolved_at = datetime.now(
                    timezone.utc
                )

                if action_type == "payment_mode":
                    shipment.payment_mode = "PREPAID_PENDING"

            db.commit()

        return {
            "success": True,
            "status": "succeeded",
            "action_id": action_id
        }
