import asyncio
import os
import threading
from collections.abc import AsyncIterator
from typing import Any

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, TextIteratorStreamer

from app.config import Settings
from app.schemas import ModelDescriptor
from app.services.providers.base import BaseProvider, ProviderError, ProviderResponse


class LocalTransformersProvider(BaseProvider):
    def __init__(self, settings: Settings):
        self._settings = settings
        self._tokenizers: dict[str, Any] = {}
        self._models: dict[str, Any] = {}
        self._locks: dict[str, asyncio.Lock] = {}
        self._global_load_lock = asyncio.Lock()
        if self._settings.hf_home:
            os.environ["HF_HOME"] = self._settings.hf_home
        if self._settings.hf_token and not os.environ.get("HF_TOKEN"):
            os.environ["HF_TOKEN"] = self._settings.hf_token
        os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

    async def check_availability(self) -> tuple[bool, str | None]:
        return True, None

    def supports_streaming(self) -> bool:
        return True

    async def generate(
        self,
        model: ModelDescriptor,
        prompt: str,
        system_prompt: str,
        json_mode: bool = False,
    ) -> ProviderResponse:
        tokenizer, loaded_model = await self._ensure_loaded(model.model)
        prompt_text = self._build_prompt(tokenizer, prompt, system_prompt, json_mode)
        result = await asyncio.to_thread(
            self._generate_sync,
            tokenizer,
            loaded_model,
            prompt_text,
            model.max_tokens,
            model.temperature,
        )
        return ProviderResponse(
            text=result["text"],
            raw={"provider": "local_transformers", "model": model.model},
            prompt_tokens=result["prompt_tokens"],
            completion_tokens=result["completion_tokens"],
        )

    async def stream_generate(
        self,
        model: ModelDescriptor,
        prompt: str,
        system_prompt: str,
        json_mode: bool = False,
    ) -> AsyncIterator[str]:
        tokenizer, loaded_model = await self._ensure_loaded(model.model)
        prompt_text = self._build_prompt(tokenizer, prompt, system_prompt, json_mode)
        for chunk in self._stream_generate_sync(tokenizer, loaded_model, prompt_text, model.max_tokens, model.temperature):
            if chunk:
                yield chunk

    async def _ensure_loaded(self, model_name: str) -> tuple[Any, Any]:
        if model_name in self._tokenizers and model_name in self._models:
            return self._tokenizers[model_name], self._models[model_name]

        lock = self._locks.setdefault(model_name, asyncio.Lock())
        async with lock:
            if model_name in self._tokenizers and model_name in self._models:
                return self._tokenizers[model_name], self._models[model_name]
            async with self._global_load_lock:
                if model_name in self._tokenizers and model_name in self._models:
                    return self._tokenizers[model_name], self._models[model_name]
                try:
                    tokenizer = await asyncio.to_thread(
                        AutoTokenizer.from_pretrained,
                        model_name,
                        token=self._settings.hf_token,
                    )
                    loaded_model = await asyncio.to_thread(
                        AutoModelForCausalLM.from_pretrained,
                        model_name,
                        torch_dtype=torch.float32,
                        token=self._settings.hf_token,
                    )
                except Exception as exc:  # noqa: BLE001
                    raise ProviderError(f"Local transformers load failed for '{model_name}': {exc}") from exc

            loaded_model.eval()
            self._tokenizers[model_name] = tokenizer
            self._models[model_name] = loaded_model
            return tokenizer, loaded_model

    def _build_prompt(self, tokenizer: Any, prompt: str, system_prompt: str, json_mode: bool) -> str:
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ]
        if json_mode:
            messages[0]["content"] = (
                f"{system_prompt}\nReturn one valid JSON object only. Do not add markdown fences."
            )

        if getattr(tokenizer, "chat_template", None):
            return tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)

        return f"System:\n{messages[0]['content']}\n\nUser:\n{messages[1]['content']}\n\nAssistant:\n"

    def _generate_sync(
        self,
        tokenizer: Any,
        loaded_model: Any,
        prompt_text: str,
        max_tokens: int,
        temperature: float,
    ) -> dict[str, int | str]:
        inputs = tokenizer(prompt_text, return_tensors="pt")
        prompt_tokens = int(inputs["input_ids"].shape[1])
        generation = loaded_model.generate(
            **inputs,
            max_new_tokens=max_tokens,
            do_sample=temperature > 0.05,
            temperature=max(temperature, 0.05),
            top_p=0.9,
            pad_token_id=tokenizer.eos_token_id,
        )
        new_tokens = generation[0][prompt_tokens:]
        text = tokenizer.decode(new_tokens, skip_special_tokens=True).strip()
        return {
            "text": text,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": int(new_tokens.shape[0]),
        }

    def _stream_generate_sync(
        self,
        tokenizer: Any,
        loaded_model: Any,
        prompt_text: str,
        max_tokens: int,
        temperature: float,
    ):
        inputs = tokenizer(prompt_text, return_tensors="pt")
        streamer = TextIteratorStreamer(tokenizer, skip_prompt=True, skip_special_tokens=True)
        generation_kwargs = {
            **inputs,
            "max_new_tokens": max_tokens,
            "do_sample": temperature > 0.05,
            "temperature": max(temperature, 0.05),
            "top_p": 0.9,
            "pad_token_id": tokenizer.eos_token_id,
            "streamer": streamer,
        }
        worker = threading.Thread(target=loaded_model.generate, kwargs=generation_kwargs, daemon=True)
        worker.start()
        for chunk in streamer:
            yield chunk
        worker.join()
