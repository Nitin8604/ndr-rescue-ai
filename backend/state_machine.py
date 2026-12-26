from dataclasses import dataclass, field
from datetime import date

from schemas import (
    AgentResponse,
    Intent,
    AddressDetails
)

from validators import (
    validate_delivery_date,
    validate_delivery_slot
)

from safety import (
    normalize_text,
    is_opt_out,
    is_human_help
)


@dataclass
class ConversationContext:
    state: str = "started"
    language: str = "en"
    pending_action: str | None = None
    payload: dict = field(default_factory=dict)


@dataclass
class StateResult:
    reply: str
    state: str
    action: str | None = None
    payload: dict = field(default_factory=dict)


CONFIRM_WORDS = {
    "yes", "confirm", "yes confirm",
    "haan", "ha", "haan confirm",
    "हाँ", "हां", "पुष्टि करें",
    "ஆம்", "உறுதி"
}

CANCEL_WORDS = {
    "no", "cancel", "nahi",
    "नहीं", "रद्द करें",
    "இல்லை", "ரத்து"
}


class ConversationStateMachine:

    @staticmethod
    def result(context, reply, action=None, payload=None):
        return StateResult(
            reply=reply,
            state=context.state,
            action=action,
            payload=dict(payload or {})
        )

    def reset_pending(self, context):
        context.pending_action = None
        context.payload = {}

    def request_confirmation(
        self, context, action, payload, reply
    ):
        context.pending_action = action
        context.payload = dict(payload)
        context.state = "awaiting_confirmation"

        return self.result(context, reply)

    def process(
        self,
        context: ConversationContext,
        customer_message: str,
        analysis: AgentResponse
    ) -> StateResult:

        text = normalize_text(customer_message)

        # Already opted out
        if context.state == "opted_out":
            return self.result(context, "")

        # STOP has priority over other states
        if is_opt_out(customer_message):
            self.reset_pending(context)
            context.state = "opted_out"

            return self.result(
                context,
                "Your opt-out request has been received.",
                action="opt_out"
            )

        # Closed conversations
        if context.state in {"resolved", "closed"}:
            return self.result(context, "")

        # Prevent duplicate action execution
        if context.state == "executing_action":
            return self.result(
                context,
                "Your previous request is being processed."
            )

        # Human assistance
        if (
            is_human_help(customer_message)
            or analysis.intent == Intent.HUMAN_HELP
        ):
            self.reset_pending(context)
            context.state = "escalated"

            return self.result(
                context,
                "Human assistance is required."
            )

        if context.state == "escalated":
            return self.result(context, "")

        # Abusive conversation
        if analysis.intent == Intent.ABUSE:
            self.reset_pending(context)
            context.state = "closed"

            return self.result(
                context,
                "We are ending this conversation. Thank you."
            )

        # Explicit customer confirmation
        if context.state == "awaiting_confirmation":

            if text in CONFIRM_WORDS:

                action = context.pending_action
                payload = dict(context.payload)

                if not action:
                    context.state = "collecting_details"

                    return self.result(
                        context,
                        "Please select a delivery option."
                    )

                if action == "reattempt":

                    try:
                        delivery_date = date.fromisoformat(
                            payload["date"]
                        )
                        slot = payload["slot"]

                    except (KeyError, ValueError, TypeError):
                        self.reset_pending(context)
                        context.state = "collecting_details"

                        return self.result(
                            context,
                            "Please provide a valid date and slot."
                        )

                    valid, message = validate_delivery_date(
                        delivery_date
                    )

                    if not valid:
                        self.reset_pending(context)
                        context.state = "collecting_details"
                        return self.result(context, message)

                    valid, message = validate_delivery_slot(slot)

                    if not valid:
                        self.reset_pending(context)
                        context.state = "collecting_details"
                        return self.result(context, message)

                context.state = "executing_action"

                return self.result(
                    context,
                    "Processing your confirmed request.",
                    action=action,
                    payload=payload
                )

            if text in CANCEL_WORDS:

                self.reset_pending(context)
                context.state = "collecting_details"

                return self.result(
                    context,
                    "Request cancelled. How can we help?"
                )

            if analysis.intent in {
                Intent.RESCHEDULE,
                Intent.UPDATE_ADDRESS,
                Intent.SWITCH_PREPAID,
                Intent.REFUSE
            }:
                self.reset_pending(context)
                context.state = "collecting_details"

            else:
                return self.result(
                    context,
                    "Please reply YES to confirm or NO to cancel."
                )

        # Delivery rescheduling
        if (
            analysis.intent == Intent.RESCHEDULE
            or (
                context.pending_action == "reattempt"
                and analysis.intent == Intent.UNKNOWN
            )
        ):

            if context.pending_action != "reattempt":
                self.reset_pending(context)

            context.pending_action = "reattempt"
            context.state = "collecting_details"

            if analysis.delivery_date:

                valid, message = validate_delivery_date(
                    analysis.delivery_date
                )

                if not valid:
                    context.payload.pop("date", None)
                    return self.result(context, message)

                context.payload["date"] = (
                    analysis.delivery_date.isoformat()
                )

            if analysis.delivery_slot:

                slot = analysis.delivery_slot.value

                valid, message = validate_delivery_slot(slot)

                if not valid:
                    return self.result(context, message)

                context.payload["slot"] = slot

            if "date" not in context.payload:
                return self.result(
                    context,
                    "Please provide your preferred delivery date."
                )

            if "slot" not in context.payload:
                return self.result(
                    context,
                    "Choose morning, afternoon or evening."
                )

            payload = dict(context.payload)

            return self.request_confirmation(
                context,
                "reattempt",
                payload,
                (
                    f"Confirm delivery on {payload['date']} "
                    f"during the {payload['slot']} slot. "
                    "Reply YES or NO."
                )
            )

        # Address correction
        if analysis.intent == Intent.UPDATE_ADDRESS:

            self.reset_pending(context)
            context.pending_action = "address"
            context.state = "collecting_details"

            return self.result(
                context,
                "Please complete the secure address form."
            )

        # Switch to prepaid
        if analysis.intent == Intent.SWITCH_PREPAID:

            return self.request_confirmation(
                context,
                "payment_mode",
                {"mode": "prepaid"},
                (
                    "Would you like to switch to prepaid? "
                    "Reply YES or NO."
                )
            )

        # Customer refusal
        if analysis.intent == Intent.REFUSE:

            return self.request_confirmation(
                context,
                "rto",
                {"reason": "Customer confirmed refusal"},
                (
                    "Please confirm that you no longer "
                    "want this shipment. Reply YES or NO."
                )
            )

        # Confirm delivery interest
        if analysis.intent == Intent.CONFIRM_DELIVERY:

            self.reset_pending(context)
            context.pending_action = "reattempt"
            context.state = "collecting_details"

            return self.result(
                context,
                "Please provide your preferred delivery date and slot."
            )

        # Cancel pending request
        if analysis.intent == Intent.CANCEL:

            self.reset_pending(context)
            context.state = "collecting_details"

            return self.result(
                context,
                "Request cancelled. How can we help?"
            )

        return self.result(
            context,
            (
                "Would you like to reschedule, "
                "correct your address, switch to prepaid "
                "or request human assistance?"
            )
        )

    # Collect address locally
    def submit_address(
        self,
        context: ConversationContext,
        address: dict
    ) -> StateResult:

        if (
            context.state != "collecting_details"
            or context.pending_action != "address"
        ):
            return self.result(
                context,
                "Address correction is not currently active."
            )

        validated = AddressDetails.model_validate(address)

        return self.request_confirmation(
            context,
            "address",
            validated.model_dump(),
            (
                "Please review your corrected address "
                "in the form. Reply YES to confirm or NO to cancel."
            )
        )
