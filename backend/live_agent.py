import asyncio

from agent import NDRAgent


async def main():

    agent = NDRAgent()

    try:
        cases = [
            (
                "CUSTOMER_NOT_REACHABLE",
                "en",
                "Please deliver tomorrow morning",
                "reschedule"
            ),
            (
                "FUTURE_DELIVERY_REQUESTED",
                "hinglish",
                "Mera parcel kal morning deliver kar dena",
                "reschedule"
            ),
            (
                "COD_NOT_READY",
                "en",
                "I want to switch to prepaid",
                "switch_prepaid"
            ),
            (
                "CUSTOMER_REFUSED",
                "en",
                "I do not want my parcel",
                "refuse"
            ),
            (
                "CUSTOMER_NOT_REACHABLE",
                "en",
                "STOP",
                "opt_out"
            )
        ]

        passed = 0

        for reason, language, message, expected in cases:

            print("\n" + "=" * 50)
            print("Reason:", reason)
            print("Customer:", message)

            result = await agent.analyze(
                message,
                reason,
                language
            )

            print("Language:", result.language.value)
            print("Intent:", result.intent.value)
            print("Expected:", expected)
            print("Reply:", result.reply)
            print("Date:", result.delivery_date)
            print("Slot:", result.delivery_slot)

            if result.intent.value == expected:
                print("Result: PASSED")
                passed += 1
            else:
                print("Result: FAILED")

        print("\n" + "=" * 50)
        print("LIVE AI AGENT TEST SUMMARY")
        print("Total cases:", len(cases))
        print("Passed:", passed)
        print("Failed:", len(cases) - passed)
        print(
            "Accuracy:",
            f"{passed / len(cases) * 100:.2f}%"
        )

    finally:
        await agent.close()


if __name__ == "__main__":
    asyncio.run(main())