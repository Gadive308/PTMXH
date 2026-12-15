import type {
  AnalyticsResponse,
  AnswerCitation,
  ChatResponse,
  EntitySearchResponse,
  GraphEvidenceResponse,
  HealthResponse,
  NeighborsResponse,
  NodeAnalyticsResponse,
} from '@/api/types'

import analyticsJson from './fixtures/analytics.json'
import nodeAnalyticsJson from './fixtures/node-analytics.json'

// ---------------------------------------------------------------------------
// Fixtures are illustrative test data. The analytics fixtures were trimmed
// from the backend's real Phase 6 results (see scripts/capture-fixtures.mjs).
// The chat/explorer fixtures below are reconstructed from the recorded BHD
// retrieval (results/chatbot_answers54_known_final.json) for a schema-faithful
// shape; they are not assertions about the live snapshot.
// ---------------------------------------------------------------------------

export const healthReady: HealthResponse = {
  status: 'ready',
  provider: 'ollama',
  model_available: true,
  model_size_verified: true,
  parameter_count_verified: true,
  parameter_policy_passed: true,
  capabilities_verified: true,
  neo4j: true,
  ollama_model_available: true,
  model: 'qwen3:4b-instruct',
  api_version: '1.0.0',
}

export const healthDegraded: HealthResponse = {
  status: 'degraded',
  provider: 'ollama',
  model_available: false,
  model_size_verified: false,
  parameter_count_verified: false,
  parameter_policy_passed: false,
  capabilities_verified: false,
  neo4j: false,
  ollama_model_available: false,
  model: 'qwen3:4b-instruct',
  api_version: '1.0.0',
}

// Entity ids (real, from the recorded BHD retrieval).
const BHD = 'wp:vi:3436118'
const HANH = 'mention:2d26142d8467bcac6391a861'
const BINH = 'wp:vi:19567905'
const EDGE_HANH = 'edge:4a6ab86537f9794b971ead0f'
const EDGE_BINH = 'edge:8cc0811e02afa4e8a25ddbfa'
const EV_HANH = 'ev:2a5d3c194da28a6b2eb355ea'
const EV_BINH = 'ev:41e1f70a27dbe83b39f93336'

const citationHanh: AnswerCitation = {
  marker: 1,
  reference: {
    evidence_id: EV_HANH,
    relationship_id: EDGE_HANH,
    provenance: {
      language: 'vi',
      page_id: 3436118,
      title: 'BHD',
      url: 'https://vi.wikipedia.org/wiki/BHD',
      revision_id: 32823246,
      revision_url: 'https://vi.wikipedia.org/w/index.php?oldid=32823246',
      revision_timestamp: '2017-11-02T14:30:04Z',
      retrieved_at: '2026-11-11T09:25:15.721532+00:00',
      locator: 'infobox.founder',
      method: 'infobox_named_slot',
    },
    temporal: {
      evidence_id: EV_HANH,
      relationship_id: EDGE_HANH,
      verdict: 'supported',
      reason: 'no_temporal_constraint',
    },
    review_status: 'accepted_rule_unreviewed',
    score: [2, 0, 0, 1],
    disposition: 'selected',
    representative_id: null,
    extra_id_occurrences: 0,
    extra_identical_records: 0,
  },
}

const citationBinh: AnswerCitation = {
  marker: 2,
  reference: {
    evidence_id: EV_BINH,
    relationship_id: EDGE_BINH,
    provenance: {
      language: 'vi',
      page_id: 3436118,
      title: 'BHD',
      url: 'https://vi.wikipedia.org/wiki/BHD',
      revision_id: 71834654,
      revision_url: 'https://vi.wikipedia.org/w/index.php?oldid=71834654',
      revision_timestamp: '2024-10-02T19:32:11Z',
      retrieved_at: '2026-11-11T09:25:15.721532+00:00',
      locator: 'infobox.founder+foundation',
      method: 'infobox',
    },
    temporal: {
      evidence_id: EV_BINH,
      relationship_id: EDGE_BINH,
      verdict: 'supported',
      reason: 'no_temporal_constraint',
    },
    review_status: 'accepted_rule_unreviewed',
    score: [2, 0, 0, 1],
    disposition: 'selected',
    representative_id: null,
    extra_id_occurrences: 0,
    extra_identical_records: 0,
  },
}


