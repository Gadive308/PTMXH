import { expect, it } from 'vitest'
import { api } from '../src/api/client'
import { mergeNeighborhood } from '../src/features/explorer/graph'

// Opt in because these integration checks require the project's running graph snapshot.
it.runIf(process.env.EXPLORER_LIVE === '1')('merges actual VinFast neighborhoods and retrieves edge evidence', async () => {
  const search = await api.search('VinFast')
  const root = search.items.find(node => node.name === 'VinFast')!
  expect(root).toBeDefined()
  expect((await api.search('pham nhat vuong')).items[0].name).toBe('Phạm Nhật Vượng')
  const page = await api.neighbors(root.id)
  const initial = mergeNeighborhood({ nodes: [root], relationships: [] }, page).graph
  expect(await api.neighbors(root.id, 1)).toMatchObject({ has_more: true })
  const neighbor = page.nodes.find(node => node.name === 'Phạm Nhật Vượng') ?? page.nodes.find(node => node.id !== root.id)!
  const next = await api.neighbors(neighbor.id)
  const { graph } = mergeNeighborhood(initial, next)
  expect(mergeNeighborhood(graph, next).graph).toEqual(graph)
  const nodeIds = new Set([...page.nodes, ...next.nodes].map(node => node.id))
  const allEdges = new Map([...page.relationships, ...next.relationships].map(edge => [edge.id, edge]))
  expect(graph.nodes).toHaveLength(nodeIds.size)
  expect(graph.relationships).toHaveLength(allEdges.size)
  for (const edge of graph.relationships) {
    expect(edge).toEqual(allEdges.get(edge.id))
    expect(nodeIds.has(edge.source) && nodeIds.has(edge.target)).toBe(true)
  }
  for (const type of ['CEO_OF', 'FOUNDED']) {
    const filtered = await api.neighbors(root.id, 30, type)
    const ids = initial.relationships.filter(edge => edge.type === type).map(edge => edge.id)
    expect(ids.length).toBeGreaterThan(0)
    expect(filtered.relationships.map(edge => edge.id).sort()).toEqual(ids.sort())
  }
  const edge = initial.relationships.find(edge => edge.type === 'CEO_OF')!
  const evidence = await api.evidence(edge.id)
  expect(evidence.relationship.id).toBe(edge.id)
  expect(evidence.selected_evidence.some(item => item.relationship_id === edge.id && item.excerpt)).toBe(true)
  expect(evidence.references.some(ref => ref.provenance.revision_url || ref.provenance.url)).toBe(true)
})

