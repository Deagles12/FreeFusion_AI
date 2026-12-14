import httpx
import time

from app.config import Settings
from app.schemas import ModelDescriptor
from app.services.providers.base import BaseProvider, ProviderError, ProviderResponse


class OllamaProvider(BaseProvider):
    def __init__(self, settings: Settings):
        self._settings = settings
        self._tags_cache: set[str] = set()
        self._tags_cache_at = float('-inf')

    async def _fetch_tags(self, force: bool = False) -> set[str]:
        now = time.monotonic()
        if not force and (now - self._tags_cache_at) < 15:
            return self._tags_cache

        async with httpx.AsyncClient(timeout=2.5) as client:
            response = await client.get(f"{self._settings.ollama_base_url.rstrip('/')}/api/tags")
        response.raise_for_status()
        payload = response.json()
        models = payload.get("models", [])
        tags = {item.get("name", "") for item in models if item.get("name")}
        self._tags_cache = tags
        self._tags_cache_at = now
        return tags

    async def check_availability(self) -> tuple[bool, str | None]:
        try:
            await self._fetch_tags()
            return True, None
        except (httpx.HTTPError, ValueError, AttributeError, TypeError):
            return False, "Unable to load Ollama model list."

    async def is_model_available(self, model: ModelDescriptor) -> tuple[bool, str | None]:
        try:
            tags = await self._fetch_tags()
        except (httpx.HTTPError, ValueError, AttributeError, TypeError):
            return False, "Unable to load Ollama model list."
        if model.model in tags or (":" not in model.model.rsplit("/", 1)[-1] and model.model + ":latest" in tags):
            return True, None
        return False, f"Model '{model.model}' is not installed in Ollama."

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
            raise ProviderError(f"Ollama error {response.status_code}")

        payload = response.json()
        message = payload.get("message", {})
        text = self._coerce_content(message.get("content"))
        return ProviderResponse(
            text=text,
            raw=payload,
            prompt_tokens=payload.get("prompt_eval_count"),
            completion_tokens=payload.get("eval_count"),
        )
