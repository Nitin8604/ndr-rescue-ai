import asyncio

from tms_client import TMSClient


async def main():

    tms = TMSClient()

    try:

        print("Connecting to TMS...")

        result = await tms.get_ndr_events(
            page=1,
            per_page=5
        )

        print("\nConnection successful!")

        print("Total NDR events:", result["total"])

        print("Current page:", result["page"])

        print("Next page:", result["next_page"])

        print("Records received:", len(result["data"]))

        print("\nShipment details:")

        for event in result["data"]:

            print(
                "AWB:", event.get("awb"),
                "| Reason:", event.get("reason_code")
            )

        if result["data"]:

            awb = result["data"][0].get("awb")

            if awb:

                shipment = await tms.get_shipment(awb)

                print("\nShipment API connected!")

                print(
                    "Shipment response fields:",
                    list(shipment.keys())
                )

    finally:

        await tms.close()


if __name__ == "__main__":

    asyncio.run(main())
