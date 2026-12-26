import asyncio

from tms_client import TMSClient


async def main():

    tms = TMSClient()

    try:

        print("=" * 60)
        print("ADDRESS ISSUE SHIPMENT DISCOVERY")
        print("=" * 60)

        found = 0
        page = 1

        while page is not None and found < 5:

            response = await tms.get_ndr_events(
                status="open",
                page=page,
                per_page=50
            )

            events = response.get("data", [])

            for event in events:

                if event.get("reason_code") != "ADDRESS_ISSUE":
                    continue

                print("AWB:", event.get("awb"))
                print("Reason:", event.get("reason_code"))
                print("-" * 40)

                found += 1

                if found == 5:
                    break

            next_page = response.get("next_page")

            if next_page == page:
                break

            page = next_page

        print("Address issue shipments found:", found)

    finally:

        await tms.close()


if __name__ == "__main__":
    asyncio.run(main())
