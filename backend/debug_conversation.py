import asyncio

from config import settings
from conversation_service import ConversationService


async def main():

    service = ConversationService()

    api_key = settings.TMS_API_KEY.get_secret_value()

    print("Testing conversation initialization...")
    print("AWB: DLV1F6E100000")

    try:

        result = await service.start_conversation(
            awb="DLV1F6E100000",
            api_key=api_key
        )

        print("Conversation initialized successfully!")

        print(
            "Conversation ID:",
            result["conversation_id"]
        )

        for message in result["messages"]:
            print("AI:", message["text"])

    except Exception as exc:

        print("\nCONVERSATION INITIALIZATION FAILED")

        print("Error type:", type(exc).__name__)

        current = exc.__cause__

        while current is not None:

            print(
                "Underlying error type:",
                type(current).__name__
            )

            current = current.__cause__

        print("\nError location:")

        tb = exc.__traceback__

        while tb is not None:

            print(
                tb.tb_frame.f_code.co_filename,
                "| Line:", tb.tb_lineno,
                "| Function:", tb.tb_frame.f_code.co_name
            )

            tb = tb.tb_next


if __name__ == "__main__":
    asyncio.run(main())
