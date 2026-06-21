import json

from app.schemas import Mode, ModelDescriptor, ModelRegistryPayload


class ModelRegistry:
    MODE_TARGETS = {
        Mode.FAST: 2,
        Mode.BALANCED: 3,
        Mode.DEEP: 5,
        Mode.LOCAL: 3,
    }

    def __init__(self, path, allow_paid_models: bool):
        self._allow_paid_models = allow_paid_models
        payload = json.loads(path.read_text(encoding="utf-8"))
        parsed = ModelRegistryPayload.model_validate(payload)
        self._models = sorted(parsed.models, key=lambda item: item.priority)

    def all_models(self) -> list[ModelDescriptor]:
        return list(self._models)

    def candidate_workers(self, mode: Mode) -> list[ModelDescriptor]:
        return [
            item
            for item in self._models
            if item.enabled
            and item.has_role("worker")
            and item.supports_mode(mode)
            and (self._allow_paid_models or item.free_tier_only)
            and (mode != Mode.LOCAL or item.is_local)
        ]

    def list_workers(self, mode: Mode) -> list[ModelDescriptor]:
        candidates = self.candidate_workers(mode)
        target = self.MODE_TARGETS[mode]
        return candidates[:target] if len(candidates) > target else candidates

    def get_judge(self, mode: Mode, available_providers: set[str] | None = None) -> ModelDescriptor | None:
        for item in self._models:
            if not item.enabled or not item.has_role("judge") or not item.supports_mode(mode):
                continue
            if not self._allow_paid_models and not item.free_tier_only:
                continue
            if mode == Mode.LOCAL and not item.is_local:
                continue
            if available_providers is not None and item.provider not in available_providers:
                continue
            return item
        return None
