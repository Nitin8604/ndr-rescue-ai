import asyncio
import json

import httpx

from config import settings


class LLMError(Exception):
    pass


class GeminiClient:

    def __init__(self):
        self.api_key = (
            settings.GEMINI_API_KEY.get_secret_value()
        )

        if not self.api_key:
            raise LLMError("Gemini API key is missing")

        self.model = settings.GEMINI_MODEL

        self.base_url = (
            "https://generativelanguage.googleapis.com"
            "/v1beta/models"
        )

        self.client = httpx.AsyncClient(
            timeout=settings.LLM_TIMEOUT_SECONDS,
            headers={
                "x-goog-api-key": self.api_key,
                "Content-Type": "application/json"
            }
        )

    async def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        json_mode: bool = False
    ) -> str:

        url = (
            f"{self.base_url}/"
            f"{self.model}:generateContent"
        )

        payload = {
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": prompt}]
                }
            ],
            "generationConfig": {
                "temperature": 0.2,
                "maxOutputTokens": 2048
            }
        }

        if system_prompt:
            payload["systemInstruction"] = {
                "parts": [{"text": system_prompt}]
            }

        if json_mode:
            payload["generationConfig"][
                "responseMimeType"
            ] = "application/json"

        for attempt in range(3):

            try:
                response = await self.client.post(
                    url,
                    json=payload
                )

            except httpx.RequestError:
                if attempt == 2:
                    raise LLMError(
                        "Gemini connection failed"
                    ) from None

                await asyncio.sleep(2 ** attempt)
                continue

            if (
                response.status_code == 429
                or response.status_code >= 500
            ):
                if attempt == 2:
                    raise LLMError(
                        f"Gemini unavailable: "
                        f"{response.status_code}"
                    )

                await asyncio.sleep(2 ** attempt)
                continue

            if response.status_code >= 400:
                raise LLMError(
                    f"Gemini API error: "
                    f"{response.status_code}"
                )

            try:
                data = response.json()

                parts = data["candidates"][0][
                    "content"
                ]["parts"]

                result = "".join(
                    part.get("text", "")
                    for part in parts
                    if not part.get("thought", False)
                ).strip()

            except (
                KeyError,
                IndexError,
                TypeError,
                ValueError
            ):
                raise LLMError(
                    "Invalid Gemini response"
                ) from None

            if not result:
                raise LLMError(
                    "Gemini returned an empty response"
                )

            return result

        raise LLMError("Gemini request failed")

    async def generate_json(
        self,
        prompt: str,
        system_prompt: str = ""
    ) -> dict:

        result = await self.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            json_mode=True
        )

        try:
            parsed = json.loads(result)

        except json.JSONDecodeError:
            raise LLMError(
                "Invalid JSON returned by Gemini"
            ) from None

        if not isinstance(parsed, dict):
            raise LLMError(
                "Expected a JSON object"
            )

        return parsed

    async def close(self):
        await self.client.aclose()