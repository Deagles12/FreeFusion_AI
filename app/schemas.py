from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, field_validator


class Mode(str, Enum):
    FAST = "fast"
    BALANCED = "balanced"
    DEEP = "deep"
    LOCAL = "local"


class QueryType(str, Enum):
    REASONING = "reasoning"
    CODING = "coding"
    FACTUAL = "factual"
    CREATIVE = "creative"


class Complexity(str, Enum):
    SIMPLE = "simple"
    NORMAL = "normal"
    HARD = "hard"


class ChatRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=12000)
    @field_validator("prompt")
    @classmethod
    def require_content(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Prompt cannot be blank")
        return value

    mode: Mode = Mode.BALANCED
    use_cache: bool = True
    include_raw_outputs: bool = True
    debug: bool = False
    token_budget: int | None = Field(default=None, ge=256, le=50000)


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
    quality_score: float = Field(default=0.7, ge=0.0, le=1.0)
    speed_score: float = Field(default=0.7, ge=0.0, le=1.0)
    cost_score: float = Field(default=0.9, ge=0.0, le=1.0)
    reliability_score: float = Field(default=0.7, ge=0.0, le=1.0)
    specialties: list[QueryType] = Field(default_factory=list)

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
    attempts: int = 1
    routed_score: float | None = None
    skipped_reason: str | None = None


class Citation(BaseModel):
    model_id: str
    label: str
    reason: str
    excerpt: str


class UsedFact(BaseModel):
    text: str
    source_model_id: str
    source_label: str
    support_count: int = 1


class RoutingDecision(BaseModel):
    requested_mode: Mode
    selected_mode: Mode
    query_type: QueryType
    complexity: Complexity
    selected_model_ids: list[str] = Field(default_factory=list)
    selected_model_labels: list[str] = Field(default_factory=list)
    target_worker_count: int = 0
    estimated_total_tokens: int = 0
    token_budget: int = 0
    downgraded_from: list[Mode] = Field(default_factory=list)
    rationale: list[str] = Field(default_factory=list)
    model_scores: dict[str, float] = Field(default_factory=dict)


class JudgeDecision(BaseModel):
    strategy: str
    summary: str
    confidence: float = Field(ge=0.0, le=1.0)
    final_answer: str
    used_facts: list[UsedFact] = Field(default_factory=list)
    conflicts: list[str] = Field(default_factory=list)
    rejected_parts: list[str] = Field(default_factory=list)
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
    used_facts: list[UsedFact] = Field(default_factory=list)
    conflicts: list[str] = Field(default_factory=list)
    rejected_parts: list[str] = Field(default_factory=list)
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
