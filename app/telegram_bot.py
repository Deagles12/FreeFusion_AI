import asyncio
import html

import httpx

from app.config import get_settings
from app.schemas import ChatRequest, Mode
from app.services.bootstrap import build_services


class TelegramBotRunner:
    def __init__(self):
        self.settings = get_settings()
        if not self.settings.telegram_bot_token:
            raise RuntimeError("TELEGRAM_BOT_TOKEN is not configured.")
        self.base_url = f"https://api.telegram.org/bot{self.settings.telegram_bot_token}"
        self.offset = 0
        self.default_mode = Mode(self.settings.telegram_default_mode)

    async def run(self) -> None:
        services = await build_services(self.settings)
        async with httpx.AsyncClient(timeout=60.0) as client:
            while True:
                updates = await self._get_updates(client)
                for update in updates:
                    self.offset = max(self.offset, update["update_id"] + 1)
                    await self._handle_update(client, services, update)
                await asyncio.sleep(self.settings.telegram_poll_interval_seconds)

    async def _get_updates(self, client: httpx.AsyncClient) -> list[dict]:
        response = await client.get(
            f"{self.base_url}/getUpdates",
            params={"timeout": 25, "offset": self.offset},
        )
        response.raise_for_status()
        payload = response.json()
        return payload.get("result", [])

    async def _handle_update(self, client: httpx.AsyncClient, services, update: dict) -> None:
        message = update.get("message") or {}
        text = (message.get("text") or "").strip()
        chat = message.get("chat") or {}
        chat_id = chat.get("id")
        if not chat_id or not text:
            return

        if text.startswith("/start"):
            await self._send_message(
                client,
                chat_id,
                "Deagles AI ready.\nUse /ask your question\nUse /mode fast|balanced|deep|local",
            )
            return

        if text.startswith("/mode"):
            parts = text.split(maxsplit=1)
            if len(parts) == 2:
                try:
                    self.default_mode = Mode(parts[1].strip().lower())
                    await self._send_message(client, chat_id, f"Default mode set to {self.default_mode.value}.")
                except ValueError:
                    await self._send_message(client, chat_id, "Mode must be one of: fast, balanced, deep, local.")
            return

        if text.startswith("/models"):
            models = services.registry.list_workers(self.default_mode)
            lines = [f"{item.id} [{item.provider}]" for item in models]
            await self._send_message(client, chat_id, "\n".join(lines) or "No models available for this mode.")
            return

        prompt = text.removeprefix("/ask").strip() if text.startswith("/ask") else text
        await self._send_message(client, chat_id, "Running model council...")
        response = await services.orchestrator.chat(
            ChatRequest(
                prompt=prompt,
                mode=self.default_mode,
                use_cache=True,
                include_raw_outputs=False,
            )
        )

        body = [
            f"<b>Mode:</b> {response.mode.value}",
            f"<b>Confidence:</b> {round(response.confidence * 100)}%",
            f"<b>Judge:</b> {html.escape(response.judge_summary)}",
            "",
            html.escape(response.final_answer[:3500]),
        ]
        await self._send_message(client, chat_id, "\n".join(body), parse_mode="HTML")

    async def _send_message(
        self,
        client: httpx.AsyncClient,
        chat_id: int,
        text: str,
        parse_mode: str | None = None,
    ) -> None:
        payload = {"chat_id": chat_id, "text": text}
        if parse_mode:
            payload["parse_mode"] = parse_mode
        response = await client.post(f"{self.base_url}/sendMessage", json=payload)
        response.raise_for_status()


async def _main() -> None:
    runner = TelegramBotRunner()
    await runner.run()


if __name__ == "__main__":
    asyncio.run(_main())
