import hashlib
from statistics import median

from fastapi import APIRouter, Header, HTTPException
from sqlalchemy import select

from database import SessionLocal
from models import Conversation, Shipment, NDREvent, Message, TMSAction


router = APIRouter(
    prefix="/api/ops",
    tags=["Operations Dashboard"]
)


def get_scope(authorization):

    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Authorization required."
        )

    key = authorization[7:].strip()

    if not key:
        raise HTTPException(
            status_code=401,
            detail="Authorization required."
        )

    return hashlib.sha256(
        key.encode("utf-8")
    ).hexdigest()


@router.get("/dashboard")
def dashboard(
    authorization: str = Header(default="")
):

    scope = get_scope(authorization)

    with SessionLocal() as db:

        statement = (
            select(Conversation, Shipment, NDREvent)
            .join(
                Shipment,
                Shipment.id == Conversation.shipment_id
            )
            .join(
                NDREvent,
                NDREvent.id == Conversation.ndr_event_id
            )
            .where(Shipment.tenant_scope == scope)
            .order_by(Conversation.created_at.desc())
        )

        records = db.execute(statement).all()

        total = len(records)
        contacted = 0
        resolved = 0
        rescued = 0
        escalated = 0

        resolution_times = []
        conversations = []

        for conversation, shipment, ndr in records:

            if conversation.contacted_at:
                contacted += 1

            if conversation.status == "resolved":

                resolved += 1

                if conversation.outcome in {
                    "reattempt",
                    "address",
                    "payment_mode"
                }:
                    rescued += 1

                if conversation.resolved_at and conversation.contacted_at:

                    duration = (
                        conversation.resolved_at
                        - conversation.contacted_at
                    ).total_seconds() / 60

                    resolution_times.append(
                        max(0, duration)
                    )

            if conversation.human_takeover:
                escalated += 1

            conversations.append({
                "conversation_id": conversation.id,
                "awb": shipment.awb,
                "brand": shipment.brand,
                "reason": ndr.reason_code,
                "language": conversation.language,
                "state": conversation.state,
                "status": conversation.status,
                "outcome": conversation.outcome,
                "reminder_count": conversation.reminder_count,
                "human_takeover": conversation.human_takeover,
                "created_at": conversation.created_at
            })

        return {
            "metrics": {
                "total": total,
                "contacted": contacted,
                "resolved": resolved,
                "rescued": rescued,
                "escalated": escalated,
                "rescue_rate": round(
                    rescued / total * 100, 2
                ) if total else 0,
                "median_resolution_minutes": round(
                    median(resolution_times), 2
                ) if resolution_times else None
            },
            "conversations": conversations
        }


@router.get("/conversations/{conversation_id}")
def conversation_details(
    conversation_id: str,
    authorization: str = Header(default="")
):

    scope = get_scope(authorization)

    with SessionLocal() as db:

        conversation = db.scalar(
            select(Conversation)
            .join(
                Shipment,
                Shipment.id == Conversation.shipment_id
            )
            .where(
                Conversation.id == conversation_id,
                Shipment.tenant_scope == scope
            )
        )

        if conversation is None:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found."
            )

        messages = db.scalars(
            select(Message)
            .where(
                Message.conversation_id == conversation_id
            )
            .order_by(Message.created_at)
        ).all()

        actions = db.scalars(
            select(TMSAction)
            .where(
                TMSAction.conversation_id == conversation_id
            )
            .order_by(TMSAction.created_at)
        ).all()

        return {
            "conversation_id": conversation.id,
            "status": conversation.status,
            "state": conversation.state,
            "messages": [
                {
                    "role": message.role,
                    "text": message.text,
                    "created_at": message.created_at
                }
                for message in messages
            ],
            "actions": [
                {
                    "type": action.action_type,
                    "status": action.status,
                    "attempts": action.attempts,
                    "created_at": action.created_at,
                    "completed_at": action.completed_at
                }
                for action in actions
            ]
        }

# ======================================================
# HUMAN TAKEOVER CONTROLS
# ======================================================

import asyncio

from pydantic import BaseModel, Field
from conversation_service import SESSION_LOCKS
from safety import mask_pii, contains_restricted_offer


class OperatorReplyRequest(BaseModel):

    text: str = Field(min_length=1, max_length=1500)


def get_operator_conversation(db, conversation_id, scope):

    record = db.execute(
        select(Conversation, Shipment)
        .join(
            Shipment,
            Shipment.id == Conversation.shipment_id
        )
        .where(
            Conversation.id == conversation_id,
            Shipment.tenant_scope == scope
        )
        .with_for_update()
    ).first()

    if record is None:

        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )

    conversation, shipment = record

    if shipment.opted_out:

        raise HTTPException(
            status_code=409,
            detail="Customer has opted out."
        )

    if conversation.state not in {
        "started",
        "collecting_details",
        "awaiting_confirmation",
        "escalated"
    }:

        raise HTTPException(
            status_code=409,
            detail="Conversation cannot be taken over."
        )

    return conversation


@router.post("/conversations/{conversation_id}/takeover")
async def take_over_conversation(
    conversation_id: str,
    authorization: str = Header(default="")
):

    scope = get_scope(authorization)

    lock = SESSION_LOCKS.setdefault(
        conversation_id,
        asyncio.Lock()
    )

    async with lock:

        with SessionLocal() as db:

            conversation = get_operator_conversation(
                db,
                conversation_id,
                scope
            )

            already_escalated = (
                conversation.human_takeover
                and conversation.state == "escalated"
            )

            conversation.human_takeover = True
            conversation.state = "escalated"
            conversation.status = "escalated"
            conversation.context = {}

            if not already_escalated:

                db.add(
                    Message(
                        conversation_id=conversation_id,
                        role="assistant",
                        text="A human operator will assist you now."
                    )
                )

            db.commit()

            return {
                "success": True,
                "conversation_id": conversation_id,
                "human_takeover": True,
                "state": "escalated"
            }


@router.post("/conversations/{conversation_id}/reply")
async def operator_reply(
    conversation_id: str,
    request: OperatorReplyRequest,
    authorization: str = Header(default="")
):

    scope = get_scope(authorization)

    text = request.text.strip()

    if not text:

        raise HTTPException(
            status_code=422,
            detail="Message cannot be empty."
        )

    if contains_restricted_offer(text):

        raise HTTPException(
            status_code=422,
            detail="Restricted offer detected."
        )

    lock = SESSION_LOCKS.setdefault(
        conversation_id,
        asyncio.Lock()
    )

    async with lock:

        with SessionLocal() as db:

            conversation = get_operator_conversation(
                db,
                conversation_id,
                scope
            )

            if (
                not conversation.human_takeover
                or conversation.state != "escalated"
            ):

                raise HTTPException(
                    status_code=409,
                    detail="Take over the conversation first."
                )

            safe_text = mask_pii(text)

            message = Message(
                conversation_id=conversation_id,
                role="operator",
                text=safe_text
            )

            db.add(message)
            db.commit()

            return {
                "success": True,
                "message": {
                    "role": "operator",
                    "text": safe_text
                }
            }