export const chatBhd: ChatResponse = {
  question: 'Những ai là nhà sáng lập của BHD?',
  resolved_question: 'Những ai là nhà sáng lập của BHD?',
  answer: {
    text:
      'Ngô Thị Bích Hạnh sáng lập BHD [1].\nNguyễn Phan Quang Bình sáng lập BHD [2].\nCác phát biểu dựa trên bản trích xuất từ nguồn và chưa được thẩm định độc lập.',
    cited_evidence_ids: [EV_HANH, EV_BINH],
    status: 'success',
    method: 'hybrid',
    claims: [
      {
        text: 'Ngô Thị Bích Hạnh sáng lập BHD [1].',
        provenance: 'evidence',
        entity_ids: [HANH, BHD],
        relationship_id: EDGE_HANH,
        relationship_type: 'FOUNDED',
        evidence_id: EV_HANH,
        temporal: 'supported',
        event_year: null,
        count: null,
        count_unit: null,
        recorded_time: ['reported_in_archived_revision', 'unspecified_at_revision'],
        attribution: 'source_record',
      },
      {
        text: 'Nguyễn Phan Quang Bình sáng lập BHD [2].',
        provenance: 'evidence',
        entity_ids: [BINH, BHD],
        relationship_id: EDGE_BINH,
        relationship_type: 'FOUNDED',
        evidence_id: EV_BINH,
        temporal: 'supported',
        event_year: null,
        count: null,
        count_unit: null,
        recorded_time: ['reported_in_archived_revision', 'unspecified_at_revision'],
        attribution: 'source_record',
      },
    ],
    citations: [citationHanh, citationBinh],
    entity_ids: [HANH, BHD, BINH],
    relationship_ids: [EDGE_HANH, EDGE_BINH],
    qualifications: ['Các phát biểu dựa trên bản trích xuất từ nguồn và chưa được thẩm định độc lập.'],
    limitations: [],
    coverage: {
      retrieved_paths: 2,
      supported_paths: 2,
      packed_paths: [0, 1],
      answered_paths: [0, 1],
      uncertain_paths: [],
      row_limit: false,
      unresolved_subject_paths: [],
    },
    validation: 'validated',
    answer_model_calls: 1,
    input_tokens: 1119,
    output_tokens: 27,
    latency_ms: 561.28,
  },
  graph: {
    schema_version: 1,
    nodes: [
      { id: BHD, name: 'BHD', labels: ['Organization', 'VNBusinessEntity'], aliases: null },
      { id: HANH, name: 'Ngô Thị Bích Hạnh', labels: ['Person', 'VNBusinessEntity'], aliases: null },
      { id: BINH, name: 'Nguyễn Phan Quang Bình', labels: ['Person', 'VNBusinessEntity'], aliases: null },
    ],
    relationships: [
      {
        id: EDGE_HANH,
        type: 'FOUNDED',
        source: HANH,
        target: BHD,
        event_year: null,
        temporal_status: null,
        review_status: 'accepted_rule_unreviewed',
        evidence_ids: [EV_HANH],
      },
      {
        id: EDGE_BINH,
        type: 'FOUNDED',
        source: BINH,
        target: BHD,
        event_year: null,
        temporal_status: null,
        review_status: 'accepted_rule_unreviewed',
        evidence_ids: [EV_BINH],
      },
    ],
    paths: [
      { nodes: [HANH, BHD], relationships: [EDGE_HANH] },
      { nodes: [BINH, BHD], relationships: [EDGE_BINH] },
    ],
    uncertain_paths: [],
    at_row_limit: false,
    graph_status: 'success',
    evidence_state: 'available',
    path_evidence: [
      {
        node_ids: [HANH, BHD],
        relationship_ids: [EDGE_HANH],
        graph_uncertain: false,
        structurally_complete: true,
        temporal: 'supported',
        presentation_complete: true,
      },
      {
        node_ids: [BINH, BHD],
        relationship_ids: [EDGE_BINH],
        graph_uncertain: false,
        structurally_complete: true,
        temporal: 'supported',
        presentation_complete: true,
      },
    ],
    selected_evidence: [
      {
        evidence_id: EV_HANH,
        relationship_id: EDGE_HANH,
        source: 'vi.wikipedia',
        excerpt: 'Ngô Thị Bích Hạnh\nfoundation = 1996',
        text: '',
        provenance: citationHanh.reference.provenance,
        review_status: 'accepted_rule_unreviewed',
      },
      {
        evidence_id: EV_BINH,
        relationship_id: EDGE_BINH,
        source: 'vi.wikipedia',
        excerpt: 'Nguyễn Phan Quang Bình\nfoundation = 1996',
        text: '',
        provenance: citationBinh.reference.provenance,
        review_status: 'accepted_rule_unreviewed',
      },
    ],
    references: [citationHanh.reference, citationBinh.reference],
    citations: [citationHanh, citationBinh],
    coverage: {
      retrieved_paths: 2,
      supported_paths: 2,
      packed_paths: [0, 1],
      answered_paths: [0, 1],
      uncertain_paths: [],
      row_limit: false,
      unresolved_subject_paths: [],
    },
    context_truncated: false,
    evidence_limits: [],
    evidence_issues: [],
    edge_evidence: [
      {
        relationship_id: EDGE_HANH,
        source_id: HANH,
        target_id: BHD,
        relationship_type: 'FOUNDED',
        review_status: 'accepted_rule_unreviewed',
        unresolved_ids: [],
        unlisted_reference_count: 0,
      },
      {
        relationship_id: EDGE_BINH,
        source_id: BINH,
        target_id: BHD,
        relationship_type: 'FOUNDED',
        review_status: 'accepted_rule_unreviewed',
        unresolved_ids: [],
        unlisted_reference_count: 0,
      },
    ],
    context_outcome: 'available',
    row_limit: null,
    max_hops: null,
    binding_ids: [],
    count: null,
    count_unit: null,
  },
}

