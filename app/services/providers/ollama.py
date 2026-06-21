import httpx

from app.config import Settings
from app.schemas import ModelDescriptor
from app.services.providers.base import BaseProvider, ProviderError, ProviderResponse


class OllamaProvider(BaseProvider):
    def __init__(self, settings: Settings):
        self._settings = settings

    async def check_availability(self) -> tuple[bool, str | None]:
        try:
            async with httpx.AsyncClient(timeout=2.5) as client:
                response = await client.get(f"{self._settings.ollama_base_url.rstrip('/')}/api/tags")
            if response.status_code == 200:
                return True, None
            return False, f"Ollama API returned {response.status_code}."
        except httpx.HTTPError as exc:
            return False, str(exc)

    async def generate(
        self,
        model: ModelDescriptor,
        prompt: str,
        system_prompt: str,
        json_mode: bool = False,
    ) -> ProviderResponse:
        body = {
            "model": model.model,
            "stream": False,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            "options": {
                "temperature": model.temperature,
                "num_predict": model.max_tokens,
            },
        }
        if json_mode:
            body["format"] = "json"

        async with httpx.AsyncClient(timeout=self._settings.request_timeout_seconds) as client:
            response = await client.post(
                f"{self._settings.ollama_base_url.rstrip('/')}/api/chat",
                json=body,
            )
        if response.status_code >= 400:
            raise ProviderError(f"Ollama error {response.status_code}: {response.text[:200]}")

        payload = response.json()
        message = payload.get("message", {})
        text = self._coerce_content(message.get("content"))
        return ProviderResponse(
            text=text,
            raw=payload,
            prompt_tokens=payload.get("prompt_eval_count"),
            completion_tokens=payload.get("eval_count"),
        )
