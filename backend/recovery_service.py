import hashlib

from sqlalchemy import select

from database import SessionLocal
from models import TMSAction, Conversation, Shipment
from tms_client import TMSClient
from action_service import ActionService


class RecoveryService:

    MAX_RECOVERY_ATTEMPTS = 3

    async def recover_pending_actions(
        self,
        api_key,
        limit=20
    ):

        tenant_scope = hashlib.sha256(
            api_key.encode("utf-8")
        ).hexdigest()

        with SessionLocal() as db:

            statement = (
                select(TMSAction.id)
                .join(
                    Conversation,
                    Conversation.id ==
                    TMSAction.conversation_id
                )
                .join(
                    Shipment,
                    Shipment.id ==
                    Conversation.shipment_id
                )
                .where(
                    Shipment.tenant_scope == tenant_scope,
                    TMSAction.status ==
                    "needs_reconciliation",
                    TMSAction.attempts <
                    self.MAX_RECOVERY_ATTEMPTS
                )
                .order_by(TMSAction.created_at)
                .limit(limit)
            )

            action_ids = list(
                db.scalars(statement).all()
            )

        tms = TMSClient(api_key=api_key)

        service = ActionService(tms)

        summary = {
            "checked": len(action_ids),
            "recovered": 0,
            "unresolved": 0,
            "cancelled": 0
        }

        try:

            for action_id in action_ids:

                try:

                    result = await service.execute_action(
                        action_id=action_id,
                        tenant_scope=tenant_scope
                    )

                    if result.get("success"):

                        summary["recovered"] += 1

                    elif result.get("status") == "cancelled":

                        summary["cancelled"] += 1

                    else:

                        summary["unresolved"] += 1

                except Exception:

                    summary["unresolved"] += 1

        finally:

            await tms.close()

        return summary
