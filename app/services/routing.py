import math
import re

from app.config import Settings
from app.schemas import Complexity, Mode, ModelDescriptor, QueryType, RoutingDecision
from app.services.model_registry import ModelRegistry


class RoutingService:
    MODE_CAPS = {
        Mode.FAST: 2,
        Mode.BALANCED: 3,
        Mode.DEEP: 5,
        Mode.LOCAL: 3,
    }

    def __init__(self, settings: Settings, registry: ModelRegistry):
        self._settings = settings
        self._registry = registry

    def plan(
        self,
        prompt: str,
        requested_mode: Mode,
        token_budget: int | None,
        downgraded_from: list[Mode] | None = None,
        available_providers: set[str] | None = None,
        unavailable_models: set[str] | None = None,
    ) -> tuple[RoutingDecision, list[ModelDescriptor], ModelDescriptor | None]:
        query_type = self.classify_query_type(prompt)
        complexity = self.classify_complexity(prompt, query_type)
        budget = token_budget or self._default_budget(requested_mode)
        judge = self._registry.get_judge(requested_mode, available_providers)
        candidates = self._registry.candidate_workers(requested_mode)
        if available_providers is not None:
            candidates = [item for item in candidates if item.provider in available_providers]

        if unavailable_models:
            candidates = [item for item in candidates if item.id not in unavailable_models]
            if judge and judge.id in unavailable_models:
                judge = None

        scored: list[tuple[float, ModelDescriptor]] = []
        for model in candidates:
            scored.append((self._score_model(model, query_type, requested_mode), model))
        scored.sort(key=lambda item: item[0], reverse=True)

        target_count = self._target_worker_count(complexity, requested_mode)
        chosen_pairs = scored[:target_count]
        rationale = [
            f"query_type={query_type.value}",
            f"complexity={complexity.value}",
            f"mode_cap={self.MODE_CAPS[requested_mode]}",
        ]
        if available_providers is not None:
            rationale.append(f"available_providers={','.join(sorted(available_providers)) or 'none'}")

        if not chosen_pairs:
            decision = RoutingDecision(
                requested_mode=requested_mode,
                selected_mode=requested_mode,
                query_type=query_type,
                complexity=complexity,
                selected_model_ids=[],
                selected_model_labels=[],
                target_worker_count=0,
                estimated_total_tokens=0,
                token_budget=budget,
                downgraded_from=downgraded_from or [],
                rationale=rationale + ["no_available_candidates"],
                model_scores={},
            )
            return decision, [], judge

        chosen_pairs = self._fit_to_budget(chosen_pairs, judge, prompt, budget, rationale)
        models = [model for _, model in chosen_pairs]
        estimated_total_tokens = self.estimate_total_tokens(prompt, models, judge)
        decision = RoutingDecision(
            requested_mode=requested_mode,
            selected_mode=requested_mode,
            query_type=query_type,
            complexity=complexity,
            selected_model_ids=[model.id for model in models],
            selected_model_labels=[model.label for model in models],
            target_worker_count=len(models),
            estimated_total_tokens=estimated_total_tokens,
            token_budget=budget,
            downgraded_from=downgraded_from or [],
            rationale=rationale,
            model_scores={model.id: round(score, 4) for score, model in chosen_pairs},
        )
        return decision, models, judge

    def classify_query_type(self, prompt: str) -> QueryType:
        lowered = prompt.lower()
        if re.search(r"\bapi\b", lowered):
            return QueryType.CODING
        if any(
            token in lowered
            for token in [
                "def ",
                "class ",
                "function",
                "bug",
                "stack trace",
                "sql",
                "python",
                "javascript",
                "regex",
                "код",
                "помилка",
                "запит sql",
            ]
        ):
            return QueryType.CODING
        if any(
            token in lowered
            for token in ["story", "poem", "creative", "brainstorm", "name ideas", "slogan", "script", "істор", "вірш", "слоган", "ідеї"]
        ):
            return QueryType.CREATIVE
        if any(
            token in lowered
            for token in ["fact", "when", "where", "who", "what is", "according to", "date", "definition", "що таке", "коли", "де", "хто", "визначення"]
        ):
            return QueryType.FACTUAL
        if any(
            token in lowered
            for token in [
                "why",
                "prove",
                "derive",
                "analyze",
                "compare",
                "step by step",
                "logic",
                "reason",
                "чому",
                "порівняй",
                "аналіз",
                "крок",
                "як",
                "план",
            ]
        ):
            return QueryType.REASONING
        return QueryType.FACTUAL

    def classify_complexity(self, prompt: str, query_type: QueryType) -> Complexity:
        length = len(prompt.split())
        lines = len([line for line in prompt.splitlines() if line.strip()])
        signals = 0
        if length > 80:
            signals += 1
        if length > 180:
            signals += 1
        if lines > 8:
            signals += 1
        if query_type in {QueryType.REASONING, QueryType.CODING}:
            signals += 1
        if any(
            token in prompt.lower()
            for token in ["step by step", "architecture", "tradeoff", "optimize", "debug", "multi", "compare", "крок", "архітект", "порівн", "план", "devops", "noc"]
        ):
            signals += 1

        if signals >= 3:
            return Complexity.HARD
        if signals >= 1:
            return Complexity.NORMAL
        return Complexity.SIMPLE

    def estimate_total_tokens(
        self,
        prompt: str,
        workers: list[ModelDescriptor],
        judge: ModelDescriptor | None,
    ) -> int:
        prompt_estimate = max(80, math.ceil(len(prompt) / 4))
        worker_total = sum(prompt_estimate + item.max_tokens for item in workers)
        # JudgeService synthesizes locally without inference for a single answer.
        judge_total = 0
        if len(workers) > 1 and judge and judge.provider != "local_transformers":
            judge_total = prompt_estimate + sum(w.max_tokens for w in workers) + judge.max_tokens
        return worker_total + judge_total

    def _target_worker_count(self, complexity: Complexity, mode: Mode) -> int:
        cap = self.MODE_CAPS[mode]
        if complexity == Complexity.SIMPLE:
            return 1
        if complexity == Complexity.NORMAL:
            return min(cap, 3 if mode != Mode.FAST else 2)
        return cap

    def _score_model(self, model: ModelDescriptor, query_type: QueryType, mode: Mode) -> float:
        weights = {
            QueryType.REASONING: (0.42, 0.12, 0.12, 0.24),
            QueryType.CODING: (0.38, 0.16, 0.12, 0.22),
            QueryType.FACTUAL: (0.28, 0.2, 0.14, 0.28),
            QueryType.CREATIVE: (0.34, 0.16, 0.16, 0.18),
        }
        quality_w, speed_w, cost_w, reliability_w = weights[query_type]
        score = (
            model.quality_score * quality_w
            + model.speed_score * speed_w
            + model.cost_score * cost_w
            + model.reliability_score * reliability_w
        )
        if query_type in model.specialties:
            score += 0.12
        if mode == Mode.FAST:
            score += model.speed_score * 0.1
        elif mode == Mode.DEEP:
            score += model.quality_score * 0.1
        elif mode == Mode.LOCAL and model.is_local:
            score += 0.12
        return score

    def _fit_to_budget(
        self,
        chosen_pairs: list[tuple[float, ModelDescriptor]],
        judge: ModelDescriptor | None,
        prompt: str,
        budget: int,
        rationale: list[str],
    ) -> list[tuple[float, ModelDescriptor]]:
        current = list(chosen_pairs)
        while current and self.estimate_total_tokens(prompt, [model for _, model in current], judge) > budget:
            dropped = current.pop()
            rationale.append(f"budget_drop={dropped[1].id}")
        if not current and chosen_pairs:
            current = [chosen_pairs[0]]
            rationale.append("budget_forced_single_worker")
        return current

    def _default_budget(self, mode: Mode) -> int:
        if mode == Mode.FAST:
            return self._settings.token_budget_fast
        if mode == Mode.DEEP:
            return self._settings.token_budget_deep
        if mode == Mode.LOCAL:
            return self._settings.token_budget_local
        return self._settings.token_budget_balanced


def normalize_prompt(prompt: str) -> str:
    return re.sub(r"\s+", " ", prompt.strip().lower())
