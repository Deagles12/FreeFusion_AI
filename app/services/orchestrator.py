import asyncio
import json
import time
from collections.abc import AsyncIterator

from app.config import Settings
from app.schemas import ChatRequest, ChatResponse, Mode, ModelDescriptor, StreamEvent, WorkerResponse
from app.services.judge import JudgeService
from app.services.model_registry import ModelRegistry
from app.services.prompts import worker_prompt
from app.services.providers.base import BaseProvider
from app.services.sqlite_store import SQLiteStore
from app.utils import stable_hash


class Orchestrator:
    def __init__(
        self,
        settings: Settings,
        store: SQLiteStore,
        registry: ModelRegistry,
        providers: dict[str, BaseProvider],
        judge: JudgeService,
    ):
        self._settings = settings
        self._store = store
        self._registry = registry
        self._providers = providers
        self._judge = judge

    async def chat(self, request: ChatRequest) -> ChatResponse:
        workers = self._registry.list_workers(request.mode)
        if not workers:
            raise ValueError(f"No worker models are enabled for mode '{request.mode.value}'.")

        cache_key = self._build_cache_key(request, workers)
        if request.use_cache:
            cached = await self._store.get_cache(cache_key)
            if cached:
                request_id = await self._store.create_request_log(request.prompt, request.mode.value, True)
                await self._store.finalize_request_log(
                    request_id=request_id,
                    final_answer=cached.final_answer,
                    confidence=cached.confidence,
                    judge_strategy="cache_hit",
                    judge_model=cached.judge_model,
                )
                return cached.model_copy(update={"cached": True})

        request_id = await self._store.create_request_log(request.prompt, request.mode.value, False)
        worker_results = await self._run_workers(workers, request.prompt, request.mode, request_id)
        judge_decision = await self._judge.evaluate(request.prompt, request.mode, worker_results)
        response = self._build_response(request, workers, worker_results, judge_decision, cached=False)

        await self._store.finalize_request_log(
            request_id=request_id,
            final_answer=response.final_answer,
            confidence=response.confidence,
            judge_strategy=judge_decision.strategy,
            judge_model=response.judge_model,
        )
        if request.use_cache:
            await self._store.set_cache(cache_key, response, self._settings.cache_ttl_seconds)
        return response

    async def stream_chat(self, request: ChatRequest) -> AsyncIterator[str]:
        workers = self._registry.list_workers(request.mode)
        if not workers:
            raise ValueError(f"No worker models are enabled for mode '{request.mode.value}'.")

        cache_key = self._build_cache_key(request, workers)
        if request.use_cache:
            cached = await self._store.get_cache(cache_key)
            if cached:
                yield self._serialize_event("cache_hit", {"message": "Cached response returned."})
                yield self._serialize_event("final", cached.model_copy(update={"cached": True}).model_dump())
                return

        request_id = await self._store.create_request_log(request.prompt, request.mode.value, False)
        yield self._serialize_event(
            "started",
            {"mode": request.mode.value, "worker_count": len(workers), "models": [item.id for item in workers]},
        )

        worker_results: list[WorkerResponse] = []
        tasks = [
            asyncio.create_task(self._run_worker(model, request.prompt, request.mode, request_id))
            for model in workers
        ]
        for task in asyncio.as_completed(tasks):
            result = await task
            worker_results.append(result)
            yield self._serialize_event("worker_result", result.model_dump())

        judge_decision = await self._judge.evaluate(request.prompt, request.mode, worker_results)
        yield self._serialize_event(
            "judge",
            {
                "strategy": judge_decision.strategy,
                "summary": judge_decision.summary,
                "confidence": judge_decision.confidence,
                "judge_model": judge_decision.judge_model,
            },
        )
        response = self._build_response(request, workers, worker_results, judge_decision, cached=False)
        await self._store.finalize_request_log(
            request_id=request_id,
            final_answer=response.final_answer,
            confidence=response.confidence,
            judge_strategy=judge_decision.strategy,
            judge_model=response.judge_model,
        )
        if request.use_cache:
            await self._store.set_cache(cache_key, response, self._settings.cache_ttl_seconds)
        yield self._serialize_event("final", response.model_dump())

    def _build_response(
        self,
        request: ChatRequest,
        workers: list[ModelDescriptor],
        worker_results: list[WorkerResponse],
        judge_decision,
        cached: bool,
    ) -> ChatResponse:
        return ChatResponse(
            mode=request.mode,
            cached=cached,
            confidence=judge_decision.confidence,
            judge_summary=judge_decision.summary,
            final_answer=judge_decision.final_answer,
            contradictions=judge_decision.contradictions,
            rankings=judge_decision.rankings,
            citations=judge_decision.citations,
            worker_results=worker_results if request.include_raw_outputs else [],
            judge_model=judge_decision.judge_model,
            metadata={
                "worker_count": len(workers),
                "successful_workers": len([item for item in worker_results if item.status == "ok"]),
                "judge_strategy": judge_decision.strategy,
            },
        )

    async def _run_workers(
        self,
        workers: list[ModelDescriptor],
        prompt: str,
        mode: Mode,
        request_id: int,
    ) -> list[WorkerResponse]:
        tasks = [self._run_worker(model, prompt, mode, request_id) for model in workers]
        return await asyncio.gather(*tasks)

    async def _run_worker(
        self,
        model: ModelDescriptor,
        prompt: str,
        mode: Mode,
        request_id: int,
    ) -> WorkerResponse:
        provider = self._providers.get(model.provider)
        if not provider:
            result = WorkerResponse(
                model_id=model.id,
                label=model.label,
                provider=model.provider,
                status="error",
                error=f"Provider '{model.provider}' is not registered.",
            )
            await self._store.log_model_result(request_id, result)
            return result

        limit = model.daily_limit or self._settings.per_model_daily_default_limit
        if not await self._store.can_use_model(model.id, limit):
            result = WorkerResponse(
                model_id=model.id,
                label=model.label,
                provider=model.provider,
                status="skipped",
                error=f"Daily limit reached for model '{model.id}'.",
            )
            await self._store.log_model_result(request_id, result)
            return result

        await self._store.increment_model_usage(model.id)
        start = time.perf_counter()
        try:
            provider_result = await provider.generate(
                model=model,
                prompt=prompt,
                system_prompt=model.system_prompt or worker_prompt(mode),
                json_mode=False,
            )
            latency_ms = int((time.perf_counter() - start) * 1000)
            result = WorkerResponse(
                model_id=model.id,
                label=model.label,
                provider=model.provider,
                status="ok",
                text=provider_result.text.strip(),
                latency_ms=latency_ms,
                prompt_tokens=provider_result.prompt_tokens,
                completion_tokens=provider_result.completion_tokens,
            )
        except Exception as exc:
            latency_ms = int((time.perf_counter() - start) * 1000)
            result = WorkerResponse(
                model_id=model.id,
                label=model.label,
                provider=model.provider,
                status="error",
                latency_ms=latency_ms,
                error=str(exc),
            )

        await self._store.log_model_result(request_id, result)
        return result

    def _build_cache_key(self, request: ChatRequest, workers: list[ModelDescriptor]) -> str:
        return stable_hash(
            [
                request.prompt,
                request.mode.value,
                ",".join(item.id for item in workers),
                str(request.include_raw_outputs),
            ]
        )

    def _serialize_event(self, event_name: str, payload: dict) -> str:
        event = StreamEvent(event=event_name, data=payload)
        return json.dumps(event.model_dump(), ensure_ascii=False) + "\n"
