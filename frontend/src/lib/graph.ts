import type {
  EdgeRecord,
  ExplorerRelationship,
  GraphView,
  NodeRecord,
} from '@/api/types'

export type NodeKind = 'Person' | 'Organization' | 'Other'

export function nodeKind(labels: string[]): NodeKind {
  if (labels.includes('Person')) return 'Person'
  if (labels.includes('Organization')) return 'Organization'
  return 'Other'
}

export function nodeKindClass(kind: NodeKind): string {
  return kind === 'Person' ? 'kind-person' : kind === 'Organization' ? 'kind-organization' : 'kind-other'
}

export interface GraphNodeData {
  id: string
  label: string
  kind: NodeKind
  aliases?: string[] | null
}

export interface GraphEdgeData {
  id: string
  source: string
  target: string
  label: string
  reviewStatus?: string | null
  temporalStatus?: string[] | null
  eventYear?: string | null
}

export interface ElementNode {
  group: 'nodes'
  data: GraphNodeData
  classes: string
}

export interface ElementEdge {
  group: 'edges'
  data: GraphEdgeData
  classes: string
}

export interface GraphElements {
  nodes: ElementNode[]
  edges: ElementEdge[]
  supportedEdgeIds: Set<string>
  uncertainEdgeIds: Set<string>
  nodeIds: Set<string>
}

function edgeClasses(data: GraphEdgeData, supported: Set<string>, uncertain: Set<string>): string {
  const classes: string[] = []
  if (uncertain.has(data.id)) classes.push('uncertain')
  else if (supported.has(data.id)) classes.push('supported')
  else classes.push('base')
  return classes.join(' ')
}

/**
 * Convert a chat GraphView into Cytoscape element definitions.
 * Node/edge identity is preserved by id; parallel edges are kept separate;
 * direction comes from source -> target (never from path order).
 */
export function graphViewToElements(graph: GraphView): GraphElements {
  const nodeById = new Map<string, NodeRecord>()
  for (const node of graph.nodes) nodeById.set(node.id, node)

  const edgeById = new Map<string, EdgeRecord>()
  for (const edge of graph.relationships) edgeById.set(edge.id, edge)

  const supportedEdgeIds = new Set<string>()
  for (const path of graph.paths) for (const id of path.relationships) supportedEdgeIds.add(id)

  const uncertainEdgeIds = new Set<string>()
  for (const path of graph.uncertain_paths) for (const id of path.relationships) uncertainEdgeIds.add(id)

  const nodes: ElementNode[] = [...nodeById.values()].map((node) => {
    const kind = nodeKind(node.labels)
    return {
      group: 'nodes',
      data: { id: node.id, label: node.name, kind, aliases: node.aliases },
      classes: nodeKindClass(kind),
    }
  })

  const edges: ElementEdge[] = [...edgeById.values()].map((edge) => {
    const data: GraphEdgeData = {
      id: edge.id,
      source: edge.source,
      target: edge.target,
      label: edge.type,
      reviewStatus: edge.review_status,
      temporalStatus: edge.temporal_status,
      eventYear: edge.event_year,
    }
    return { group: 'edges', data, classes: edgeClasses(data, supportedEdgeIds, uncertainEdgeIds) }
  })

  return {
    nodes,
    edges,
    supportedEdgeIds,
    uncertainEdgeIds,
    nodeIds: new Set(nodeById.keys()),
  }
}

/**
 * Convert a neighbors response (explorer) into Cytoscape element definitions.
 * Explorer relationships carry only id/source/target/type.
 */
export function neighborsToElements(response: {
  center_id: string
  nodes: NodeRecord[]
  relationships: ExplorerRelationship[]
}): GraphElements {
  const nodeById = new Map<string, NodeRecord>()
  for (const node of response.nodes) nodeById.set(node.id, node)

  const nodes: ElementNode[] = [...nodeById.values()].map((node) => {
    const kind = nodeKind(node.labels)
    const classes = node.id === response.center_id ? `center ${nodeKindClass(kind)}` : nodeKindClass(kind)
    return {
      group: 'nodes',
      data: { id: node.id, label: node.name, kind, aliases: node.aliases },
      classes,
    }
  })

  const edges: ElementEdge[] = response.relationships.map((rel) => ({
    group: 'edges',
    data: { id: rel.id, source: rel.source, target: rel.target, label: rel.type },
    classes: 'base',
  }))

  return {
    nodes,
    edges,
    supportedEdgeIds: new Set(),
    uncertainEdgeIds: new Set(),
    nodeIds: new Set(nodeById.keys()),
  }
}

/** Merge two element sets (used when expanding the explorer graph). */
export function mergeElements(a: GraphElements, b: GraphElements): GraphElements {
  const nodeById = new Map<string, ElementNode>()
  for (const node of [...a.nodes, ...b.nodes]) nodeById.set(node.data.id, node)

  const edgeById = new Map<string, ElementEdge>()
  for (const edge of [...a.edges, ...b.edges]) edgeById.set(edge.data.id, edge)

  const supportedEdgeIds = new Set([...a.supportedEdgeIds, ...b.supportedEdgeIds])
  const uncertainEdgeIds = new Set([...a.uncertainEdgeIds, ...b.uncertainEdgeIds])

  return {
    nodes: [...nodeById.values()],
    edges: [...edgeById.values()],
    supportedEdgeIds,
    uncertainEdgeIds,
    nodeIds: new Set(nodeById.keys()),
  }
}

/** Breadth-first layout roots: first node of the first path, else the first edge source. */
export function layoutRoots(elements: GraphElements): string[] {
  if (elements.edges.length === 0) return elements.nodes.map((n) => n.data.id).slice(0, 1)
  return [elements.edges[0].data.source]
}
