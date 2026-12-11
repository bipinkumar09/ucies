"""Pydantic schemas for UCIES REST API requests and responses."""

from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field

# =============================================================================
# Enums (mirroring models.py for OpenAPI documentation)
# =============================================================================


class MemoryClassStr(StrEnum):
    MEM_W = "MEM-W"
    MEM_E = "MEM-E"
    MEM_K = "MEM-K"
    MEM_M = "MEM-M"
    MEM_D = "MEM-D"
    MEM_P = "MEM-P"
    MEM_U = "MEM-U"


class EpistemicStatusStr(StrEnum):
    OBSERVED = "OBSERVED"
    INFERRED = "INFERRED"
    DERIVED = "DERIVED"
    SIMULATED = "SIMULATED"
    REPORTED = "REPORTED"
    HYPOTHESIZED = "HYPOTHESIZED"
    SPECULATED = "SPECULATED"
    ASSUMED = "ASSUMED"
    DECLARED = "DECLARED"
    NORMATIVE = "NORMATIVE"
    LEGAL_FICTION = "LEGAL_FICTION"
    CONVENTIONAL = "CONVENTIONAL"
    REDACTED = "REDACTED"
    UNKNOWN = "UNKNOWN"


class KnowledgeStateStr(StrEnum):
    CANDIDATE = "CANDIDATE"
    VETTED = "VETTED"
    CORROBORATED = "CORROBORATED"
    CONTRADICTED = "CONTRADICTED"
    SUPERSEDED = "SUPERSEDED"
    ARCHIVED = "ARCHIVED"
    DEPRECATED = "DEPRECATED"
    REJECTED = "REJECTED"


# =============================================================================
# Base response models
# =============================================================================


class SuccessResponse(BaseModel):
    """Base success response."""

    success: bool = True
    message: str | None = None


class ErrorResponse(BaseModel):
    """Error response."""

    success: bool = False
    error: str
    detail: str | None = None
    audit_id: str | None = None


class PaginatedResponse(BaseModel):
    """Paginated response wrapper."""

    items: list[Any]
    total: int
    page: int
    page_size: int
    has_next: bool
    has_prev: bool


# =============================================================================
# Evidence (MEM-E) schemas
# =============================================================================


class EvidenceRecordRequest(BaseModel):
    """Request to append evidence record."""

    id: str = Field(..., description="Unique evidence ID (e.g., EV-<UUID>)")
    source: str = Field(..., description="Source of the evidence")
    acquisition_method: str = Field(..., description="How the evidence was acquired")
    epistemic_status: EpistemicStatusStr = Field(..., description="Epistemic status")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score [0,1]")
    supersession_links: list[str] = Field(
        default_factory=list, description="Superseded evidence IDs"
    )


class EvidenceRecordResponse(BaseModel):
    """Evidence record response."""

    id: str
    source: str
    acquisition_method: str
    timestamp: datetime
    epistemic_status: str
    confidence: float
    supersession_links: list[str]
    integrity_hash: str


class EvidenceAppendResponse(SuccessResponse):
    """Response for evidence append."""

    audit_id: str
    record: EvidenceRecordResponse


class EvidenceGetResponse(SuccessResponse):
    """Response for evidence get."""

    record: EvidenceRecordResponse


class EvidenceListResponse(SuccessResponse, PaginatedResponse):
    """Response for evidence list."""

    items: list[EvidenceRecordResponse]


# =============================================================================
# Working Memory (MEM-W) schemas
# =============================================================================


class WorkingPutRequest(BaseModel):
    """Request to put working memory item."""

    session_id: str = Field(..., description="Session identifier")
    key: str = Field(..., description="Key within session")
    data: dict[str, Any] = Field(..., description="Data to store")
    ttl_seconds: int | None = Field(None, ge=1, le=86400, description="TTL in seconds (max 24h)")
    domain: str | None = Field(None, description="Domain for LAW-010")
    scope: str | None = Field(None, description="Scope for LAW-010")


class WorkingGetResponse(SuccessResponse):
    """Response for working memory get."""

    session_id: str
    key: str
    data: dict[str, Any]
    created_at: datetime
    expires_at: datetime | None = None
    audit_id: str


class WorkingDeleteResponse(SuccessResponse):
    """Response for working memory delete."""

    session_id: str
    key: str
    deleted: bool
    audit_id: str


class WorkingSessionResponse(SuccessResponse):
    """Response for session operations."""

    session_id: str
    items: dict[str, dict[str, Any]]
    created_at: datetime
    expires_at: datetime | None = None


# =============================================================================
# Episodic Memory (MEM-P) schemas
# =============================================================================


