import asyncio

from tms_client import TMSClient


async def main():

    client = TMSClient()

    try:

        response = await client.get_ndr_events(
            status="open",
            page=1,
            per_page=10
        )

        events = response.get("data", [])

        print("Available NDR events:", len(events))
        print("-" * 60)

        for event in events:

            print(
                "AWB:", event.get("awb"),
                "| Reason:", event.get("reason_code"),
                "| Language:", event.get("language")
            )

    finally:

        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
