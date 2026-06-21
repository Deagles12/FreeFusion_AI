import httpx

from app.config import Settings
from app.schemas import ModelDescriptor
from app.services.providers.base import BaseProvider, ProviderError, ProviderResponse


class OpenRouterProvider(BaseProvider):
    def __init__(self, settings: Settings):
        self._settings = settings

    async def check_availability(self) -> tuple[bool, str | None]:
        if not self._settings.openrouter_api_key:
            return False, "OPENROUTER_API_KEY is not configured."
        return True, None

    async def generate(
        self,
        model: ModelDescriptor,
        prompt: str,
        system_prompt: str,
        json_mode: bool = False,
    ) -> ProviderResponse:
        if not self._settings.openrouter_api_key:
            raise ProviderError("OPENROUTER_API_KEY is not configured.")

        body = {
            "model": model.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            "temperature": model.temperature,
            "max_tokens": model.max_tokens,
        }
        if json_mode:
            body["response_format"] = {"type": "json_object"}

        headers = {
            "Authorization": f"Bearer {self._settings.openrouter_api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": self._settings.openrouter_app_url,
            "X-Title": self._settings.openrouter_app_name,
        }

        async with httpx.AsyncClient(timeout=self._settings.request_timeout_seconds) as client:
            response = await client.post(
                f"{self._settings.openrouter_base_url.rstrip('/')}/chat/completions",
                json=body,
                headers=headers,
            )
        if response.status_code >= 400:
            raise ProviderError(f"OpenRouter error {response.status_code}: {response.text[:200]}")

        payload = response.json()
        choice = (payload.get("choices") or [{}])[0]
        message = choice.get("message", {})
        usage = payload.get("usage", {})
        text = self._coerce_content(message.get("content"))
        return ProviderResponse(
            text=text,
            raw=payload,
            prompt_tokens=usage.get("prompt_tokens"),
            completion_tokens=usage.get("completion_tokens"),
        )
