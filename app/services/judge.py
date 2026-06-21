import re
from collections import defaultdict

from app.schemas import Citation, JudgeDecision, Mode, UsedFact, WorkerResponse
from app.services.model_registry import ModelRegistry
from app.services.prompts import JUDGE_SYSTEM_PROMPT, build_judge_prompt
from app.services.providers.base import BaseProvider, ProviderError
from app.utils import clamp_confidence, extract_json_object


class JudgeService:
    def __init__(self, registry: ModelRegistry, providers: dict[str, BaseProvider]):
        self._registry = registry
        self._providers = providers

    async def evaluate(self, prompt: str, mode: Mode, worker_results: list[WorkerResponse]) -> JudgeDecision:
        provider_states = await self._provider_availability()
        available_providers = {name for name, is_available in provider_states.items() if is_available}
        judge_model = self._registry.get_judge(mode, available_providers)
        successful = [item for item in worker_results if item.status == "ok" and item.text.strip()]

        if len(successful) <= 1:
            return self._heuristic_judge(successful)

        if judge_model and judge_model.provider == "local_transformers":
            return self._heuristic_judge(successful)

        if judge_model and successful:
            provider = self._providers.get(judge_model.provider)
            if provider:
                try:
                    raw = await provider.generate(
                        model=judge_model,
                        prompt=build_judge_prompt(prompt, mode, worker_results),
                        system_prompt=JUDGE_SYSTEM_PROMPT,
                        json_mode=True,
                    )
                    payload = extract_json_object(raw.text)
                    if payload:
                        conflicts = [
                            str(item).strip() for item in payload.get("conflicts", []) if str(item).strip()
                        ]
                        used_facts = self._parse_used_facts(payload.get("used_facts", []), worker_results)
                        rejected_parts = [
                            str(item).strip()
                            for item in payload.get("rejected_parts", [])
                            if str(item).strip()
                        ][:8]
                        return JudgeDecision(
                            strategy="model_judge_v2",
                            summary=str(payload.get("summary", "Judge completed comparison.")),
                            confidence=clamp_confidence(float(payload.get("confidence", 0.5))),
                            final_answer=str(payload.get("final_answer", "")).strip() or successful[0].text,
                            used_facts=used_facts,
                            conflicts=conflicts,
                            rejected_parts=rejected_parts,
                            contradictions=conflicts,
                            rankings=[
                                str(item).strip()
                                for item in payload.get("rankings", [])
                                if str(item).strip()
                            ],
                            citations=self._parse_citations(payload.get("citations", []), worker_results),
                            judge_model=judge_model.id,
                        )
                except (ProviderError, ValueError, TypeError, Exception):
                    pass

        return self._heuristic_judge(successful)

    async def _provider_availability(self) -> dict[str, bool]:
        states: dict[str, bool] = {}
        for name, provider in self._providers.items():
            available, _ = await provider.check_availability()
            states[name] = available
        return states

    def _heuristic_judge(self, successful: list[WorkerResponse]) -> JudgeDecision:
        if not successful:
            return JudgeDecision(
                strategy="heuristic_judge_v2",
                summary="No worker produced a usable answer.",
                confidence=0.0,
                final_answer="No model returned a usable answer. Check provider configuration and limits.",
                used_facts=[],
                conflicts=[],
                rejected_parts=[],
                contradictions=[],
                rankings=[],
                citations=[],
                judge_model=None,
            )

        if len(successful) == 1:
            only = successful[0]
            used_chunks = _extract_chunks(only.text)[:4]
            return JudgeDecision(
                strategy="heuristic_judge_v2",
                summary="Only one worker answered, so the final answer mirrors that output.",
                confidence=0.42,
                final_answer=_assemble_answer(used_chunks),
                used_facts=[
                    UsedFact(text=chunk, source_model_id=only.model_id, source_label=only.label, support_count=1)
                    for chunk in used_chunks
                ],
                conflicts=[],
                rejected_parts=[],
                contradictions=[],
                rankings=[only.model_id],
                citations=[_build_citation(only, "Single available answer.")],
                judge_model=None,
            )

        chunks_by_model: dict[str, list[str]] = {item.model_id: _extract_chunks(item.text) for item in successful}
        chunk_records = []
        for item in successful:
            for chunk in chunks_by_model[item.model_id]:
                support_models = _find_supporting_models(chunk, item.model_id, chunks_by_model)
                support_count = 1 + len(support_models)
                score = _chunk_score(chunk, item.routed_score or 0.5, support_count)
                chunk_records.append(
                    {
                        "chunk": chunk,
                        "model_id": item.model_id,
                        "label": item.label,
                        "score": score,
                        "support_models": support_models,
                        "support_count": support_count,
                    }
                )

        conflicts = _detect_conflicts(successful, chunks_by_model)
        if conflicts:
            for conflict in conflicts[:3]:
                pass

        rankings = _rank_models(successful)
        primary_model_id = rankings[0]
        primary_records = [
            {
                "chunk": chunk,
                "model_id": item.model_id,
                "label": item.label,
                "score": _chunk_score(
                    chunk,
                    item.routed_score or 0.5,
                    1 + len(_find_supporting_models(chunk, item.model_id, chunks_by_model)),
                ),
                "support_models": _find_supporting_models(chunk, item.model_id, chunks_by_model),
                "support_count": 1 + len(_find_supporting_models(chunk, item.model_id, chunks_by_model)),
            }
            for item in successful
            if item.model_id == primary_model_id
            for chunk in chunks_by_model[item.model_id]
        ]

        chunk_records.sort(key=lambda entry: entry["score"], reverse=True)
        chosen: list[dict] = []
        rejected_parts: list[str] = []
        seen = set()

        for record in primary_records:
            normalized = _normalize_line(record["chunk"])
            if normalized in seen:
                continue
            if record["support_count"] <= 1 and record["score"] < 0.5:
                rejected_parts.append(record["chunk"])
                continue
            seen.add(normalized)
            chosen.append(record)
            if len(chosen) >= 5:
                break

        for record in chunk_records:
            normalized = _normalize_line(record["chunk"])
            if normalized in seen:
                continue
            if record["support_count"] <= 1 and record["score"] < 0.58:
                rejected_parts.append(record["chunk"])
                continue
            seen.add(normalized)
            chosen.append(record)
            if len(chosen) >= 6:
                break

        for conflict in conflicts[:3]:
            rejected_parts.append(conflict)
        used_facts = [
            UsedFact(
                text=record["chunk"],
                source_model_id=record["model_id"],
                source_label=record["label"],
                support_count=record["support_count"],
            )
            for record in chosen[:6]
        ]
        citations = [
            Citation(
                model_id=record["model_id"],
                label=record["label"],
                reason="High-support fragment used in synthesis.",
                excerpt=record["chunk"][:280],
            )
            for record in chosen[:4]
        ]
        confidence = clamp_confidence(
            0.28
            + min(0.42, sum(record["support_count"] for record in chosen[:4]) / max(len(successful) * 8, 1))
            + min(0.2, len(chosen) * 0.03)
            - min(0.18, len(conflicts) * 0.04)
        )
        summary = "Final answer synthesized from high-support fragments across worker outputs."
        return JudgeDecision(
            strategy="heuristic_judge_v2",
            summary=summary,
            confidence=confidence,
            final_answer=_assemble_answer([record["chunk"] for record in chosen]),
            used_facts=used_facts,
            conflicts=conflicts,
            rejected_parts=rejected_parts[:8],
            contradictions=conflicts,
            rankings=rankings,
            citations=citations,
            judge_model=None,
        )

    def _parse_citations(self, raw_citations, worker_results: list[WorkerResponse]) -> list[Citation]:
        if not isinstance(raw_citations, list):
            return []

        by_id = {item.model_id: item for item in worker_results}
        citations: list[Citation] = []
        for item in raw_citations:
            if not isinstance(item, dict):
                continue
            model_id = str(item.get("model_id", "")).strip()
            source = by_id.get(model_id)
            if not model_id or source is None:
                continue
            citations.append(
                Citation(
                    model_id=model_id,
                    label=source.label,
                    reason=str(item.get("reason", "Used in final synthesis.")).strip() or "Used in final synthesis.",
                    excerpt=str(item.get("excerpt", "")).strip()[:280],
                )
            )
        return citations[:4]

    def _parse_used_facts(self, raw_facts, worker_results: list[WorkerResponse]) -> list[UsedFact]:
        if not isinstance(raw_facts, list):
            return []
        labels = {item.model_id: item.label for item in worker_results}
        parsed: list[UsedFact] = []
        for item in raw_facts:
            if not isinstance(item, dict):
                continue
            model_id = str(item.get("source_model_id", "")).strip()
            text = str(item.get("text", "")).strip()
            if not model_id or not text:
                continue
            parsed.append(
                UsedFact(
                    text=text[:320],
                    source_model_id=model_id,
                    source_label=labels.get(model_id, model_id),
                    support_count=int(item.get("support_count", 1) or 1),
                )
            )
        return parsed[:8]


