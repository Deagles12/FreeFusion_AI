from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Any

from app.schemas import ModelDescriptor


class ProviderError(RuntimeError):
    pass


@dataclass
class ProviderResponse:
    text: str
    raw: dict[str, Any]
    prompt_tokens: int | None = None
    completion_tokens: int | None = None


class BaseProvider(ABC):
    async def check_availability(self) -> tuple[bool, str | None]:
        return True, None

    async def is_model_available(self, model: ModelDescriptor) -> tuple[bool, str | None]:
        return True, None

    def supports_streaming(self) -> bool:
        return False

    @abstractmethod
    async def generate(
        self,
        model: ModelDescriptor,
        prompt: str,
        system_prompt: str,
        json_mode: bool = False,
    ) -> ProviderResponse:
        raise NotImplementedError

    async def stream_generate(
        self,
        model: ModelDescriptor,
        prompt: str,
        system_prompt: str,
        json_mode: bool = False,
    ) -> AsyncIterator[str]:
        response = await self.generate(model, prompt, system_prompt, json_mode=json_mode)
        yield response.text

    @staticmethod
    def _coerce_content(value: Any) -> str:
        if isinstance(value, str):
            return value
        if isinstance(value, list):
            parts: list[str] = []
            for item in value:
                if isinstance(item, str):
                    parts.append(item)
                elif isinstance(item, dict):
                    text = item.get("text")
                    if isinstance(text, str):
                        parts.append(text)
            return "\n".join(parts)
        return ""
