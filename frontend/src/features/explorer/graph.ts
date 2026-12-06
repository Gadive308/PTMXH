import type { NeighborsResponse, NodeRecord } from '../../api/client'

export const MAX_NODES = 120
export const MAX_EDGES = 240
export const HOP_LIMIT = 30

export type Neighborhood = Pick<NeighborsResponse, 'nodes' | 'relationships'>

export function mergeNeighborhood(graph: Neighborhood, page: NeighborsResponse) {
  const nodes = new Map(graph.nodes.map(node => [node.id, node]))
  const edges = new Map(graph.relationships.map(edge => [edge.id, edge]))
  const incoming = new Map(page.nodes.map(node => [node.id, node]))
  let limited = false

  // Admit an edge and its missing endpoints together, including parallel edges and loops.
  for (const edge of page.relationships) {
    if (edges.has(edge.id)) continue
    const missing = [...new Set([edge.source, edge.target])].filter(id => !nodes.has(id))
    if (edges.size >= MAX_EDGES || nodes.size + missing.length > MAX_NODES) {
      limited = true
      continue
    }
    for (const id of missing) {
      const node = incoming.get(id)
      if (!node) throw new Error('API trả về quan hệ thiếu thực thể đầu hoặc cuối.')
      nodes.set(id, node)
    }
    edges.set(edge.id, edge)
  }

  return { graph: { nodes: [...nodes.values()], relationships: [...edges.values()] }, limited }
}

export function entityKind(node: NodeRecord) {
  if (node.labels.includes('Person')) return 'Cá nhân'
  if (node.labels.includes('Organization')) return 'Tổ chức'
  return node.labels.join(', ')
}