def _extract_chunks(text: str) -> list[str]:
    paragraphs = [part.strip() for part in re.split(r"\n{2,}", text) if part.strip()]
    chunks: list[str] = []
    for paragraph in paragraphs:
        if len(paragraph) <= 220:
            chunks.append(paragraph)
            continue
        sentences = re.split(r"(?<=[.!?])\s+", paragraph)
        for sentence in sentences:
            cleaned = sentence.strip()
            if cleaned:
                chunks.append(cleaned)
    return chunks[:16]


def _find_supporting_models(chunk: str, source_model_id: str, chunks_by_model: dict[str, list[str]]) -> list[str]:
    supporters: list[str] = []
    left = _tokenize(chunk)
    for model_id, chunks in chunks_by_model.items():
        if model_id == source_model_id:
            continue
        for other in chunks:
            if _jaccard(left, _tokenize(other)) >= 0.42:
                supporters.append(model_id)
                break
    return supporters


def _chunk_score(chunk: str, routed_score: float, support_count: int) -> float:
    density = min(1.0, len(chunk) / 180)
    number_bonus = 0.05 if re.search(r"\d", chunk) else 0.0
    return routed_score * 0.45 + min(0.4, support_count * 0.14) + density * 0.1 + number_bonus


def _rank_models(successful: list[WorkerResponse]) -> list[str]:
    scored = sorted(
        successful,
        key=lambda item: (
            item.routed_score or 0.0,
            len(item.text),
            -(item.latency_ms or 0),
        ),
        reverse=True,
    )
    return [item.model_id for item in scored]


