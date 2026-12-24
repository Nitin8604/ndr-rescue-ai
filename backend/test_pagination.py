import asyncio
import time
from collections import Counter

from tms_client import TMSClient


async def main():

    tms = TMSClient()

    start_time = time.monotonic()

    try:

        print("=" * 50)
        print("TMS PAGINATION TEST")
        print("=" * 50)

        print("\nFetching all NDR events...")
        print("Please wait. This may take a few minutes.")

        events = await tms.get_all_ndr_events()

        elapsed = time.monotonic() - start_time

        print("\nTotal records fetched:", len(events))

        # Check duplicate NDR events
        ndr_ids = [event["ndr_id"] for event in events]

        unique_ids = set(ndr_ids)

        duplicates = len(ndr_ids) - len(unique_ids)

        print("Unique NDR IDs:", len(unique_ids))
        print("Duplicate records:", duplicates)

        # Count failure reasons
        reasons = Counter(
            event.get("reason_code", "UNKNOWN")
            for event in events
        )

        print("\nNDR Reason Distribution:")

        for reason, count in reasons.most_common():

            print(f"{reason}: {count}")

        print(f"\nTime taken: {elapsed:.2f} seconds")

        assert len(events) == 2000, (
            "Expected 2000 open NDR events"
        )

        assert duplicates == 0, (
            "Duplicate NDR events detected"
        )

        print("\nPAGINATION TEST PASSED!")

    finally:

        await tms.close()


if __name__ == "__main__":

    asyncio.run(main())
