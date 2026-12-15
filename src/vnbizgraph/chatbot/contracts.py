"""Typed handoffs for GraphRAG stages."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING, Literal, Protocol

from .cypher import EdgeRecord, NodeRecord, PathIds
if TYPE_CHECKING:
    from .orchestrator import GraphRAGResult
from .understanding import Interpretation, Temporal


@dataclass(frozen=True)
class Provenance:
    language: str | None = None
    page_id: int | None = None
    title: str | None = None
    url: str | None = None
    revision_id: int | None = None
    revision_url: str | None = None
    revision_timestamp: str | None = None
    retrieved_at: str | None = None
    locator: str | None = None
    method: str | None = None


@dataclass(frozen=True)
class EvidenceItem:
    evidence_id: str
    relationship_id: str
    source: str
    excerpt: str
    text: str = ""
    provenance: Provenance = field(default_factory=Provenance)
    attributes: dict = field(default_factory=dict)
    review_status: str | None = None


class EvidenceManager(Protocol):
    def select(self, result: GraphRAGResult, *, limit: int) -> tuple[EvidenceItem, ...]: ...
    def bundle(self, result: GraphRAGResult, *, limit: int) -> EvidenceBundle: ...


@dataclass(frozen=True)
class TemporalAssessment:
    evidence_id: str
    relationship_id: str
    verdict: Literal["supported", "excluded", "uncertain"]
    reason: str


class TemporalEvidenceEvaluator(Protocol):
    def evaluate(self, constraint: Temporal, evidence: EvidenceItem, edge: EdgeRecord) -> TemporalAssessment: ...


@dataclass(frozen=True)
class EvidenceIssue:
    relationship_id: str
    evidence_id: str | None
    kind: Literal["missing", "malformed", "inconsistent", "temporal_conflict", "incomplete_provenance",
                  "limit", "lookup_error"]
    detail: str


@dataclass(frozen=True)
class EvidenceReference:
    evidence_id: str
    relationship_id: str
    provenance: Provenance
    temporal: TemporalAssessment
    review_status: str | None
    # Higher values take precedence in the documented lexicographic ranking.
    score: tuple[int, ...]
    disposition: Literal["selected", "duplicate", "same_article", "selection_limit", "inconsistent_binding"]
    representative_id: str | None
    extra_id_occurrences: int
    extra_identical_records: int


@dataclass(frozen=True)
class PathEvidence:
    node_ids: tuple[str, ...]
    relationship_ids: tuple[str, ...]
    graph_uncertain: bool
    structurally_complete: bool
    temporal: Literal["supported", "excluded", "uncertain"]
    presentation_complete: bool


@dataclass(frozen=True)
class EdgeEvidence:
    relationship_id: str
    source_id: str
    target_id: str
    relationship_type: str
    review_status: str | None
    unresolved_ids: tuple[str, ...]
    unlisted_reference_count: int


@dataclass(frozen=True)
class EvidenceBundle:
    graph_status: str
    state: Literal["available", "partial", "unavailable", "empty", "not_applicable"]
    evaluated_at: datetime
    selected: tuple[EvidenceItem, ...]
    references: tuple[EvidenceReference, ...]
    edges: tuple[EdgeEvidence, ...]
    issues: tuple[EvidenceIssue, ...]
    paths: tuple[PathEvidence, ...]
    limitations: tuple[str, ...]
    elapsed_ms: float


@dataclass(frozen=True)
class ContextDiagnostics:
    outcome: Literal["packed", "partial", "insufficient_context_budget"]
    context_window: int
    configured_context_window: int
    counting_method: str
    before_input_estimate: int
    mandatory_input_estimate: int
    packed_input_estimate: int
    reserved_output_tokens: int
    safety_margin: int
    remaining_tokens: int
    original_evidence_count: int
    graph_evidence_reference_count: int
    selected_evidence_count: int
    packed_evidence_count: int
    retained_paths: tuple[int, ...]
    omitted_paths: dict[int, str]
    omitted_nodes: int
    reasons: tuple[str, ...]
    coverage: str
    elapsed_ms: float
    exact_input_tokens: int | None = None
    retrieved_paths: int = 0
    supported_paths: int = 0
    omitted_answer_entity_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class AnswerContext:
    """Budgeted prompt content with a whitelist of citable evidence."""
    text: str
    evidence_ids: tuple[str, ...]
    token_count: int
    truncated: bool
    system: str = ""
    diagnostics: ContextDiagnostics | None = None

    def messages(self) -> list[dict[str, str]]:
        """Exactly the two messages covered by the preparation budget."""
        if not self.text:
            raise ValueError("No sendable context")
        return [{"role": "system", "content": self.system}, {"role": "user", "content": self.text}]


class ContextBudgetManager(Protocol):
    def prepare(self, result: GraphRAGResult, evidence: tuple[EvidenceItem, ...] | None = None,
                assessments: tuple[TemporalAssessment, ...] | None = None, *, token_budget: int | None = None,
                memory: str = "", system_instructions: str = "",
                reserved_output_tokens: int | None = None) -> AnswerContext: ...


@dataclass(frozen=True)
class AnswerClaim:
    text: str
    provenance: Literal["graph", "evidence"]
    entity_ids: tuple[str, ...]
    relationship_id: str | None = None
    relationship_type: str | None = None
    evidence_id: str | None = None
    temporal: str | None = None
    event_year: str | None = None
    count: int | None = None
    count_unit: str | None = None
    recorded_time: tuple[str, ...] = ()
    attribution: Literal["graph", "source_record", "unresolved_subject"] = "graph"


@dataclass(frozen=True)
class AnswerCitation:
    marker: int
    reference: EvidenceReference


@dataclass(frozen=True)
class AnswerCoverage:
    retrieved_paths: int = 0
    supported_paths: int = 0
    packed_paths: tuple[int, ...] = ()
    answered_paths: tuple[int, ...] = ()
    uncertain_paths: tuple[int, ...] = ()
    row_limit: bool = False
    unresolved_subject_paths: tuple[int, ...] = ()


@dataclass(frozen=True)
class GroundedAnswer:
    text: str
    cited_evidence_ids: tuple[str, ...]
    status: str = "success"
    method: Literal["deterministic", "model", "hybrid", "fallback"] = "deterministic"
    claims: tuple[AnswerClaim, ...] = ()
    citations: tuple[AnswerCitation, ...] = ()
    entity_ids: tuple[str, ...] = ()
    relationship_ids: tuple[str, ...] = ()
    qualifications: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()
    coverage: AnswerCoverage = field(default_factory=AnswerCoverage)
    validation: str = "deterministic"
    answer_model_calls: int = 0
    input_tokens: int | None = None
    output_tokens: int | None = None
    latency_ms: float = 0


class AnswerGenerator(Protocol):
    def generate(self, result: GraphRAGResult) -> GroundedAnswer: ...


@dataclass(frozen=True)
class SessionEntity:
    id: str
    name: str
    labels: tuple[str, ...]


@dataclass(frozen=True)
class SessionTurn:
    question: str
    entity_ids: tuple[str, ...]
    relationship_ids: tuple[str, ...]
    temporal: Temporal | None
    intent: str | None = None
    entities: tuple[SessionEntity, ...] = ()
    anchor_mentions: tuple[str, ...] = ()
    incomplete: bool = False
    relationship_hints: tuple[str, ...] = ()
    hops: int | None = None
    aggregation: str = "none"


class SessionMemory(Protocol):
    def recent(self, session_id: str, *, limit: int) -> tuple[SessionTurn, ...]: ...
    def append(self, session_id: str, turn: SessionTurn) -> None: ...
    def reset(self, session_id: str) -> None: ...


@dataclass(frozen=True)
class ResolvedQuestion:
    text: str
    clarification: str | None = None
    bindings: tuple[SessionEntity, ...] = ()
    required_mention: str | None = None


class ConversationalContextResolver(Protocol):
    def resolve(self, question: str, history: tuple[SessionTurn, ...]) -> ResolvedQuestion: ...


@dataclass(frozen=True)
class GraphView:
    nodes: tuple[NodeRecord, ...]
    relationships: tuple[EdgeRecord, ...]
    paths: tuple[PathIds, ...]
    uncertain_paths: tuple[PathIds, ...]
    at_row_limit: bool
    graph_status: str
    evidence_state: str
    path_evidence: tuple[PathEvidence, ...]
    selected_evidence: tuple[EvidenceItem, ...]
    references: tuple[EvidenceReference, ...]
    citations: tuple[AnswerCitation, ...]
    coverage: AnswerCoverage
    context_truncated: bool
    evidence_limits: tuple[str, ...]
    evidence_issues: tuple[EvidenceIssue, ...]
    edge_evidence: tuple[EdgeEvidence, ...]
    context_outcome: str
    row_limit: int | None
    max_hops: int | None
    binding_ids: tuple[str, ...]
    count: int | None
    count_unit: str | None
    schema_version: int = 1


class GraphSerializer(Protocol):
    def project(self, result: GraphRAGResult) -> GraphView: ...