def _detect_conflicts(successful: list[WorkerResponse], chunks_by_model: dict[str, list[str]]) -> list[str]:
    conflicts: list[str] = []
    seen = set()
    negations = {"not", "no", "never", "cannot", "can't", "isn't", "aren't", "won't"}
    for left in successful:
        for right in successful:
            if left.model_id >= right.model_id:
                continue
            for left_chunk in chunks_by_model[left.model_id]:
                for right_chunk in chunks_by_model[right.model_id]:
                    pair_key = (_normalize_line(left_chunk), _normalize_line(right_chunk))
                    if pair_key in seen:
                        continue
                    seen.add(pair_key)
                    overlap = _jaccard(_tokenize(left_chunk), _tokenize(right_chunk))
                    if overlap < 0.35:
                        continue
                    left_numbers = set(re.findall(r"\d+(?:\.\d+)?", left_chunk))
                    right_numbers = set(re.findall(r"\d+(?:\.\d+)?", right_chunk))
                    if left_numbers and right_numbers and left_numbers != right_numbers:
                        conflicts.append(
                            f"Numeric conflict between {left.model_id} and {right.model_id}: "
                            f"'{left_chunk[:120]}' vs '{right_chunk[:120]}'"
                        )
                        continue
                    left_negation = bool(negations & _tokenize(left_chunk))
                    right_negation = bool(negations & _tokenize(right_chunk))
                    if left_negation != right_negation:
                        conflicts.append(
                            f"Claim polarity conflict between {left.model_id} and {right.model_id}: "
                            f"'{left_chunk[:120]}' vs '{right_chunk[:120]}'"
                        )
    return conflicts[:8]


def _assemble_answer(chunks: list[str]) -> str:
    unique: list[str] = []
    seen = set()
    for chunk in chunks:
        normalized = _normalize_line(chunk)
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        unique.append(chunk.strip())
    return "\n\n".join(unique[:6])


def _tokenize(text: str) -> set[str]:
    return set(re.findall(r"[a-zA-Z0-9_']+", text.lower()))


def _jaccard(left: set[str], right: set[str]) -> float:
    if not left and not right:
        return 1.0
    if not left or not right:
        return 0.0
    union = left | right
    return len(left & right) / len(union)


def _build_citation(result: WorkerResponse, reason: str) -> Citation:
    excerpt = result.text.strip().split("\n")[0][:280]
    return Citation(
        model_id=result.model_id,
        label=result.label,
        reason=reason,
        excerpt=excerpt,
    )


def _normalize_line(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())
