import httpx

from app.config import Settings
from app.schemas import ModelDescriptor
from app.services.providers.base import BaseProvider, ProviderError, ProviderResponse


class GeminiProvider(BaseProvider):
    def __init__(self, settings: Settings):
        self._settings = settings

    async def check_availability(self) -> tuple[bool, str | None]:
        if not self._settings.gemini_api_key:
            return False, "GEMINI_API_KEY is not configured."
        return True, None

    async def generate(
        self,
        model: ModelDescriptor,
        prompt: str,
        system_prompt: str,
        json_mode: bool = False,
    ) -> ProviderResponse:
        if not self._settings.gemini_api_key:
            raise ProviderError("GEMINI_API_KEY is not configured.")

        model_name = model.model if model.model.startswith("models/") else f"models/{model.model}"
        body = {
            "systemInstruction": {
                "parts": [{"text": system_prompt}],
            },
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": prompt}],
                }
            ],
            "generationConfig": {
                "temperature": model.temperature,
                "maxOutputTokens": model.max_tokens,
            },
        }
        if json_mode:
            body["generationConfig"]["responseMimeType"] = "application/json"

        async with httpx.AsyncClient(timeout=self._settings.request_timeout_seconds) as client:
            response = await client.post(
                f"{self._settings.gemini_base_url.rstrip('/')}/{model_name}:generateContent",
                params={"key": self._settings.gemini_api_key},
                json=body,
            )
        if response.status_code >= 400:
            raise ProviderError(f"Gemini error {response.status_code}: {response.text[:200]}")

        payload = response.json()
        candidates = payload.get("candidates") or [{}]
        content = candidates[0].get("content", {})
        parts = content.get("parts") or []
        text = "\n".join(
            part.get("text", "")
            for part in parts
            if isinstance(part, dict) and isinstance(part.get("text"), str)
        )
        usage = payload.get("usageMetadata", {})
        return ProviderResponse(
            text=text,
            raw=payload,
            prompt_tokens=usage.get("promptTokenCount"),
            completion_tokens=usage.get("candidatesTokenCount"),
        )
