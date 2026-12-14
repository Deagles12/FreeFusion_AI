import shutil

from app.config import Settings
from app.services.model_registry import ModelRegistry
from app.services.providers.base import BaseProvider


class RuntimeDiagnostics:
    def __init__(
        self,
        settings: Settings,
        registry: ModelRegistry | None = None,
        providers: dict[str, BaseProvider] | None = None,
    ):
        self._settings = settings
        self._registry = registry
        self._providers = providers or {}

    async def collect(self) -> dict:
        provider_states: dict[str, dict[str, str | bool | None]] = {}
        for name, provider in self._providers.items():
            available, reason = await provider.check_availability()
            provider_states[name] = {"available": available, "reason": reason}

        routable_worker_models: list[str] = []
        routable_judge_models: list[str] = []
        if self._registry:
            for model in self._registry.all_models():
                provider_available = provider_states.get(model.provider, {}).get("available", False)
                if not model.enabled or not provider_available:
                    continue
                if not self._settings.allow_paid_models and not model.free_tier_only:
                    continue
                installed, _ = await self._providers[model.provider].is_model_available(model)
                if not installed:
                    continue
                if model.has_role("worker"):
                    routable_worker_models.append(model.id)
                if model.has_role("judge"):
                    routable_judge_models.append(model.id)

        return {
            "executables": {
                "ollama": shutil.which("ollama") is not None,
                "docker": shutil.which("docker") is not None,
            },
            "services": {
                "ollama_api_reachable": provider_states.get("ollama", {}).get("available", False),
                "routing_ready": bool(routable_worker_models),
            },
            "api_keys": {
                "openrouter_configured": bool(self._settings.openrouter_api_key),
                "gemini_configured": bool(self._settings.gemini_api_key),
                "telegram_configured": bool(self._settings.telegram_bot_token),
            },
            "providers": provider_states,
            "routing": {
                "routable_worker_models": routable_worker_models,
                "routable_judge_models": routable_judge_models,
            },
        }
