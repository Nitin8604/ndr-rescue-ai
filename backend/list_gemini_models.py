import httpx
from config import settings


def main():
    api_key = settings.GEMINI_API_KEY.get_secret_value()

    url = (
        "https://generativelanguage.googleapis.com"
        "/v1beta/models"
    )

    headers = {
        "x-goog-api-key": api_key
    }

    print("Fetching available Gemini models...\n")

    with httpx.Client(timeout=30) as client:
        while url:
            response = client.get(url, headers=headers)

            if response.status_code != 200:
                print("Error:", response.status_code)
                print(
                    response.json().get("error", {}).get(
                        "message", "Unknown error"
                    )
                )
                return

            data = response.json()

            for model in data.get("models", []):
                methods = model.get(
                    "supportedGenerationMethods", []
                )

                if "generateContent" in methods:
                    print(model["name"])

            token = data.get("nextPageToken")

            if not token:
                break

            url = (
                "https://generativelanguage.googleapis.com"
                "/v1beta/models?pageToken=" + token
            )

    print("\nModel listing completed!")


if __name__ == "__main__":
    main()