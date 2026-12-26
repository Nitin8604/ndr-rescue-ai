import asyncio

from tms_client import TMSClient


AWBS = [
    "DLV1F6E100013",
    "DLV1F6E100022",
    "DLV1F6E100026",
    "DLV1F6E100027",
    "DLV1F6E100036"
]


async def main():

    tms = TMSClient()

    serviceable = []
    checked = {}

    try:

        print("=" * 60)
        print("SERVICEABLE PINCODE DISCOVERY")
        print("=" * 60)

        for awb in AWBS:

            shipment = await tms.get_shipment(awb)

            address = shipment.get("address") or {}

            if not isinstance(address, dict):

                print("AWB:", awb)
                print("Address format:", type(address).__name__)
                continue

            pincode = str(
                address.get("pincode") or ""
            ).strip()

            print("\nAWB:", awb)
            print("Pincode:", pincode)

            if not pincode:

                print("Pincode unavailable")
                continue

            if pincode not in checked:

                checked[pincode] = (
                    await tms.check_pincode(pincode)
                )

            result = checked[pincode]

            print("Valid:", result.get("valid"))
            print("Serviceable:", result.get("serviceable"))

            if (
                result.get("valid") is True
                and result.get("serviceable") is True
            ):

                serviceable.append({
                    "awb": awb,
                    "pincode": pincode
                })

        print("\n" + "=" * 60)
        print("SERVICEABLE PINCODE SUMMARY")
        print("=" * 60)

        print("Unique pincodes checked:", len(checked))
        print("Serviceable shipments:", len(serviceable))

        for item in serviceable:

            print(
                "AWB:", item["awb"],
                "| Pincode:", item["pincode"]
            )

        if not serviceable:

            print("No serviceable pincode found.")

    finally:

        await tms.close()


if __name__ == "__main__":
    asyncio.run(main())
