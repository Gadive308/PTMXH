from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .chatbot.cypher import NodeRecord, EdgeRecord
from .chatbot.contracts import (
    EvidenceItem,
    EvidenceReference,
    EvidenceIssue,
    EdgeEvidence,
)


class HealthResponse(BaseModel):
    status: Literal["ready", "degraded"]
    neo4j: bool
    ollama_model_available: bool
    model: str
    display_model: str | None = None
    model_size_verified: bool = False
    api_version: str
    provider: str = "ollama"
    model_available: bool = False
    enforce_parameter_limit: bool | None = None
    max_model_parameters: int | None = None
    parameter_count: int | None = None
    parameter_count_verified: bool = False
    parameter_policy_passed: bool = False
    academic_compliant: bool | None = None
    configured_context_length: int | None = None
    advertised_context: int | None = None
    verified_endpoint_context: int | None = None
    effective_context_length: int | None = None
    capabilities_verified: bool = False
    failure_reason: str | None = None


class ResetResponse(BaseModel):
    status: Literal["success"]
    session_id: str


class EntitySearchResponse(BaseModel):
    query: str
    total: int
    limit: int
    has_more: bool
    items: list[NodeRecord]


class ExplorerRelationship(BaseModel):
    id: str
    source: str
    target: str
    type: str


class NeighborsResponse(BaseModel):
    schema_version: int
    center_id: str
    nodes: list[NodeRecord]
    relationships: list[ExplorerRelationship]
    relationship_type: str | None
    limit: int
    has_more: bool


class GraphEvidenceResponse(BaseModel):
    schema_version: int
    relationship: EdgeRecord
    evidence_state: str
    selected_evidence: list[EvidenceItem]
    references: list[EvidenceReference]
    evidence_issues: list[EvidenceIssue]
    edge_evidence: list[EdgeEvidence]
    limitations: list[str]
    evaluated_at: str
    temporal_scope: str
    limit: int


# Network Analytics models.
# Preserve additional fields from Phase 6.

class AnalyticsModel(BaseModel):
    model_config = ConfigDict(extra="allow")


class NodeMetric(AnalyticsModel):
    id: str
    name: str
    type: str
    pagerank: float
    rank: int
    community: int
    degree: int
    core_number: int
    local_core_number: int


class NodeAnalyticsResponse(AnalyticsModel):
    snapshot: str
    nodes: list[NodeMetric]


class DegreeEntry(AnalyticsModel):
    id: str
    name: str
    degree: int


class PageRankEntry(AnalyticsModel):
    id: str
    name: str
    pagerank: float
    neighbors: int


class CommunityMetric(AnalyticsModel):
    community: int
    size: int
    internal_edges: int
    max_local_core: int
    core_nodes: list[str]
    central_nodes: list[str]


class RandomReference(AnalyticsModel):
    seed: int
    successful_swaps: int
    changed_edges: int
    clustering: float
    average_path_length: float


class SmallWorldMetric(AnalyticsModel):
    method: str
    scope: str
    reference_samples: int
    swap_attempts_per_sample: int
    observed_clustering: float
    observed_average_path_length: float
    random_mean_clustering: float
    random_mean_path_length: float
    gamma: float | None
    lambda_: float | None = Field(alias="lambda")
    sigma: float | None
    reference_results: list[RandomReference]
    status: str


class StructuralMetrics(AnalyticsModel):
    networkx_version: str
    seed: int
    removed_self_loops: int
    nodes: int
    edges: int
    isolates: int
    components: int
    largest_component_size: int
    largest_component_coverage: float
    reachable_pairs: int
    reachable_pair_fraction: float
    average_shortest_path_reachable_pairs: float
    average_shortest_path_lcc: float
    diameter_lcc: int
    average_clustering: float
    transitivity: float
    modularity: float
    max_core: int
    max_core_nodes: list[str]
    communities: list[CommunityMetric]
    small_world: SmallWorldMetric


class ShortestPath(AnalyticsModel):
    names: list[str]
    hops: int


class AnalyticsResponse(AnalyticsModel):
    generated_at: str
    snapshot: str
    source: str
    projection: dict[str, str | bool]
    nodes: int
    edges: int
    simple_directed_edges: int
    undirected_adjacencies: int
    components: int
    component_sizes: list[int]
    communities: int
    community_sizes: list[int]
    top_degree_neo4j: list[DegreeEntry]
    top_pagerank: list[PageRankEntry]
    example_path: list[str]
    neo4j_shortest_path: ShortestPath
    structural_metrics: StructuralMetrics
    top_pagerank_person: list[NodeMetric]
    top_pagerank_organization: list[NodeMetric]