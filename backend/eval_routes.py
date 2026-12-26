from fastapi import APIRouter, HTTPException

from config import settings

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


def ensure_eval_enabled():

    if not settings.EVAL_MODE:

        raise HTTPException(
            status_code=404,
            detail="Evaluation API is disabled."
        )


@router.post(
    "/conversations",
    response_model=EvalConversationResponse
)
async def start_conversation(
    request: EvalConversationRequest
):

    ensure_eval_enabled()

    try:

        return await service.start_conversation(
            awb=request.awb,
            api_key=request.tms_api_key
        )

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
