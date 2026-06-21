import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.schemas import ChatResponse, WorkerResponse


class SQLiteStore:
    def __init__(self, path: Path):
        self.path = path

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        return connection

    async def initialize(self) -> None:
        def _init() -> None:
            with self._connect() as conn:
                conn.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS cache_entries (
                        cache_key TEXT PRIMARY KEY,
                        response_json TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        expires_at TEXT NOT NULL
                    );

                    CREATE TABLE IF NOT EXISTS request_logs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        prompt TEXT NOT NULL,
                        mode TEXT NOT NULL,
                        cached INTEGER NOT NULL DEFAULT 0,
                        final_answer TEXT,
                        confidence REAL,
                        judge_strategy TEXT,
                        judge_model TEXT,
                        created_at TEXT NOT NULL
                    );

                    CREATE TABLE IF NOT EXISTS model_logs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        request_id INTEGER NOT NULL,
                        model_id TEXT NOT NULL,
                        label TEXT NOT NULL,
                        provider TEXT NOT NULL,
                        status TEXT NOT NULL,
                        latency_ms INTEGER,
                        error_message TEXT,
                        response_preview TEXT,
                        prompt_tokens INTEGER,
                        completion_tokens INTEGER,
                        created_at TEXT NOT NULL,
                        FOREIGN KEY(request_id) REFERENCES request_logs(id)
                    );

                    CREATE TABLE IF NOT EXISTS usage_counters (
                        counter_date TEXT NOT NULL,
                        model_id TEXT NOT NULL,
                        request_count INTEGER NOT NULL DEFAULT 0,
                        PRIMARY KEY(counter_date, model_id)
                    );
                    """
                )
                conn.commit()

        await _run_blocking(_init)

    async def get_cache(self, cache_key: str) -> ChatResponse | None:
        def _get() -> ChatResponse | None:
            now = _utc_now()
            with self._connect() as conn:
                row = conn.execute(
                    """
                    SELECT response_json, expires_at
                    FROM cache_entries
                    WHERE cache_key = ?
                    """,
                    (cache_key,),
                ).fetchone()
                if row is None or row["expires_at"] <= now:
                    return None
                payload = json.loads(row["response_json"])
                return ChatResponse.model_validate(payload)

        return await _run_blocking(_get)

    async def set_cache(self, cache_key: str, response: ChatResponse, ttl_seconds: int) -> None:
        def _set() -> None:
            created = _utc_now()
            expires = _utc_now(seconds=ttl_seconds)
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO cache_entries (cache_key, response_json, created_at, expires_at)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(cache_key) DO UPDATE SET
                        response_json = excluded.response_json,
                        created_at = excluded.created_at,
                        expires_at = excluded.expires_at
                    """,
                    (cache_key, response.model_dump_json(), created, expires),
                )
                conn.commit()

        await _run_blocking(_set)

    async def create_request_log(self, prompt: str, mode: str, cached: bool) -> int:
        def _create() -> int:
            with self._connect() as conn:
                cursor = conn.execute(
                    """
                    INSERT INTO request_logs (prompt, mode, cached, created_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (prompt, mode, int(cached), _utc_now()),
                )
                conn.commit()
                return int(cursor.lastrowid)

        return await _run_blocking(_create)

    async def finalize_request_log(
        self,
        request_id: int,
        final_answer: str,
        confidence: float,
        judge_strategy: str,
        judge_model: str | None,
    ) -> None:
        def _finalize() -> None:
            with self._connect() as conn:
                conn.execute(
                    """
                    UPDATE request_logs
                    SET final_answer = ?, confidence = ?, judge_strategy = ?, judge_model = ?
                    WHERE id = ?
                    """,
                    (final_answer, confidence, judge_strategy, judge_model, request_id),
                )
                conn.commit()

        await _run_blocking(_finalize)

    async def log_model_result(self, request_id: int, result: WorkerResponse) -> None:
        def _log() -> None:
            preview = (result.text or "")[:500]
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO model_logs (
                        request_id, model_id, label, provider, status, latency_ms,
                        error_message, response_preview, prompt_tokens, completion_tokens, created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        request_id,
                        result.model_id,
                        result.label,
                        result.provider,
                        result.status,
                        result.latency_ms,
                        result.error,
                        preview,
                        result.prompt_tokens,
                        result.completion_tokens,
                        _utc_now(),
                    ),
                )
                conn.commit()

        await _run_blocking(_log)

    async def can_use_model(self, model_id: str, limit: int) -> bool:
        def _check() -> bool:
            counter_date = _date_key()
            with self._connect() as conn:
                row = conn.execute(
                    """
                    SELECT request_count
                    FROM usage_counters
                    WHERE counter_date = ? AND model_id = ?
                    """,
                    (counter_date, model_id),
                ).fetchone()
                count = int(row["request_count"]) if row else 0
                return count < limit

        return await _run_blocking(_check)

    async def increment_model_usage(self, model_id: str) -> None:
        def _increment() -> None:
            counter_date = _date_key()
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO usage_counters (counter_date, model_id, request_count)
                    VALUES (?, ?, 1)
                    ON CONFLICT(counter_date, model_id) DO UPDATE SET
                        request_count = request_count + 1
                    """,
                    (counter_date, model_id),
                )
                conn.commit()

        await _run_blocking(_increment)


async def _run_blocking(fn):
    import asyncio

    return await asyncio.to_thread(fn)


def _utc_now(seconds: int = 0) -> str:
    now = datetime.now(timezone.utc)
    if seconds:
        from datetime import timedelta

        now = now + timedelta(seconds=seconds)
    return now.isoformat()


def _date_key() -> str:
    return datetime.now(timezone.utc).date().isoformat()
