import { describe, expect, it } from 'vitest'

import type { GraphView } from '@/api/types'
import { graphViewToElements, mergeElements, neighborsToElements, nodeKind } from '@/lib/graph'

describe('nodeKind', () => {
  it('classifies Person, Organization and other', () => {
    expect(nodeKind(['Person', 'VNBusinessEntity'])).toBe('Person')
    expect(nodeKind(['Organization', 'VNBusinessEntity'])).toBe('Organization')
    expect(nodeKind(['VNBusinessEntity'])).toBe('Other')
  })
})

function graphView(overrides: Partial<GraphView> = {}): GraphView {
  return {
    schema_version: 1,
    nodes: [
      { id: 'p1', name: 'Người A', labels: ['Person', 'VNBusinessEntity'], aliases: null },
      { id: 'o1', name: 'Công ty X', labels: ['Organization', 'VNBusinessEntity'], aliases: null },
    ],
    relationships: [
      { id: 'e1', type: 'FOUNDED', source: 'p1', target: 'o1', event_year: null, temporal_status: null, review_status: 'accepted_rule_unreviewed', evidence_ids: null },
    ],
    paths: [{ nodes: ['p1', 'o1'], relationships: ['e1'] }],
    uncertain_paths: [],
    at_row_limit: false,
    graph_status: 'success',
    evidence_state: 'available',
    path_evidence: [],
    selected_evidence: [],
    references: [],
    citations: [],
    coverage: { retrieved_paths: 1, supported_paths: 1, packed_paths: [0], answered_paths: [0], uncertain_paths: [], row_limit: false, unresolved_subject_paths: [] },
    context_truncated: false,
    evidence_limits: [],
    evidence_issues: [],
    edge_evidence: [],
    context_outcome: 'available',
    row_limit: null,
    max_hops: null,
    binding_ids: [],
    count: null,
    count_unit: null,
    ...overrides,
  }
}

describe('graphViewToElements', () => {
  it('preserves direction from source -> target, not path order', () => {
    const view = graphView({
      paths: [{ nodes: ['o1', 'p1'], relationships: ['e1'] }], // reversed path order
    })
    const elements = graphViewToElements(view)
    const edge = elements.edges.find((e) => e.data.id === 'e1')
    expect(edge?.data.source).toBe('p1')
    expect(edge?.data.target).toBe('o1')
  })

  it('marks supported edges and uncertain edges separately', () => {
    const view = graphView({
      relationships: [
        { id: 'e1', type: 'FOUNDED', source: 'p1', target: 'o1', event_year: null, temporal_status: null, review_status: null, evidence_ids: null },
        { id: 'e2', type: 'CEO_OF', source: 'p2', target: 'o1', event_year: null, temporal_status: null, review_status: null, evidence_ids: null },
      ],
      nodes: [
        { id: 'p1', name: 'Người A', labels: ['Person'], aliases: null },
        { id: 'o1', name: 'Công ty X', labels: ['Organization'], aliases: null },
        { id: 'p2', name: 'Người B', labels: ['Person'], aliases: null },
      ],
      paths: [{ nodes: ['p1', 'o1'], relationships: ['e1'] }],
      uncertain_paths: [{ nodes: ['p2', 'o1'], relationships: ['e2'] }],
    })
    const elements = graphViewToElements(view)
    expect(elements.supportedEdgeIds.has('e1')).toBe(true)
    expect(elements.uncertainEdgeIds.has('e2')).toBe(true)
    const e2 = elements.edges.find((e) => e.data.id === 'e2')
    expect(e2?.classes).toContain('uncertain')
  })

  it('deduplicates nodes by id', () => {
    const view = graphView({
      nodes: [
        { id: 'p1', name: 'Người A', labels: ['Person'], aliases: null },
        { id: 'p1', name: 'Người A (trùng)', labels: ['Person'], aliases: null },
        { id: 'o1', name: 'Công ty X', labels: ['Organization'], aliases: null },
      ],
    })
    const elements = graphViewToElements(view)
    expect(elements.nodes).toHaveLength(2)
    expect(elements.nodeIds.size).toBe(2)
  })
})

describe('neighborsToElements and mergeElements', () => {
  it('merges without duplicating ids', () => {
    const base = neighborsToElements({
      center_id: 'c',
      nodes: [
        { id: 'c', name: 'Trung tâm', labels: ['Organization'], aliases: null },
        { id: 'a', name: 'A', labels: ['Person'], aliases: null },
      ],
      relationships: [{ id: 'e1', source: 'a', target: 'c', type: 'FOUNDED' }],
    })
    const extra = neighborsToElements({
      center_id: 'a',
      nodes: [
        { id: 'a', name: 'A', labels: ['Person'], aliases: null },
        { id: 'b', name: 'B', labels: ['Person'], aliases: null },
      ],
      relationships: [{ id: 'e2', source: 'a', target: 'b', type: 'FOUNDED' }],
    })
    const merged = mergeElements(base, extra)
    expect(merged.nodes).toHaveLength(3)
    expect(merged.edges).toHaveLength(2)
  })
})
