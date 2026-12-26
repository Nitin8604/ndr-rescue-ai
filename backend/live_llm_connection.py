import asyncio

from llm_client import GeminiClient


async def main():

    client = GeminiClient()

    try:
        print("Testing Gemini connection...")

        result = await client.generate(
            prompt="Reply with: NDR Rescue AI is ready."
        )

        print("Response:", result)

        print("\nTesting structured JSON...")

        result = await client.generate_json(
            prompt=(
                "Identify the language and intent "
                "of this customer message: "
                "'Mera parcel kal deliver kar dena'. "
                "Return a JSON object containing "
                "language and intent."
            ),
            system_prompt=(
                "You are an NDR delivery assistant. "
                "Return only valid JSON."
            )
        )

        print("Structured response:", result)

        assert "language" in result
        assert "intent" in result

        print("\nGemini connection successful!")

    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())