class EpisodicAppendRequest(BaseModel):
    """Request to append episodic record."""

    id: str = Field(..., description="Unique episode ID")
    session_id: str = Field(..., description="Session identifier")
    event_type: str = Field(..., description="Type of event")
    payload: dict[str, Any] = Field(..., description="Event payload")
    timestamp: datetime | None = Field(None, description="Event timestamp (defaults to now)")
    tags: list[str] = Field(default_factory=list, description="Tags")
    domain: str | None = Field(None, description="Domain for LAW-010")
    scope: str | None = Field(None, description="Scope for LAW-010")


class EpisodicRecordResponse(BaseModel):
    """Episodic record response."""

    id: str
    session_id: str
    event_type: str
    payload: dict[str, Any]
    timestamp: datetime
    tags: list[str]
    domain: str | None = None
    scope: str | None = None
    created_at: datetime


class EpisodicAppendResponse(SuccessResponse):
    """Response for episodic append."""

    audit_id: str
    record: EpisodicRecordResponse


class EpisodicQueryRequest(BaseModel):
    """Request to query episodic memory."""

    session_id: str | None = None
    event_type: str | None = None
    start_time: datetime | None = None
    end_time: datetime | None = None
    tags: list[str] | None = None
    limit: int = Field(default=100, ge=1, le=1000)
    offset: int = Field(default=0, ge=0)


class EpisodicQueryResponse(SuccessResponse, PaginatedResponse):
    """Response for episodic query."""

    items: list[EpisodicRecordResponse]


# =============================================================================
# Knowledge Memory (MEM-K) schemas
# =============================================================================


class KnowledgeProposeRequest(BaseModel):
    """Request to propose knowledge item."""

    id: str = Field(..., description="Unique knowledge ID")
    content: dict[str, Any] = Field(..., description="Knowledge content")
    domain: str = Field(..., description="Knowledge domain")
    scope: str = Field(..., description="Knowledge scope")
    evidence_ids: list[str] = Field(default_factory=list, description="Supporting evidence IDs")
    confidence: float = Field(default=0.5, ge=0.0, le=1.0, description="Initial confidence")
    tags: list[str] = Field(default_factory=list, description="Tags")
    proposed_by: str = Field(..., description="Proposer identity")


class KnowledgeRecordResponse(BaseModel):
    """Knowledge record response."""

    id: str
    content: dict[str, Any]
    domain: str
    scope: str
    state: str
    evidence_ids: list[str]
    confidence: float
    tags: list[str]
    proposed_by: str
    vetted_by: str | None = None
    vetoed_by: str | None = None
    veto_reason: str | None = None
    created_at: datetime
    updated_at: datetime


class KnowledgeProposeResponse(SuccessResponse):
    """Response for knowledge propose."""

    audit_id: str
    record: KnowledgeRecordResponse


class KnowledgeTransitionRequest(BaseModel):
    """Request to transition knowledge state."""

    target_state: KnowledgeStateStr = Field(..., description="Target knowledge state")
    actor_identity: str = Field(..., description="Actor performing transition")
    reason: str | None = Field(None, description="Reason for transition")


class KnowledgeTransitionResponse(SuccessResponse):
    """Response for knowledge transition."""

    audit_id: str
    record: KnowledgeRecordResponse


class KnowledgeQueryRequest(BaseModel):
    """Request to query knowledge memory."""

    domain: str | None = None
    scope: str | None = None
    state: KnowledgeStateStr | None = None
    tags: list[str] | None = None
    limit: int = Field(default=100, ge=1, le=1000)
    offset: int = Field(default=0, ge=0)


class KnowledgeQueryResponse(SuccessResponse, PaginatedResponse):
    """Response for knowledge query."""

    items: list[KnowledgeRecordResponse]


# =============================================================================
# Semantic Memory (MEM-D) schemas
# =============================================================================


class SemanticUpsertRequest(BaseModel):
    """Request to upsert semantic concept."""

    concept_id: str = Field(..., description="Unique concept ID")
    label: str = Field(..., description="Human-readable label")
    definition: str = Field(..., description="Formal definition")
    domain: str = Field(..., description="Domain")
    scope: str = Field(..., description="Scope")
    properties: dict[str, Any] = Field(default_factory=dict, description="Properties")
    relationships: dict[str, list[str]] = Field(
        default_factory=dict, description="Relationships to other concepts"
    )
    embeddings: list[float] | None = Field(None, description="Vector embeddings")
    tags: list[str] = Field(default_factory=list, description="Tags")


