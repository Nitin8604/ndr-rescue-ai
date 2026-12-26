import asyncio
import json

from tms_client import TMSClient


async def main():

    tms = TMSClient()

    pincodes = [
        "250001",
        "110001",
        "400001",
        "600001",
        "999999"
    ]

    try:

        print("=" * 60)
        print("LIVE PINCODE SERVICEABILITY TEST")
        print("=" * 60)

        for pincode in pincodes:

            print("\nPincode:", pincode)

            try:

                result = await tms.check_pincode(
                    pincode
                )

                print(
                    json.dumps(
                        result,
                        indent=2,
                        default=str
                    )
                )

            except Exception as exc:

                print(
                    "Error type:",
                    type(exc).__name__
                )

                response = getattr(
                    exc,
                    "response",
                    None
                )

                if response is not None:

                    print(
                        "HTTP status:",
                        response.status_code
                    )

    finally:

        await tms.close()


if __name__ == "__main__":
    asyncio.run(main())
