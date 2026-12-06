import { useMemo, useState } from 'react'
import { Network, RotateCcw } from 'lucide-react'
import { api } from '../../api/client'
import type { GraphEvidenceResponse, NodeRecord } from '../../api/client'
import { GraphCanvas } from '../../components/graph/GraphCanvas'
import { EntitySearch } from './EntitySearch'
import { RelationshipEvidence } from './RelationshipEvidence'
import { entityKind, HOP_LIMIT, MAX_EDGES, MAX_NODES, mergeNeighborhood } from './graph'
import type { Neighborhood } from './graph'
import { useExplorerRequest } from './useExplorerRequest'
import '../../styles/explorer.css'

const EMPTY: Neighborhood = { nodes: [], relationships: [] }

export function ExplorerPage({ theme }: { theme: 'light' | 'dark' }) {
  const [root, setRoot] = useState<NodeRecord | null>(null)
  const [graph, setGraph] = useState(EMPTY)
  const [nodeId, setNodeId] = useState('')
  const [edgeId, setEdgeId] = useState<string | null>(null)
  const [filter, setFilter] = useState('')
  const [expanded, setExpanded] = useState<string[]>([])
  const [truncated, setTruncated] = useState<string[]>([])
  const [limited, setLimited] = useState(false)
  const [loadingNode, setLoadingNode] = useState<NodeRecord | null>(null)
  const [evidence, setEvidence] = useState<GraphEvidenceResponse | null>(null)
  const hopRequest = useExplorerRequest()
  const evidenceRequest = useExplorerRequest()

  const nodes = useMemo(() => new Map(graph.nodes.map(node => [node.id, node])), [graph])
  const types = [...new Set(graph.relationships.map(edge => edge.type))].sort()
  const edges = graph.relationships.filter(edge => !filter || edge.type === filter)
  const visibleIds = new Set(edges.flatMap(edge => [edge.source, edge.target]))
  if (root) visibleIds.add(root.id)
  const selectedNode = nodes.get(nodeId)
  const edge = edges.find(item => item.id === edgeId)
  const name = (id: string) => nodes.get(id)?.name ?? id

  function selectEdge(id: string | null) {
    evidenceRequest.clear()
    setEdgeId(id)
    setEvidence(null)
    if (id) void evidenceRequest.run(signal => api.evidence(id, 12, signal), setEvidence)
  }

  function selectNode(id: string) {
    selectEdge(null)
    setNodeId(id)
  }

  function fetchHop(node: NodeRecord, base: Neighborhood) {
    setLoadingNode(node)
    void hopRequest.run(signal => api.neighbors(node.id, HOP_LIMIT, undefined, signal), page => {
      const merged = mergeNeighborhood(base, page)
      setGraph(merged.graph)
      setExpanded(previous => [...previous, node.id])
      if (page.has_more) setTruncated(previous => [...previous, node.id])
      if (merged.limited) setLimited(true)
    })
  }

  function openRoot(node: NodeRecord) {
    const base = { nodes: [node], relationships: [] }
    setRoot(node)
    selectNode(node.id)
    setGraph(base)
    setFilter('')
    setExpanded([])
    setTruncated([])
    setLimited(false)
    fetchHop(node, base)
  }

  function changeFilter(type: string) {
    setFilter(type)
    selectNode(root?.id ?? '')
  }

  return (
    <div className="explorer">
      <EntitySearch onSelect={openRoot} />
      <div className="explorer-layout">
        <section className="explorer-graph">
          <header className="explorer-graph-header">
            <div>
              <h1>{root?.name ?? 'Đồ thị quan hệ'}</h1>
              {root && <p>{visibleIds.size} thực thể · {edges.length} quan hệ</p>}
            </div>
            <button type="button" className="explorer-button" disabled={!root}
              onClick={() => root && openRoot(root)} title="Tải lại vùng lân cận ban đầu">
              <RotateCcw size={15} /> Đặt lại
            </button>
          </header>
          <div className="explorer-filter">
            <label htmlFor="edge-filter">Lọc quan hệ đã tải</label>
            <select id="edge-filter" value={filter} disabled={!types.length}
              onChange={event => changeFilter(event.target.value)}>
              <option value="">Tất cả loại quan hệ</option>
              {types.map(type => <option key={type}>{type}</option>)}
            </select>
          </div>
          {root ? (
            <GraphCanvas graph={graph} theme={theme} selectedNode={edge ? undefined : nodeId}
              centerId={root.id} relationshipType={filter}
              highlightedEdges={edge ? [edge.id] : []}
              onNodeSelect={selectNode} onEdgeSelect={selectEdge} />
          ) : <div className="explorer-empty">
            <Network size={40} strokeWidth={1.3} />
            <h2>Chọn thực thể để bắt đầu</h2>
            <p>Tìm một người hoặc tổ chức để xem các quan hệ trực tiếp.</p>
          </div>}
          <div className="graph-legend">
            <span><i className="legend-person" /> Cá nhân</span>
            <span><i className="legend-org" /> Tổ chức</span>
            <span>→ Chiều quan hệ</span>
          </div>
          {hopRequest.pending && <p role="status">Đang tải quan hệ của {loadingNode?.name}…</p>}
          {hopRequest.error && <div role="alert">Không tải được quan hệ của {loadingNode?.name} · {hopRequest.error}
            <button className="text-button" onClick={() => loadingNode && fetchHop(loadingNode, graph)}>Thử lại</button>
          </div>}
          {root && expanded.includes(root.id) && !graph.relationships.length &&
            <p role="status">API không trả về quan hệ nào cho thực thể này.</p>}
          {!!truncated.length && <p className="warning-text">Còn quan hệ chưa tải tại {truncated.map(name).join(', ')}. API trả tối đa {HOP_LIMIT} quan hệ mỗi lần mở rộng.</p>}
          {limited && <p className="warning-text">Đã lược bớt quan hệ để giữ đồ thị trong giới hạn {MAX_NODES} thực thể và {MAX_EDGES} cạnh.</p>}
          {!limited && graph.relationships.length >= MAX_EDGES &&
            <p className="warning-text">Đồ thị đã đạt giới hạn {MAX_EDGES} cạnh. Chọn thực thể gốc mới để tiếp tục khám phá.</p>}
        </section>
        <aside className="explorer-context" aria-label="Chi tiết đồ thị">
          <h2>{edge ? 'Chi tiết quan hệ' : 'Chi tiết thực thể'}</h2>
          {root && selectedNode ? <>
            <label htmlFor="inspect-node">Thực thể trên đồ thị</label>
            <select id="inspect-node" value={nodeId} onChange={event => selectNode(event.target.value)}>
              {graph.nodes.filter(node => visibleIds.has(node.id)).map(node =>
                <option key={node.id} value={node.id}>{node.name}</option>)}
            </select>
            <label htmlFor="inspect-edge">Quan hệ trên đồ thị</label>
            <select id="inspect-edge" value={edge?.id ?? ''} onChange={event => selectEdge(event.target.value || null)}>
              <option value="">Chọn quan hệ để xem chứng cứ</option>
              {edges.map(item => <option key={item.id} value={item.id}>
                {name(item.source)} → {item.type} → {name(item.target)} · {item.id}
              </option>)}
            </select>
            <div className="explorer-detail">
              {edge ? <>
                <h3>{edge.type}</h3>
                <p>{name(edge.source)} → {name(edge.target)}</p>
                <p className="technical-id">{edge.id}</p>
                {evidenceRequest.pending && <p role="status">Đang tải chứng cứ…</p>}
                {evidenceRequest.error && <div role="alert">Không tải được chứng cứ · {evidenceRequest.error}
                  <button className="text-button" onClick={() => selectEdge(edge.id)}>Thử lại</button>
                </div>}
                {evidence && <RelationshipEvidence data={evidence} />}
              </> : <>
                <h3>{selectedNode.name}</h3>
                <p>{entityKind(selectedNode)}</p>
                <p className="technical-id">{selectedNode.id}</p>
                {!!selectedNode.aliases?.length && <>
                  <h4>Bí danh</h4><p>{selectedNode.aliases.join(' · ')}</p>
                </>}
                <button type="button" className="explorer-button"
                  disabled={hopRequest.pending || expanded.includes(nodeId) || graph.relationships.length >= MAX_EDGES}
                  onClick={() => fetchHop(selectedNode, graph)}>
                  <Network size={15} /> {expanded.includes(nodeId) ? 'Đã tải vùng lân cận' : 'Mở rộng một bước'}
                </button>
              </>}
            </div>
          </> : <p>Chọn nút để xem thực thể hoặc chọn cạnh để đọc chứng cứ.</p>}
        </aside>
      </div>
    </div>
  )
}

