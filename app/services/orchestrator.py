import asyncio
import json
import logging
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from typing import Any

from app.config import Settings
from app.schemas import ChatRequest, ChatResponse, JudgeDecision, Mode, ModelDescriptor, StreamEvent, WorkerResponse
from app.services.judge import JudgeService
from app.services.model_registry import ModelRegistry
from app.services.prompts import worker_prompt
from app.services.providers.base import BaseProvider
from app.services.reliability import ReliabilityService
from app.services.routing import RoutingService
from app.services.sqlite_store import SQLiteStore
from app.utils import stable_hash


Emitter = Callable[[str, dict[str, Any]], Awaitable[None]]


class Orchestrator:
    def __init__(
        self,
        settings: Settings,
        store: SQLiteStore,
        registry: ModelRegistry,
        providers: dict[str, BaseProvider],
        judge: JudgeService,
        router: RoutingService,
        reliability: ReliabilityService,
    ):
        self._settings = settings
        self._store = store
        self._registry = registry
        self._providers = providers
        self._judge = judge
        self._router = router
        self._reliability = reliability
        self._cache_scope = stable_hash([
            "v2", str(settings.allow_paid_models),
            *[m.model_dump_json() for m in registry.all_models()],
            str(settings.token_budget_fast), str(settings.token_budget_balanced),
            str(settings.token_budget_deep), str(settings.token_budget_local),
            settings.ollama_base_url, settings.openrouter_base_url, settings.gemini_base_url,
        ])
        self._logger = logging.getLogger("deagles.orchestrator")

    async def chat(self, request: ChatRequest) -> ChatResponse:
        return await self._execute_request(request, emit=None)

    async def stream_chat(self, request: ChatRequest) -> AsyncIterator[str]:
        queue: asyncio.Queue[str | None] = asyncio.Queue()

        async def emit(event_name: str, payload: dict[str, Any]) -> None:
            await queue.put(self._serialize_event(event_name, payload))

        async def runner() -> None:
            try:
                await self._execute_request(request, emit=emit)
            except Exception:
                await emit("error", {"detail": "Chat processing failed."})
            finally:
                await queue.put(None)

        task = asyncio.create_task(runner())
        try:
            while True:
                item = await queue.get()
                if item is None:
                    break
                yield item
        finally:
            await task

    async def _execute_request(self, request: ChatRequest, emit: Emitter | None) -> ChatResponse:
        started_at = time.perf_counter()
        cache_key = self._build_cache_key(request)
        if request.use_cache:
            cached = await self._store.get_cache(cache_key)
            if cached and cached.metadata.get("successful_workers", 0) > 0:
                request_id = await self._store.create_request_log(
                    request.prompt, request.mode.value, True, request.debug
                )
                duration_ms = int((time.perf_counter() - started_at) * 1000)
                await self._store.finalize_request_log(
                    request_id=request_id,
                    final_answer=cached.final_answer,
                    confidence=cached.confidence,
                    judge_strategy="cache_hit",
                    judge_model=cached.judge_model,
                    status="completed",
                    duration_ms=duration_ms,
                    worker_count=0,
                    successful_workers=0,
                )
                if emit:
                    await emit("cache_hit", {"request_id": request_id, "message": "Cached response returned."})
                    await emit("progress", {"request_id": request_id, "percent": 100, "stage": "done", "message": "Cache hit."})
                    await emit(
                        "final",
                        cached.model_copy(
                            update={
                                "cached": True,
                                "metadata": {
                                    **cached.metadata, "reported_worker_tokens": 0,
                                    "request_id": request_id,
                                    "duration_ms": duration_ms,
                                    "debug_enabled": request.debug,
                                },
                            }
                        ).model_dump(),
                    )
                self._logger.info("request_id=%s cache_hit mode=%s", request_id, request.mode.value)
                return cached.model_copy(
                    update={
                        "cached": True,
                        "metadata": {
                            **cached.metadata, "reported_worker_tokens": 0,
                            "request_id": request_id,
                            "duration_ms": duration_ms,
                            "debug_enabled": request.debug,
                        },
                    }
                )

        request_id = await self._store.create_request_log(
            request.prompt, request.mode.value, False, request.debug
        )
        final_response = await self._run_with_fallback(request, request_id, started_at, emit)
        if request.use_cache:
            if final_response.metadata.get("successful_workers", 0) > 0:
                await self._store.set_cache(cache_key, final_response, self._settings.cache_ttl_seconds)
        return final_response

    async def _run_with_fallback(
        self,
        request: ChatRequest,
        request_id: int,
        started_at: float,
        emit: Emitter | None,
    ) -> ChatResponse:
        attempted_modes: list[Mode] = []
        current_mode = request.mode
        all_worker_results: list[WorkerResponse] = []
        provider_states = await self._collect_provider_availability()
        available_providers = {name for name, state in provider_states.items() if state["available"]}

        unavailable_models = set()
        for model in self._registry.all_models():
            if model.enabled and model.provider == "ollama" and model.provider in available_providers:
                installed, _ = await self._providers[model.provider].is_model_available(model)
                if not installed:
                    unavailable_models.add(model.id)

        if emit:
            await emit(
                "started",
                {
                    "request_id": request_id,
                    "mode": request.mode.value,
                    "worker_count": 0,
                    "models": [],
                    "model_labels": [],
                },
            )
            await emit(
                "progress",
                {
                    "request_id": request_id,
                    "percent": 4,
                    "stage": "request_received",
                    "message": "Request accepted.",
                },
            )
            await emit(
                "debug",
                {
                    "request_id": request_id,
                    "step": "provider_availability",
                    "payload": provider_states,
                    "timestamp_ms": int(time.time() * 1000),
                },
            )

        while True:
            route, workers, judge_model = self._router.plan(
                prompt=request.prompt,
                requested_mode=current_mode,
                token_budget=request.token_budget,
                downgraded_from=attempted_modes,
                available_providers=available_providers,
                unavailable_models=unavailable_models,
            )
            if emit:
                await emit(
                    "debug",
                    {
                        "request_id": request_id,
                        "step": "routing",
                        "payload": route.model_dump(mode="json"),
                        "timestamp_ms": int(time.time() * 1000),
                    },
                )

            if not workers:
                next_mode = self._reliability.next_mode(current_mode)
                if next_mode is None:
                    duration_ms = int((time.perf_counter() - started_at) * 1000)
                    response = self._build_response(
                        request=request,
                        response_mode=current_mode,
                        worker_results=all_worker_results,
                        judge_decision=JudgeDecision(
                            strategy="routing_failure",
                            summary="No workers available after routing and downgrade checks.",
                            confidence=0.0,
                            final_answer="No eligible worker models remained after routing and budget checks.",
                            used_facts=[],
                            conflicts=[],
                            rejected_parts=[],
                            contradictions=[],
                            rankings=[],
                            citations=[],
                            judge_model=judge_model.id if judge_model else None,
                        ),
                        cached=False,
                        request_id=request_id,
                        duration_ms=duration_ms,
                        route=route,
                        attempted_modes=attempted_modes + [current_mode],
                    )
                    await self._finalize_request_log(request_id, response, duration_ms, "failed", all_worker_results)
                    if emit:
                        await emit("progress", {"request_id": request_id, "percent": 100, "stage": "done", "message": "Routing failed."})
                        await emit("final", response.model_dump())
                    return response

                attempted_modes.append(current_mode)
                current_mode = next_mode
                if emit:
                    await emit(
                        "debug",
                        {
                            "request_id": request_id,
                            "step": "downgrade",
                            "payload": {"reason": "no_workers", "next_mode": current_mode.value},
                            "timestamp_ms": int(time.time() * 1000),
                        },
                    )
                continue

            self._logger.info(
                "request_id=%s route mode=%s query_type=%s complexity=%s models=%s estimated_tokens=%s budget=%s",
                request_id,
                current_mode.value,
                route.query_type.value,
                route.complexity.value,
                route.selected_model_ids,
                route.estimated_total_tokens,
                route.token_budget,
            )

            if emit:
                await emit(
                    "started",
                    {
                        "request_id": request_id,
                        "mode": current_mode.value,
                        "worker_count": len(workers),
                        "models": [item.id for item in workers],
                        "model_labels": [item.label for item in workers],
                    },
                )
                await emit(
                    "progress",
                    {
                        "request_id": request_id,
                        "percent": 12,
                        "stage": "launch_models",
                        "message": f"Routed to {len(workers)} model(s) for {route.query_type.value}.",
                    },
                )
                for item in workers:
                    await emit(
                        "model_status",
                        {
                            "request_id": request_id,
                            "model_id": item.id,
                            "label": item.label,
                            "provider": item.provider,
                            "status": "pending",
                            "routed_score": route.model_scores.get(item.id),
                        },
                    )
                await emit(
                    "progress",
                    {
                        "request_id": request_id,
                        "percent": 20,
                        "stage": "receiving_answers",
                        "message": "Waiting for model outputs.",
                    },
                )

            worker_results = await self._run_workers(
                workers=workers,
                prompt=request.prompt,
                mode=current_mode,
                request_id=request_id,
                emit=emit,
                score_map=route.model_scores,
            )
            all_worker_results.extend(worker_results)
            successful_workers = len([item for item in worker_results if item.status == "ok"])

            if successful_workers < len(workers) and self._reliability.should_downgrade(current_mode, successful_workers):
                next_mode = self._reliability.next_mode(current_mode)
                if next_mode is not None:
                    attempted_modes.append(current_mode)
                    self._logger.warning(
                        "request_id=%s downgrade from=%s to=%s successful_workers=%s",
                        request_id,
                        current_mode.value,
                        next_mode.value,
                        successful_workers,
                    )
                    if emit:
                        await emit(
                            "debug",
                            {
                                "request_id": request_id,
                                "step": "downgrade",
                                "payload": {
                                    "reason": "low_success",
                                    "from_mode": current_mode.value,
                                    "to_mode": next_mode.value,
                                    "successful_workers": successful_workers,
                                },
                                "timestamp_ms": int(time.time() * 1000),
                            },
                        )
                        await emit(
                            "progress",
                            {
                                "request_id": request_id,
                                "percent": 22,
                                "stage": "queued",
                                "message": f"Downgrading to {next_mode.value} after worker failures.",
                            },
                        )
                    current_mode = next_mode
                    continue

            if emit:
                await emit(
                    "progress",
                    {
                        "request_id": request_id,
                        "percent": 84,
                        "stage": "judge_analysis",
                        "message": "Judge is comparing model outputs.",
                    },
                )
            judge_decision = await self._judge.evaluate(request.prompt, current_mode, worker_results, judge_model)
            duration_ms = int((time.perf_counter() - started_at) * 1000)
            if emit:
                await emit(
                    "progress",
                    {
                        "request_id": request_id,
                        "percent": 94,
                        "stage": "final_assembly",
                        "message": "Building the final answer.",
                    },
                )
            response = self._build_response(
                request=request,
                response_mode=current_mode,
                worker_results=all_worker_results,
                judge_decision=judge_decision,
                cached=False,
                request_id=request_id,
                duration_ms=duration_ms,
                route=route.model_copy(update={"downgraded_from": attempted_modes}),
                attempted_modes=attempted_modes + [current_mode],
            )
            await self._finalize_request_log(
                request_id=request_id,
                response=response,
                duration_ms=duration_ms,
                status="degraded_completed" if attempted_modes else "completed",
                worker_results=all_worker_results,
            )
            if emit:
                await emit(
                    "judge",
                    {
                        "request_id": request_id,
                        "strategy": judge_decision.strategy,
                        "summary": judge_decision.summary,
                        "confidence": judge_decision.confidence,
                        "judge_model": judge_decision.judge_model,
                    },
                )
                await emit(
                    "progress",
                    {
                        "request_id": request_id,
                        "percent": 100,
                        "stage": "done",
                        "message": "Final answer synthesized.",
                    },
                )
                await emit("final", response.model_dump())
            self._logger.info(
                "request_id=%s completed mode=%s duration_ms=%s confidence=%.2f strategy=%s",
                request_id,
                current_mode.value,
                duration_ms,
                response.confidence,
                judge_decision.strategy,
            )
            return response

    async def _run_workers(
        self,
        workers: list[ModelDescriptor],
        prompt: str,
        mode: Mode,
        request_id: int,
        emit: Emitter | None,
        score_map: dict[str, float],
    ) -> list[WorkerResponse]:
        if emit and len(workers) == 1:
            result = await self._run_worker(
                workers[0],
                prompt,
                mode,
                request_id,
                score_map.get(workers[0].id),
                emit=emit,
            )
            await emit("worker_result", result.model_dump())
            await emit(
                "model_status",
                {
                    "request_id": request_id,
                    "model_id": result.model_id,
                    "label": result.label,
                    "provider": result.provider,
                    "status": result.status,
                    "latency_ms": result.latency_ms,
                    "error": result.error,
                    "skipped_reason": result.skipped_reason,
                    "routed_score": result.routed_score,
                },
            )
            await emit(
                "progress",
                {
                    "request_id": request_id,
                    "percent": 78,
                    "stage": "receiving_answers",
                    "message": "Workers completed: 1/1",
                },
            )
            return [result]

        tasks = [
            asyncio.create_task(self._run_worker(model, prompt, mode, request_id, score_map.get(model.id)))
            for model in workers
        ]
        results: list[WorkerResponse] = []
        completed_count = 0
        for task in asyncio.as_completed(tasks):
            result = await task
            results.append(result)
            completed_count += 1
            self._logger.info(
                "request_id=%s worker_result model=%s status=%s attempts=%s latency_ms=%s routed_score=%.2f",
                request_id,
                result.model_id,
                result.status,
                result.attempts,
                result.latency_ms,
                result.routed_score or 0.0,
            )
            if emit:
                await emit("worker_result", result.model_dump())
                await emit(
                    "model_status",
                    {
                        "request_id": request_id,
                        "model_id": result.model_id,
                        "label": result.label,
                        "provider": result.provider,
                        "status": result.status,
                        "latency_ms": result.latency_ms,
                        "error": result.error,
                        "skipped_reason": result.skipped_reason,
                        "routed_score": result.routed_score,
                    },
                )
                await emit(
                    "progress",
                    {
                        "request_id": request_id,
                        "percent": 18 + int((completed_count / max(len(workers), 1)) * 56),
                        "stage": "receiving_answers",
                        "message": f"Workers completed: {completed_count}/{len(workers)}",
                    },
                )
                if result.error or result.skipped_reason:
                    await emit(
                        "debug",
                        {
                            "request_id": request_id,
                            "step": "worker_result",
                            "payload": {
                                "model_id": result.model_id,
                                "status": result.status,
                                "attempts": result.attempts,
                                "error": result.error,
                                "skipped_reason": result.skipped_reason,
                            },
                            "timestamp_ms": int(time.time() * 1000),
                        },
                    )
        return results

    async def _run_worker(
        self,
        model: ModelDescriptor,
        prompt: str,
        mode: Mode,
        request_id: int,
        routed_score: float | None,
        emit: Emitter | None = None,
    ) -> WorkerResponse:
        provider = self._providers.get(model.provider)
        if not provider:
            result = WorkerResponse(
                model_id=model.id,
                label=model.label,
                provider=model.provider,
                status="error",
                error=f"Provider '{model.provider}' is not registered.",
                routed_score=routed_score,
            )
            await self._store.log_model_result(request_id, result)
            return result

        model_available, model_unavailable_reason = await provider.is_model_available(model)
        if not model_available:
            result = WorkerResponse(
                model_id=model.id,
                label=model.label,
                provider=model.provider,
                status="skipped",
                error=model_unavailable_reason or f"Model '{model.model}' is unavailable.",
                skipped_reason="model_unavailable",
                routed_score=routed_score,
            )
            await self._store.log_model_result(request_id, result)
            return result

        allowed, circuit_reason = self._reliability.can_attempt(model.id)
        if not allowed:
            result = WorkerResponse(
                model_id=model.id,
                label=model.label,
                provider=model.provider,
                status="skipped",
                error="Circuit breaker is open for this model.",
                skipped_reason=circuit_reason,
                routed_score=routed_score,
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
                skipped_reason="daily_limit",
                routed_score=routed_score,
            )
            await self._store.log_model_result(request_id, result)
            return result

        await self._store.increment_model_usage(model.id)
        start = time.perf_counter()
        system_prompt = model.system_prompt or worker_prompt(mode)
        if emit:
            await emit(
                "model_status",
                {
                    "request_id": request_id,
                    "model_id": model.id,
                    "label": model.label,
                    "provider": model.provider,
                    "status": "running",
                    "routed_score": routed_score,
                },
            )
        if emit and provider.supports_streaming():
            try:
                result = await self._run_streaming_worker(
                    provider=provider,
                    model=model,
                    prompt=prompt,
                    system_prompt=system_prompt,
                    request_id=request_id,
                    routed_score=routed_score,
                    started_at=start,
                    emit=emit,
                )
                await self._store.log_model_result(request_id, result)
                return result
            except Exception:
                pass

        provider_result, attempts, _ = await self._reliability.call_with_retry(
            model.id,
            lambda: provider.generate(
                model=model,
                prompt=prompt,
                system_prompt=system_prompt,
                json_mode=False,
            ),
        )
        latency_ms = int((time.perf_counter() - start) * 1000)
        if provider_result is not None and provider_result.text.strip():
            result = WorkerResponse(
                model_id=model.id,
                label=model.label,
                provider=model.provider,
                status="ok",
                text=provider_result.text.strip(),
                latency_ms=latency_ms,
                prompt_tokens=provider_result.prompt_tokens,
                completion_tokens=provider_result.completion_tokens,
                attempts=attempts,
                routed_score=routed_score,
            )
        else:
            result = WorkerResponse(
                model_id=model.id,
                label=model.label,
                provider=model.provider,
                status="error",
                latency_ms=latency_ms,
                error="Model request failed.",
                attempts=attempts,
                routed_score=routed_score,
            )

        await self._store.log_model_result(request_id, result)
        return result

    async def _run_streaming_worker(
        self,
        provider: BaseProvider,
        model: ModelDescriptor,
        prompt: str,
        system_prompt: str,
        request_id: int,
        routed_score: float | None,
        started_at: float,
        emit: Emitter,
    ) -> WorkerResponse:
        await emit(
            "answer_started",
            {
                "request_id": request_id,
                "model_id": model.id,
                "label": model.label,
                "provider": model.provider,
            },
        )
        chunks: list[str] = []
        async for chunk in provider.stream_generate(
            model=model,
            prompt=prompt,
            system_prompt=system_prompt,
            json_mode=False,
        ):
            chunks.append(chunk)
            await emit(
                "answer_delta",
                {
                    "request_id": request_id,
                    "model_id": model.id,
                    "delta": chunk,
                },
            )

        latency_ms = int((time.perf_counter() - started_at) * 1000)
        text = "".join(chunks).strip()
        if not text:
            raise ValueError("Empty stream")
        return WorkerResponse(
            model_id=model.id,
            label=model.label,
            provider=model.provider,
            status="ok",
            text=text,
            latency_ms=latency_ms,
            attempts=1,
            routed_score=routed_score,
        )

    async def _finalize_request_log(
        self,
        request_id: int,
        response: ChatResponse,
        duration_ms: int,
        status: str,
        worker_results: list[WorkerResponse],
    ) -> None:
        await self._store.finalize_request_log(
            request_id=request_id,
            final_answer=response.final_answer,
            confidence=response.confidence,
            judge_strategy=response.metadata.get("judge_strategy", ""),
            judge_model=response.judge_model,
            status=status,
            duration_ms=duration_ms,
            worker_count=len(worker_results),
            successful_workers=len([item for item in worker_results if item.status == "ok"]),
        )

    def _build_response(
        self,
        request: ChatRequest,
        response_mode: Mode,
        worker_results: list[WorkerResponse],
        judge_decision: JudgeDecision,
        cached: bool,
        request_id: int,
        duration_ms: int,
        route,
        attempted_modes: list[Mode],
    ) -> ChatResponse:
        return ChatResponse(
            mode=response_mode,
            cached=cached,
            confidence=judge_decision.confidence,
            judge_summary=judge_decision.summary,
            final_answer=judge_decision.final_answer,
            used_facts=judge_decision.used_facts,
            conflicts=judge_decision.conflicts,
            rejected_parts=judge_decision.rejected_parts,
            contradictions=judge_decision.conflicts,
            rankings=judge_decision.rankings,
            citations=judge_decision.citations,
            worker_results=worker_results if request.include_raw_outputs else [],
            judge_model=judge_decision.judge_model,
            metadata={
                "request_id": request_id,
                "duration_ms": duration_ms,
                "debug_enabled": request.debug,
                "judge_strategy": judge_decision.strategy,
                "requested_mode": request.mode.value,
                "effective_mode": response_mode.value,
                "attempted_modes": [item.value for item in attempted_modes],
                "routing": route.model_dump(mode="json") if hasattr(route, "model_dump") else route,
                "worker_count": len(worker_results),
                "reported_worker_tokens": sum(
                    (w.prompt_tokens or 0) + (w.completion_tokens or 0) for w in worker_results
                ),
                "successful_workers": len([item for item in worker_results if item.status == "ok"]),
                "token_budget": route.token_budget if hasattr(route, "token_budget") else request.token_budget,
            },
        )

    def _build_cache_key(self, request: ChatRequest) -> str:
        return stable_hash(
            [
                self._cache_scope,
                request.prompt,
                request.mode.value,
                str(request.include_raw_outputs),
                str(request.debug),
                str(request.token_budget or ""),
            ]
        )

    def _serialize_event(self, event_name: str, payload: dict[str, Any]) -> str:
        event = StreamEvent(event=event_name, data=payload)
        return json.dumps(event.model_dump(), ensure_ascii=False) + "\n"

    async def _collect_provider_availability(self) -> dict[str, dict[str, str | bool | None]]:
        states: dict[str, dict[str, str | bool | None]] = {}
        for name, provider in self._providers.items():
            available, reason = await provider.check_availability()
            states[name] = {"available": available, "reason": reason}
        return states
