from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from recovery_service import RecoveryService


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "results,expected",
    [
        (
            [],
            (0, 0, 0, 0)
        ),
        (
            [{"success": True}],
            (1, 1, 0, 0)
        ),
        (
            [{"success": False, "status": "needs_reconciliation"}],
            (1, 0, 1, 0)
        ),
        (
            [{"success": False, "status": "cancelled"}],
            (1, 0, 0, 1)
        ),
        (
            [
                {"success": True},
                {"success": False, "status": "needs_reconciliation"},
                {"success": False, "status": "cancelled"}
            ],
            (3, 1, 1, 1)
        )
    ]
)
async def test_recovery_results(results, expected):

    action_ids = [
        f"action-{i}"
        for i in range(len(results))
    ]

    with (
        patch("recovery_service.SessionLocal") as session,
        patch("recovery_service.TMSClient") as tms,
        patch("recovery_service.ActionService") as action_service
    ):

        db = session.return_value.__enter__.return_value

        db.scalars.return_value.all.return_value = action_ids

        tms.return_value.close = AsyncMock()

        execute = AsyncMock(side_effect=results)

        action_service.return_value.execute_action = execute

        service = RecoveryService()

        result = await service.recover_pending_actions(
            api_key="test-sandbox-key"
        )

        actual = (
            result["checked"],
            result["recovered"],
            result["unresolved"],
            result["cancelled"]
        )

        assert actual == expected

        assert execute.await_count == len(action_ids)

        tms.return_value.close.assert_awaited_once()


@pytest.mark.asyncio
async def test_recovery_handles_exception():

    with (
        patch("recovery_service.SessionLocal") as session,
        patch("recovery_service.TMSClient") as tms,
        patch("recovery_service.ActionService") as action_service
    ):

        db = session.return_value.__enter__.return_value

        db.scalars.return_value.all.return_value = [
            "action-1"
        ]

        tms.return_value.close = AsyncMock()

        action_service.return_value.execute_action = AsyncMock(
            side_effect=TimeoutError("Simulated network failure")
        )

        result = await RecoveryService().recover_pending_actions(
            api_key="test-sandbox-key"
        )

        assert result["checked"] == 1
        assert result["recovered"] == 0
        assert result["unresolved"] == 1

        tms.return_value.close.assert_awaited_once()


@pytest.mark.asyncio
async def test_recovery_uses_correct_tenant():

    import hashlib

    api_key = "test-sandbox-key"

    expected_scope = hashlib.sha256(
        api_key.encode("utf-8")
    ).hexdigest()

    with (
        patch("recovery_service.SessionLocal") as session,
        patch("recovery_service.TMSClient") as tms,
        patch("recovery_service.ActionService") as action_service
    ):

        db = session.return_value.__enter__.return_value

        db.scalars.return_value.all.return_value = [
            "existing-action"
        ]

        tms.return_value.close = AsyncMock()

        execute = AsyncMock(
            return_value={"success": True}
        )

        action_service.return_value.execute_action = execute

        await RecoveryService().recover_pending_actions(
            api_key=api_key
        )

        execute.assert_awaited_once_with(
            action_id="existing-action",
            tenant_scope=expected_scope
        )


def test_recovery_attempt_limit():

    assert RecoveryService.MAX_RECOVERY_ATTEMPTS == 3
