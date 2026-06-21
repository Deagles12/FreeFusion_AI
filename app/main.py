from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.schemas import ChatRequest
from app.services.bootstrap import AppServices, build_services
from app.services.runtime_checks import RuntimeDiagnostics


def create_app() -> FastAPI:
    settings = get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.services = await build_services(settings)
        yield

    app = FastAPI(title=settings.app_name, debug=settings.debug, lifespan=lifespan)
    app.mount("/static", StaticFiles(directory=str(settings.static_dir)), name="static")

    @app.get("/")
    async def index():
        return FileResponse(settings.static_dir / "index.html")

    @app.get("/api/health")
    async def health():
        return {"status": "ok", "app": settings.app_name}

    @app.get("/api/models")
    async def list_models(request: Request):
        services: AppServices = request.app.state.services
        return {
            "models": [item.model_dump() for item in services.registry.all_models()],
            "allow_paid_models": settings.allow_paid_models,
        }

    @app.get("/api/diagnostics")
    async def diagnostics(request: Request):
        services: AppServices = request.app.state.services
        checker = RuntimeDiagnostics(settings, services.registry, services.providers)
        return await checker.collect()

    @app.get("/api/logs/recent")
    async def recent_logs(request: Request, limit: int = 15):
        services: AppServices = request.app.state.services
        normalized_limit = max(1, min(limit, 50))
        logs = await services.store.recent_request_logs(normalized_limit)
        return {"logs": [item.model_dump() for item in logs]}

    @app.post("/api/chat")
    async def chat(payload: ChatRequest, request: Request):
        services: AppServices = request.app.state.services
        try:
            return await services.orchestrator.chat(payload)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/chat/stream")
    async def chat_stream(payload: ChatRequest, request: Request):
        services: AppServices = request.app.state.services
        try:
            stream = services.orchestrator.stream_chat(payload)
            return StreamingResponse(stream, media_type="application/x-ndjson")
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    return app


app = create_app()
