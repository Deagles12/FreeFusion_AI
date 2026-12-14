import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import httpx
from fastapi.testclient import TestClient

from app.schemas import Mode, ModelDescriptor, QueryType, WorkerResponse
from app.services.judge import JudgeService
from app.services.providers.base import ProviderError, ProviderResponse
from app.services.providers.gemini import GeminiProvider
from app.services.providers.ollama import OllamaProvider
from app.services.routing import RoutingService


def model(name="llama3.1"):
    return ModelDescriptor(id="test", label="test", provider="ollama", model=name, max_tokens=100)


class TestRouting(unittest.TestCase):
    def test_api(self):
        from app.main import app
        with TestClient(app) as client:
            self.assertEqual(client.get("/api/health").json()["status"], "ok")
            self.assertEqual(client.post("/api/chat", json={"prompt": "   "}).status_code, 422)
            self.assertEqual(client.get("/").status_code, 200)

    def test_local_chat_and_cache(self):
        from app.main import app
        from app.config import get_settings
        with TemporaryDirectory() as tmp, patch.object(get_settings(), "database_path", str(Path(tmp) / "test.db")), TestClient(app) as client:
            app.state.services.providers.pop("local_transformers", None)
            provider = app.state.services.providers["ollama"]
            provider._fetch_tags = AsyncMock(return_value={"qwen2.5:7b"})
            provider.generate = AsyncMock(return_value=ProviderResponse(text="answer", raw={}, prompt_tokens=9, completion_tokens=3))
            payload = {"prompt": "hello", "mode": "local"}
            first = client.post("/api/chat", json=payload).json()
            self.assertEqual(first["final_answer"], "answer")
            self.assertFalse(first["cached"])
            self.assertEqual(first["metadata"]["reported_worker_tokens"], 12)
            hit = client.post("/api/chat", json=payload).json()
            self.assertTrue(hit["cached"])
            self.assertEqual(hit["metadata"]["reported_worker_tokens"], 0)
            routing = client.get("/api/diagnostics").json()["routing"]
            self.assertEqual(routing["routable_worker_models"], ["ollama-qwen25"])
            self.assertIn("cache_hit", client.post("/api/chat/stream", json=payload).text)
            provider.generate.assert_awaited_once()
            deep = client.post("/api/chat", json={**payload, "mode": "deep"}).json()
            self.assertEqual(deep["mode"], "deep")
            self.assertEqual(provider.generate.await_count, 2)
            self.assertEqual(provider.generate.call_args.kwargs["model"].model, "qwen2.5:7b")

    def test_classification(self):
        router = RoutingService(None, None)
        self.assertEqual(router.classify_query_type("Порівняй варіанти"), QueryType.REASONING)
        self.assertEqual(router.classify_query_type("Напиши вірш"), QueryType.CREATIVE)
        self.assertEqual(router.classify_query_type("Виправ код"), QueryType.CODING)
        self.assertEqual(router.classify_query_type("capital of Spain"), QueryType.FACTUAL)

    def test_budget(self):
        router = RoutingService(None, None)
        one = router.estimate_total_tokens("test", [model()], None)
        self.assertEqual(router.estimate_total_tokens("test", [model()], model()), one)
        self.assertGreater(router.estimate_total_tokens("test", [model(), model()], model()), 2 * one + 180)


class TestProviders(unittest.IsolatedAsyncioTestCase):
    async def test_ollama_cache(self):
        provider = OllamaProvider(SimpleNamespace(ollama_base_url="http://localhost"))
        with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as get:
            for tags in ([], [{"name": "llama3.1:latest"}]):
                get.return_value = httpx.Response(200, json={"models": tags}, request=httpx.Request("GET", "http://localhost"))
                await provider._fetch_tags(force=True)
                self.assertEqual((await provider.is_model_available(model()))[0], bool(tags))
            self.assertEqual(get.await_count, 2)

    async def test_gemini_error(self):
        provider = GeminiProvider(SimpleNamespace(gemini_base_url="https://example.invalid",
                                                  gemini_api_key="fixture", request_timeout_seconds=1))
        with patch("httpx.AsyncClient.post", return_value=httpx.Response(400, text="sensitive")) as post:
            with self.assertRaises(ProviderError) as error:
                await provider.generate(model(), "hello", "")
            self.assertNotIn("sensitive", str(error.exception))
            self.assertNotIn("params", post.call_args.kwargs)
            self.assertEqual(post.call_args.kwargs["headers"]["x-goog-api-key"], "fixture")

    async def test_judge(self):
        provider = AsyncMock()
        provider.check_availability.return_value = True, None
        provider.generate.return_value = ProviderResponse(text='{"final_answer":"merged","rankings":["a","unknown"]}', raw={})
        judge = JudgeService({"ollama": provider})
        workers = [WorkerResponse(model_id=k, label=k, provider="ollama", status="ok", text=k) for k in "ab"]
        await judge.evaluate("test", Mode.LOCAL, workers[:1])
        provider.check_availability.assert_not_awaited()
        workers.append(WorkerResponse(model_id="failed", label="bad", provider="ollama", status="error", error="sensitive"))
        result = await judge.evaluate("test", Mode.LOCAL, workers, model())
        self.assertEqual(result.rankings, ["a"])
        self.assertNotIn("sensitive", provider.generate.call_args.kwargs["prompt"])
