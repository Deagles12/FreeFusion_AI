import re

from app.schemas import Citation, JudgeDecision, Mode, WorkerResponse
from app.services.model_registry import ModelRegistry
from app.services.prompts import JUDGE_SYSTEM_PROMPT, build_judge_prompt
from app.services.providers.base import BaseProvider, ProviderError
from app.utils import clamp_confidence, extract_json_object


class JudgeService:
    def __init__(self, registry: ModelRegistry, providers: dict[str, BaseProvider]):
        self._registry = registry
        self._providers = providers

    async def evaluate(self, prompt: str, mode: Mode, worker_results: list[WorkerResponse]) -> JudgeDecision:
        judge_model = self._registry.get_judge(mode)
        successful = [item for item in worker_results if item.status == "ok" and item.text.strip()]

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
                        return JudgeDecision(
                            strategy="model_judge",
                            summary=str(payload.get("summary", "Judge completed comparison.")),
                            confidence=clamp_confidence(float(payload.get("confidence", 0.5))),
                            final_answer=str(payload.get("final_answer", "")).strip() or successful[0].text,
                            contradictions=[
                                str(item).strip()
                                for item in payload.get("contradictions", [])
                                if str(item).strip()
                            ],
                            rankings=[
                                str(item).strip()
                                for item in payload.get("rankings", [])
                                if str(item).strip()
                            ],
                            citations=self._parse_citations(payload.get("citations", []), worker_results),
                            judge_model=judge_model.id,
                        )
                except (ProviderError, ValueError, TypeError):
                    pass

        return self._heuristic_judge(successful)

    def _heuristic_judge(self, successful: list[WorkerResponse]) -> JudgeDecision:
        if not successful:
            return JudgeDecision(
                strategy="heuristic_judge",
                summary="No worker produced a usable answer.",
                confidence=0.0,
                final_answer="No model returned a usable answer. Check provider configuration and limits.",
                contradictions=[],
                rankings=[],
                citations=[],
                judge_model=None,
            )

        if len(successful) == 1:
            only = successful[0]
            return JudgeDecision(
                strategy="heuristic_judge",
                summary="Only one worker answered, so the final answer mirrors that output.",
                confidence=0.42,
                final_answer=only.text,
                contradictions=[],
                rankings=[only.model_id],
                citations=[_build_citation(only, "Single available answer.")],
                judge_model=None,
            )

        scored = []
        token_sets = {item.model_id: _tokenize(item.text) for item in successful}
        max_length = max(len(item.text) for item in successful) or 1

        for item in successful:
            base = token_sets[item.model_id]
            overlaps = []
            for other in successful:
                if other.model_id == item.model_id:
                    continue
                overlaps.append(_jaccard(base, token_sets[other.model_id]))
            consensus = sum(overlaps) / len(overlaps) if overlaps else 0.0
            length_score = min(1.0, len(item.text) / max_length)
            score = consensus * 0.7 + length_score * 0.3
            scored.append((score, consensus, item))

        scored.sort(key=lambda row: row[0], reverse=True)
        best = scored[0][2]
        average_consensus = sum(row[1] for row in scored) / len(scored)

        contradictions = []
        for index, row in enumerate(scored[1:], start=1):
            if row[1] < 0.18:
                contradictions.append(
                    f"Low agreement between {best.model_id} and {row[2].model_id}; manual review may be needed."
                )

        confidence = clamp_confidence(0.35 + average_consensus * 0.55 + min(0.1, len(successful) * 0.02))
        supporting = [row[2] for row in scored[:2]]
        return JudgeDecision(
            strategy="heuristic_judge",
            summary="Final answer selected by agreement score and answer completeness.",
            confidence=confidence,
            final_answer=_merge_answers(best, supporting[1:] if len(supporting) > 1 else []),
            contradictions=contradictions,
            rankings=[row[2].model_id for row in scored],
            citations=[_build_citation(item, "High agreement or useful coverage.") for item in supporting],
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


def _merge_answers(best: WorkerResponse, others: list[WorkerResponse]) -> str:
    segments = [best.text.strip()]
    seen = {_normalize_line(line) for line in best.text.splitlines() if line.strip()}
    for other in others:
        for line in other.text.splitlines():
            normalized = _normalize_line(line)
            if len(normalized) < 24 or normalized in seen:
                continue
            seen.add(normalized)
            segments.append(line.strip())
            if len(segments) >= 5:
                return "\n\n".join(segment for segment in segments if segment)
    return "\n\n".join(segment for segment in segments if segment)


def _normalize_line(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())
