import asyncio

from config import settings
from recovery_service import RecoveryService


async def main():

    api_key = settings.TMS_API_KEY.get_secret_value()

    service = RecoveryService()

    result = await service.recover_pending_actions(
        api_key=api_key
    )

    print("=" * 50)
    print("TMS ACTION RECOVERY SUMMARY")
    print("=" * 50)

    print("Checked:", result["checked"])
    print("Recovered:", result["recovered"])
    print("Unresolved:", result["unresolved"])
    print("Cancelled:", result["cancelled"])

    print("=" * 50)


if __name__ == "__main__":

    asyncio.run(main())