class SemanticRecordResponse(BaseModel):
    """Semantic concept response."""

    concept_id: str
    label: str
    definition: str
    domain: str
    scope: str
    properties: dict[str, Any]
    relationships: dict[str, list[str]]
    embeddings: list[float] | None = None
    tags: list[str]
    version: int
    created_at: datetime
    updated_at: datetime


class SemanticUpsertResponse(SuccessResponse):
    """Response for semantic upsert."""

    audit_id: str
    record: SemanticRecordResponse


class SemanticGetResponse(SuccessResponse):
    """Response for semantic get."""

    record: SemanticRecordResponse


class SemanticQueryRequest(BaseModel):
    """Request to query semantic memory."""

    domain: str | None = None
    scope: str | None = None
    label_contains: str | None = None
    tags: list[str] | None = None
    limit: int = Field(default=100, ge=1, le=1000)
    offset: int = Field(default=0, ge=0)


class SemanticQueryResponse(SuccessResponse, PaginatedResponse):
    """Response for semantic query."""

    items: list[SemanticRecordResponse]


# =============================================================================
# Procedural Memory (MEM-M) schemas
# =============================================================================


class ProceduralStoreRequest(BaseModel):
    """Request to store procedure."""

    procedure_id: str = Field(..., description="Unique procedure ID")
    name: str = Field(..., description="Procedure name")
    description: str = Field(..., description="Description")
    steps: list[dict[str, Any]] = Field(..., description="Procedure steps")
    domain: str = Field(..., description="Domain")
    scope: str = Field(..., description="Scope")
    preconditions: list[str] = Field(default_factory=list, description="Precondition IDs")
    postconditions: list[str] = Field(default_factory=list, description="Postcondition IDs")
    version: int = Field(default=1, ge=1, description="Version")
    tags: list[str] = Field(default_factory=list, description="Tags")


class ProceduralRecordResponse(BaseModel):
    """Procedure record response."""

    procedure_id: str
    name: str
    description: str
    steps: list[dict[str, Any]]
    domain: str
    scope: str
    preconditions: list[str]
    postconditions: list[str]
    version: int
    tags: list[str]
    created_at: datetime
    updated_at: datetime


class ProceduralStoreResponse(SuccessResponse):
    """Response for procedural store."""

    audit_id: str
    record: ProceduralRecordResponse


class ProceduralGetResponse(SuccessResponse):
    """Response for procedural get."""

    record: ProceduralRecordResponse


class ProceduralQueryRequest(BaseModel):
    """Request to query procedural memory."""

    domain: str | None = None
    scope: str | None = None
    tags: list[str] | None = None
    limit: int = Field(default=100, ge=1, le=1000)
    offset: int = Field(default=0, ge=0)


class ProceduralQueryResponse(SuccessResponse, PaginatedResponse):
    """Response for procedural query."""

    items: list[ProceduralRecordResponse]


# =============================================================================
# Utility Memory (MEM-U) schemas
# =============================================================================


class UtilityStoreRequest(BaseModel):
    """Request to store utility value."""

    key: str = Field(..., description="Unique key")
    value: Any = Field(..., description="Value to store (JSON-serializable)")
    domain: str = Field(..., description="Domain")
    scope: str = Field(..., description="Scope")
    metadata: dict[str, Any] = Field(default_factory=dict, description="Metadata")
    ttl_seconds: int | None = Field(None, ge=1, description="TTL in seconds")
    tags: list[str] = Field(default_factory=list, description="Tags")


class UtilityRecordResponse(BaseModel):
    """Utility record response."""

    key: str
    value: Any
    domain: str
    scope: str
    metadata: dict[str, Any]
    tags: list[str]
    created_at: datetime
    updated_at: datetime
    expires_at: datetime | None = None


class UtilityStoreResponse(SuccessResponse):
    """Response for utility store."""

    audit_id: str
    record: UtilityRecordResponse


class UtilityGetResponse(SuccessResponse):
    """Response for utility get."""

    record: UtilityRecordResponse


class UtilityQueryRequest(BaseModel):
    """Request to query utility memory."""

    domain: str | None = None
    scope: str | None = None
    tags: list[str] | None = None
    limit: int = Field(default=100, ge=1, le=1000)
    offset: int = Field(default=0, ge=0)


class UtilityQueryResponse(SuccessResponse, PaginatedResponse):
    """Response for utility query."""

    items: list[UtilityRecordResponse]


# =============================================================================
# CACA Gates schemas
# =============================================================================


