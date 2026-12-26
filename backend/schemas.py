from enum import Enum
from datetime import date

from pydantic import BaseModel, Field, ConfigDict


# Supported languages
class Language(str, Enum):
    ENGLISH = "en"
    HINDI = "hi"
    HINGLISH = "hinglish"
    TAMIL = "ta"


# NDR reason codes
class NDRReason(str, Enum):
    CUSTOMER_NOT_REACHABLE = "CUSTOMER_NOT_REACHABLE"
    ADDRESS_ISSUE = "ADDRESS_ISSUE"
    FUTURE_DELIVERY_REQUESTED = "FUTURE_DELIVERY_REQUESTED"
    CUSTOMER_REFUSED = "CUSTOMER_REFUSED"
    COD_NOT_READY = "COD_NOT_READY"


# Customer intentions
class Intent(str, Enum):
    RESCHEDULE = "reschedule"
    UPDATE_ADDRESS = "update_address"
    SWITCH_PREPAID = "switch_prepaid"
    CONFIRM_DELIVERY = "confirm_delivery"
    REFUSE = "refuse"
    CONFIRM = "confirm"
    CANCEL = "cancel"
    OPT_OUT = "opt_out"
    HUMAN_HELP = "human_help"
    ABUSE = "abuse"
    UNKNOWN = "unknown"


# Conversation states
class ConversationState(str, Enum):
    STARTED = "started"
    COLLECTING_DETAILS = "collecting_details"
    AWAITING_CONFIRMATION = "awaiting_confirmation"
    EXECUTING_ACTION = "executing_action"
    RESOLVED = "resolved"
    ESCALATED = "escalated"
    OPTED_OUT = "opted_out"
    CLOSED = "closed"


# Delivery slots
class DeliverySlot(str, Enum):
    MORNING = "morning"
    AFTERNOON = "afternoon"
    EVENING = "evening"


# Corrected delivery address
class AddressDetails(BaseModel):
    model_config = ConfigDict(extra="forbid")

    line1: str = Field(min_length=3, max_length=250)
    landmark: str = Field(min_length=1, max_length=150)
    city: str = Field(min_length=2, max_length=100)
    pincode: str = Field(pattern=r"^[1-9][0-9]{5}$")


# Structured AI response
class AgentResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    language: Language
    intent: Intent

    reply: str = Field(
        min_length=1,
        max_length=1500
    )

    delivery_date: date | None = None
    delivery_slot: DeliverySlot | None = None

    address: AddressDetails | None = None


# Delivery rescheduling payload
class RescheduleDetails(BaseModel):
    model_config = ConfigDict(extra="forbid")

    date: date
    slot: DeliverySlot
    note: str = Field(default="", max_length=250)


# Evaluation API request
class EvalConversationRequest(BaseModel):
    awb: str = Field(min_length=1, max_length=100)
    tms_api_key: str = Field(min_length=1, repr=False)


# Customer message request
class CustomerMessageRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


# Evaluation API message response
class MessageResponse(BaseModel):
    text: str


# Start conversation response
class EvalConversationResponse(BaseModel):
    conversation_id: str
    messages: list[MessageResponse]


# Continue conversation response
class EvalMessageResponse(BaseModel):
    messages: list[MessageResponse]