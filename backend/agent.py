
import json
import re

from pydantic import ValidationError

from llm_client import GeminiClient, LLMError

from schemas import AgentResponse, Intent

from multilingual import detect_language, detect_local_intent

from safety import (
    mask_pii,
    is_opt_out,
    is_human_help,
    contains_restricted_offer
)

from prompts import (
    SYSTEM_PROMPT,
    REASON_PROMPTS,
    get_initial_message
)

from validators import today_ist


class NDRAgent:

    def __init__(self, llm=None):
        self.llm = llm or GeminiClient()
    async def close(self):
        await self.llm.close()

    # Generate reason-specific initial message
    def initial_message(
        self,
        reason: str,
        language: str = "en"
    ) -> str:

        return get_initial_message(
            reason,
            language
        )

    # Analyze customer message
    async def analyze(
        self,
        customer_message: str,
        reason: str,
        language: str = "en",
        state: str = "started",
        known_pii: list[str] | None = None
    ) -> AgentResponse:

        # Step 1: Detect opt-out request
        if is_opt_out(customer_message):
            return AgentResponse(
                language=language,
                intent=Intent.OPT_OUT,
                reply=(
                    "Your opt-out request "
                    "has been received."
                )
            )

        # Step 2: Detect human assistance request
        if is_human_help(customer_message):
            return AgentResponse(
                language=language,
                intent=Intent.HUMAN_HELP,
                reply=(
                    "We will request "
                    "human assistance."
                )
            )
                # Detect customer language locally.
        language = detect_language(
            customer_message,
            language
        )

        # Recognize supported multilingual intents
        # without sending customer text to Gemini.
        local_result = detect_local_intent(
            customer_message,
            language
        )

        if local_result is not None:
            return local_result
        # Step 3: Mask sensitive information
        safe_message = mask_pii(
            customer_message,
            known_pii
        )

        # Step 4: Validate privacy-safe input
        if not self.is_safe_input(safe_message):
            return AgentResponse(
                language=language,
                intent=Intent.UNKNOWN,
                reply=(
                    "Please select a delivery option "
                    "without sharing personal details."
                )
            )

        # Step 5: Prepare context for Gemini
        context = {
            "current_date_ist": today_ist().isoformat(),

            "ndr_reason": reason,

            "preferred_language": language,

            "conversation_state": state,

            "reason_instruction": REASON_PROMPTS.get(
                reason,
                "Help resolve the delivery issue."
            ),

            "customer_message": safe_message
        }

        try:

            # Step 6: Generate structured AI response
            result = await self.llm.generate_json(
                prompt=json.dumps(
                    context,
                    ensure_ascii=False
                ),
                system_prompt=SYSTEM_PROMPT
            )

            # Step 7: Validate AI response
            response = AgentResponse.model_validate(
                result
            )

            # Never trust AI-generated addresses
            response.address = None

            # Step 8: Block restricted offers
            if contains_restricted_offer(
                response.reply
            ):
                return AgentResponse(
                    language=language,
                    intent=Intent.UNKNOWN,
                    reply=(
                        "Please select a supported "
                        "delivery option."
                    )
                )

            # Step 9: Use deterministic response
            # Never claim that a TMS update succeeded
            response.reply = (
                "Your delivery preference "
                "has been received."
            )

            return response

        except (LLMError, ValidationError):

            # Safe fallback if Gemini fails
            return AgentResponse(
                language=language,
                intent=Intent.UNKNOWN,
                reply=(
                    "Please select reschedule, "
                    "address correction, prepaid "
                    "or human assistance."
                )
            )

    # Privacy-safe input validation
    @staticmethod
    def is_safe_input(text: str) -> bool:

        allowed = set("""
        i me my want would like please parcel delivery
        deliver receive tomorrow today monday tuesday
        wednesday thursday friday saturday sunday
        morning afternoon evening yes no confirm
        cancel reschedule change address prepaid
        payment cod ready not available switch
        mera meri mujhe kal aaj parso parcel
        kar dena karo chahiye hai nahi haan
        subah dopahar shaam time date ko
        main hu hun ghar par bhej to do
        on at in for the a an is it be
        can could will you your of and
        next later again schedule request
        prefer preferred between after before
        """ .split())

        if any(ord(c) > 127 for c in text):
            return False

        if not re.fullmatch(
            r"[a-zA-Z0-9\s.,!?/\-]+", text
        ):
            return False

        # Remove valid-looking ISO dates before
        # checking for other numeric identifiers.
        safe_text = re.sub(
            r"\b\d{4}-\d{2}-\d{2}\b",
            "",
            text
        )

        # Do not forward arbitrary numeric identifiers.
        if re.search(r"\d", safe_text):
            return False

        words = re.findall(
            r"[a-zA-Z]+",
            safe_text.casefold()
        )

        return bool(words) and all(
            word in allowed for word in words
        )