import shutil

import httpx

from app.config import Settings


class RuntimeDiagnostics:
    def __init__(self, settings: Settings):
        self._settings = settings

    async def collect(self) -> dict:
        ollama_reachable = False
        try:
            async with httpx.AsyncClient(timeout=2.5) as client:
                response = await client.get(f"{self._settings.ollama_base_url.rstrip('/')}/api/tags")
                ollama_reachable = response.status_code == 200
        except httpx.HTTPError:
            ollama_reachable = False

        return {
            "executables": {
                "ollama": shutil.which("ollama") is not None,
                "docker": shutil.which("docker") is not None,
            },
            "services": {
                "ollama_api_reachable": ollama_reachable,
            },
            "api_keys": {
                "openrouter_configured": bool(self._settings.openrouter_api_key),
                "gemini_configured": bool(self._settings.gemini_api_key),
                "telegram_configured": bool(self._settings.telegram_bot_token),
            },
        }
