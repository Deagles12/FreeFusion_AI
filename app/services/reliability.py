import asyncio
import time
from dataclasses import dataclass

from app.config import Settings
from app.schemas import Mode


@dataclass
class CircuitState:
    failures: int = 0
    open_until: float = 0.0


class ReliabilityService:
    DOWNGRADE_ORDER = [Mode.DEEP, Mode.BALANCED, Mode.FAST, Mode.LOCAL]

    def __init__(self, settings: Settings):
        self._settings = settings
        self._circuits: dict[str, CircuitState] = {}

    def can_attempt(self, model_id: str) -> tuple[bool, str | None]:
        state = self._circuits.get(model_id)
        now = time.time()
        if state and state.open_until > now:
            remaining = int(state.open_until - now)
            return False, f"circuit_open:{remaining}s"
        return True, None

    def record_success(self, model_id: str) -> None:
        self._circuits[model_id] = CircuitState()

    def record_failure(self, model_id: str) -> None:
        state = self._circuits.setdefault(model_id, CircuitState())
        state.failures += 1
        if state.failures >= self._settings.circuit_breaker_threshold:
            state.open_until = time.time() + self._settings.circuit_breaker_cooldown_seconds
            state.failures = 0

    async def call_with_retry(self, model_id: str, call):
        attempts = max(1, self._settings.retry_max_attempts)
        last_error: Exception | None = None
        for attempt in range(1, attempts + 1):
            try:
                result = await call()
                self.record_success(model_id)
                return result, attempt, None
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                self.record_failure(model_id)
                if attempt < attempts:
                    await asyncio.sleep(self._settings.retry_backoff_ms / 1000)
        return None, attempts, last_error

    def next_mode(self, mode: Mode) -> Mode | None:
        try:
            index = self.DOWNGRADE_ORDER.index(mode)
        except ValueError:
            return None
        return self.DOWNGRADE_ORDER[index + 1] if index + 1 < len(self.DOWNGRADE_ORDER) else None

    def should_downgrade(self, mode: Mode, successful_workers: int) -> bool:
        minimum = 2 if mode == Mode.DEEP else 1
        return successful_workers < minimum and self.next_mode(mode) is not None
