
import secrets
import hmac

from fastapi import APIRouter, HTTPException, Header
from sqlalchemy import select

from config import settings
from database import SessionLocal
from models import Conversation, Message, Shipment

from schemas import (
    EvalConversationRequest,
    EvalConversationResponse,
    CustomerMessageRequest,
    EvalMessageResponse
)

from conversation_service import (
    ConversationService,
    ConversationNotFound
)


router = APIRouter(
    prefix="/api/eval",
    tags=["Evaluation API"]
)

service = ConversationService()

CUSTOMER_TOKENS = {}


class CustomerConversationResponse(EvalConversationResponse):
    customer_token: str


def ensure_eval_enabled():

    if not settings.EVAL_MODE:
        raise HTTPException(
            status_code=404,
            detail="Evaluation API is disabled."
        )


@router.post(
    "/conversations",
    response_model=CustomerConversationResponse
)
async def start_conversation(
    request: EvalConversationRequest
):

    ensure_eval_enabled()

    try:

        result = await service.start_conversation(
            awb=request.awb,
            api_key=request.tms_api_key
        )

        token = secrets.token_urlsafe(32)

        CUSTOMER_TOKENS[result["conversation_id"]] = token

        return {
            **result,
            "customer_token": token
        }

    except ConversationNotFound:

        raise HTTPException(
            status_code=404,
            detail="Open NDR not found."
        )

    except Exception:

        raise HTTPException(
            status_code=502,
            detail="Unable to initialize conversation."
        )


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=EvalMessageResponse
)
async def send_message(
    conversation_id: str,
    request: CustomerMessageRequest
):

    ensure_eval_enabled()

    try:

        return await service.process_message(
            conversation_id=conversation_id,
            customer_text=request.text
        )

    except ConversationNotFound:

        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )

    except Exception:

        raise HTTPException(
            status_code=502,
            detail="Unable to process customer message."
        )


@router.get("/conversations/{conversation_id}/updates")
def get_customer_updates(
    conversation_id: str,
    authorization: str = Header(default="")
):

    ensure_eval_enabled()

    expected = CUSTOMER_TOKENS.get(conversation_id)

    if (
        not expected
        or not authorization.startswith("Bearer ")
        or not hmac.compare_digest(
            authorization[7:].encode("utf-8"),
            expected.encode("utf-8")
        )
    ):

        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )

    with SessionLocal() as db:

        conversation = db.get(
            Conversation,
            conversation_id
        )

        if conversation is None:

            raise HTTPException(
                status_code=404,
                detail="Conversation not found."
            )

        shipment = db.get(
            Shipment,
            conversation.shipment_id
        )

        if shipment is None or shipment.opted_out:

            return {
                "state": "opted_out",
                "messages": []
            }

        messages = db.scalars(
            select(Message)
            .where(
                Message.conversation_id == conversation_id,
                Message.role.in_([
                    "assistant",
                    "operator"
                ])
            )
            .order_by(
                Message.created_at,
                Message.id
            )
        ).all()

        return {
            "state": conversation.state,
            "human_takeover": conversation.human_takeover,
            "messages": [
                {
                    "id": message.id,
                    "role": message.role,
                    "text": message.text,
                    "created_at": message.created_at.isoformat()
                }
                for message in messages
            ]
        }
