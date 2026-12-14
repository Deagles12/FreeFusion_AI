from dataclasses import dataclass

from app.config import Settings, get_settings
from app.services.judge import JudgeService
from app.services.logging_setup import configure_logging
from app.services.model_registry import ModelRegistry
from app.services.orchestrator import Orchestrator
from app.services.providers.gemini import GeminiProvider
from app.services.providers.ollama import OllamaProvider
from app.services.providers.openrouter import OpenRouterProvider
from app.services.providers.base import BaseProvider
from app.services.reliability import ReliabilityService
from app.services.routing import RoutingService
from app.services.sqlite_store import SQLiteStore


@dataclass
class AppServices:
    store: SQLiteStore
    registry: ModelRegistry
    providers: dict[str, BaseProvider]
    orchestrator: Orchestrator


async def build_services(settings: Settings | None = None) -> AppServices:
    settings = settings or get_settings()
    configure_logging(settings)
    store = SQLiteStore(settings.db_file)
    await store.initialize()
    registry = ModelRegistry(settings.models_file, settings.allow_paid_models)
    providers = {
        "ollama": OllamaProvider(settings),
        "openrouter": OpenRouterProvider(settings),
        "gemini": GeminiProvider(settings),
    }
    try:
        from app.services.providers.local_transformers import LocalTransformersProvider
    except ModuleNotFoundError as exc:
        if exc.name not in {"torch", "transformers"}:
            raise
    else:
        providers["local_transformers"] = LocalTransformersProvider(settings)
    judge = JudgeService(providers)
    router = RoutingService(settings, registry)
    reliability = ReliabilityService(settings)
    orchestrator = Orchestrator(settings, store, registry, providers, judge, router, reliability)
    return AppServices(store=store, registry=registry, providers=providers, orchestrator=orchestrator)