export const entitySearchBhd: EntitySearchResponse = {
  query: 'BHD',
  total: 1,
  limit: 20,
  has_more: false,
  items: [{ id: BHD, name: 'BHD', labels: ['Organization', 'VNBusinessEntity'], aliases: null }],
}

export const neighborsBhd: NeighborsResponse = {
  schema_version: 1,
  center_id: BHD,
  nodes: [
    { id: BHD, name: 'BHD', labels: ['Organization', 'VNBusinessEntity'], aliases: null },
    { id: HANH, name: 'Ngô Thị Bích Hạnh', labels: ['Person', 'VNBusinessEntity'], aliases: null },
    { id: BINH, name: 'Nguyễn Phan Quang Bình', labels: ['Person', 'VNBusinessEntity'], aliases: null },
  ],
  relationships: [
    { id: EDGE_HANH, source: HANH, target: BHD, type: 'FOUNDED' },
    { id: EDGE_BINH, source: BINH, target: BHD, type: 'FOUNDED' },
  ],
  relationship_type: null,
  limit: 30,
  has_more: false,
}

export const evidenceBhd: GraphEvidenceResponse = {
  schema_version: 1,
  relationship: {
    id: EDGE_HANH,
    type: 'FOUNDED',
    source: HANH,
    target: BHD,
    event_year: null,
    temporal_status: null,
    review_status: 'accepted_rule_unreviewed',
    evidence_ids: [EV_HANH],
  },
  evidence_state: 'available',
  selected_evidence: [
    {
      evidence_id: EV_HANH,
      relationship_id: EDGE_HANH,
      source: 'vi.wikipedia',
      excerpt: 'Ngô Thị Bích Hạnh\nfoundation = 1996',
      text: '',
      provenance: citationHanh.reference.provenance,
      review_status: 'accepted_rule_unreviewed',
    },
  ],
  references: [citationHanh.reference],
  evidence_issues: [],
  edge_evidence: [
    {
      relationship_id: EDGE_HANH,
      source_id: HANH,
      target_id: BHD,
      relationship_type: 'FOUNDED',
      review_status: 'accepted_rule_unreviewed',
      unresolved_ids: [],
      unlisted_reference_count: 0,
    },
  ],
  limitations: [],
  evaluated_at: '2026-11-11T09:25:15.721532+00:00',
  temporal_scope: 'unspecified',
  limit: 12,
}

export const analyticsFixture = analyticsJson as AnalyticsResponse
export const nodeAnalyticsFixture = nodeAnalyticsJson as NodeAnalyticsResponse