class GateEvaluationRequest(BaseModel):
    """Request to evaluate CACA gates."""

    item_id: str = Field(..., description="Item ID to evaluate")
    item_type: str = Field(..., description="Type of item (evidence, knowledge, etc.)")
    gates: list[int] | None = Field(
        None, description="Specific gates to evaluate (1-16), default all"
    )
    context: dict[str, Any] = Field(default_factory=dict, description="Evaluation context")


class GateResultResponse(BaseModel):
    """Gate evaluation result."""

    gate: str
    law: str
    passed: bool
    score: float | None = None
    details: dict[str, Any]
    timestamp: datetime


class GateEvaluationResponse(SuccessResponse):
    """Response for gate evaluation."""

    item_id: str
    item_type: str
    results: list[GateResultResponse]
    overall_passed: bool
    evaluated_at: datetime


class AllGatesEvaluationResponse(SuccessResponse):
    """Response for all gates evaluation."""

    item_id: str
    item_type: str
    results: list[GateResultResponse]
    overall_passed: bool
    evaluated_at: datetime


# =============================================================================
# Constitutional Halt schemas
# =============================================================================


class HaltStatusResponse(SuccessResponse):
    """Response for halt status."""

    halted: bool
    gate: str | None = None
    reason: str | None = None
    timestamp: datetime | None = None
    review_deadline: datetime | None = None


class HaltReviewRequest(BaseModel):
    """Request to review constitutional halt."""

    reviewer_identity: str = Field(..., description="Reviewer identity (A5+ authority)")
    decision: str = Field(..., description="GRANT or DENY")
    reason: str = Field(..., description="Reason for decision")


class HaltReviewResponse(SuccessResponse):
    """Response for halt review."""

    review_id: str
    decision: str
    halted: bool
    reviewed_by: str
    reviewed_at: datetime


# =============================================================================
# Recommendations schemas
# =============================================================================


class RecommendationRequest(BaseModel):
    """Request to create recommendation."""

    type: str = Field(..., description="Recommendation type")
    payload: dict[str, Any] = Field(..., description="Recommendation payload")
    authority_level: int = Field(..., ge=0, le=4, description="Authority level (0-4, max A4)")
    actor_identity: str = Field(..., description="Actor identity")
    domain: str | None = Field(None, description="Domain")
    scope: str | None = Field(None, description="Scope")


class RecommendationResponse(BaseModel):
    """Recommendation response."""

    recommendation_id: str
    type: str
    payload: dict[str, Any]
    authority_level: int
    actor_identity: str
    status: str
    domain: str | None = None
    scope: str | None = None
    created_at: datetime
    expires_at: datetime | None = None
    audit_id: str


class RecommendationCreateResponse(SuccessResponse):
    """Response for recommendation create."""

    recommendation: RecommendationResponse


class RecommendationAcceptRequest(BaseModel):
    """Request to accept/reject recommendation."""

    recommendation_id: str = Field(..., description="Recommendation ID")
    actor_identity: str = Field(..., description="Actor identity")
    accept: bool = Field(..., description="Accept or reject")


class RecommendationAcceptResponse(SuccessResponse):
    """Response for recommendation accept."""

    recommendation_id: str
    accepted: bool
    actor_identity: str
    acted_at: datetime
    audit_id: str


class RecommendationQueryRequest(BaseModel):
    """Request to query recommendations."""

    type: str | None = None
    status: str | None = None
    actor_identity: str | None = None
    limit: int = Field(default=100, ge=1, le=1000)
    offset: int = Field(default=0, ge=0)


class RecommendationQueryResponse(SuccessResponse, PaginatedResponse):
    """Response for recommendation query."""

    items: list[RecommendationResponse]


# =============================================================================
# Health schemas
# =============================================================================


class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    version: str
    timestamp: datetime
    constitutional_halt: bool
    stores: dict[str, str]


# =============================================================================
# UJIS Integration schemas (ISS-021)
# =============================================================================


class UJISPublishRequest(BaseModel):
    """Request to publish to UJIS."""

    topic: str = Field(..., description="UJIS topic")
    payload: dict[str, Any] = Field(..., description="Message payload")
    priority: int = Field(default=0, ge=0, le=10, description="Priority 0-10")


class UJISPublishResponse(SuccessResponse):
    """Response for UJIS publish."""

    message_id: str
    topic: str
    published_at: datetime


class UJISSubscribeRequest(BaseModel):
    """Request to subscribe to UJIS."""

    topic: str = Field(..., description="UJIS topic")
    callback_url: str = Field(..., description="Webhook callback URL")


class UJISSubscribeResponse(SuccessResponse):
    """Response for UJIS subscribe."""

    subscription_id: str
    topic: str
    callback_url: str
    created_at: datetime
