from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class Mode(str, Enum):
    FAST = "fast"
    BALANCED = "balanced"
    DEEP = "deep"
    LOCAL = "local"


class ChatRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=12000)
    mode: Mode = Mode.BALANCED
    use_cache: bool = True
    include_raw_outputs: bool = True
    debug: bool = False


class ModelDescriptor(BaseModel):
    id: str
    label: str
    provider: str
    model: str
    roles: list[str] = Field(default_factory=lambda: ["worker"])
    enabled: bool = True
    is_local: bool = False
    free_tier_only: bool = True
    modes: list[Mode] = Field(default_factory=lambda: [Mode.BALANCED])
    priority: int = 100
    temperature: float = 0.3
    max_tokens: int = 900
    daily_limit: int | None = None
    system_prompt: str | None = None

    def supports_mode(self, mode: Mode) -> bool:
        return mode in self.modes

    def has_role(self, role: str) -> bool:
        return role in self.roles


class ModelRegistryPayload(BaseModel):
    models: list[ModelDescriptor]


class WorkerResponse(BaseModel):
    model_id: str
    label: str
    provider: str
    status: str
    text: str = ""
    latency_ms: int | None = None
    error: str | None = None
    prompt_tokens: int | None = None
    completion_tokens: int | None = None


class Citation(BaseModel):
    model_id: str
    label: str
    reason: str
    excerpt: str


class JudgeDecision(BaseModel):
    strategy: str
    summary: str
    confidence: float = Field(ge=0.0, le=1.0)
    final_answer: str
    contradictions: list[str] = Field(default_factory=list)
    rankings: list[str] = Field(default_factory=list)
    citations: list[Citation] = Field(default_factory=list)
    judge_model: str | None = None


class ChatResponse(BaseModel):
    mode: Mode
    cached: bool
    confidence: float
    judge_summary: str
    final_answer: str
    contradictions: list[str] = Field(default_factory=list)
    rankings: list[str] = Field(default_factory=list)
    citations: list[Citation] = Field(default_factory=list)
    worker_results: list[WorkerResponse] = Field(default_factory=list)
    judge_model: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class StreamEvent(BaseModel):
    event: str
    data: dict[str, Any]


class RecentRequestLog(BaseModel):
    id: int
    prompt: str
    mode: str
    cached: bool
    status: str
    confidence: float | None = None
    judge_strategy: str | None = None
    judge_model: str | None = None
    debug_enabled: bool = False
    duration_ms: int | None = None
    worker_count: int = 0
    successful_workers: int = 0
    created_at: str
