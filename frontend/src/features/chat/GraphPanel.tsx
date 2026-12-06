import { useEffect, useState } from 'react'
import { Maximize, Minimize } from 'lucide-react'
import { GraphCanvas } from '../../components/graph/GraphCanvas'
import { EvidencePanel } from '../../components/evidence/EvidencePanel'
import type { ChatResponse } from '../../api/client'

const EMPTY_EDGES: string[] = []

export function GraphPanel({
  response,
  theme,
}: {
  response: ChatResponse
  theme: 'light' | 'dark'
}) {
  const [selectedEdge, setSelectedEdge] =
    useState<string | null>(null)

  const [selectedPath, setSelectedPath] =
    useState<number | null>(null)

  const [expanded, setExpanded] = useState(false)

  const graph = response.graph

  const paths = [
    ...graph.paths.map((path) => ({
      ...path,
      uncertain: false,
    })),
    ...graph.uncertain_paths.map((path) => ({
      ...path,
      uncertain: true,
    })),
  ]

  const names = new Map(
    graph.nodes.map((node) => [node.id, node.name]),
  )

  const highlightedEdges = selectedPath === null
    ? EMPTY_EDGES
    : paths[selectedPath]?.relationships ?? EMPTY_EDGES

  useEffect(() => {
    if (!expanded) return

    function escape(event: KeyboardEvent) {
      if (event.key === 'Escape') setExpanded(false)
    }

    window.addEventListener('keydown', escape)

    return () => window.removeEventListener('keydown', escape)
  }, [expanded])

  return (
    <aside className="chat-graph-panel">
      <section className={`graph-card ${expanded ? 'expanded' : ''}`}>
        <div className="section-heading">
          <h3>Đồ thị truy xuất</h3>

          <button
            className="icon-button"
            type="button"
            aria-label={expanded ? 'Thu gọn đồ thị' : 'Mở rộng đồ thị'}
            onClick={() => setExpanded((value) => !value)}
          >
            {expanded
              ? <Minimize size={17} />
              : <Maximize size={17} />}
          </button>
        </div>

        <div className="graph-legend">
          <span><i className="legend-person" /> Cá nhân</span>
          <span><i className="legend-org" /> Tổ chức</span>
          <span><i className="legend-uncertain" /> Chưa chắc chắn</span>
        </div>

        <GraphCanvas
          graph={graph}
          theme={theme}
          highlightedEdges={highlightedEdges}
          onEdgeSelect={setSelectedEdge}
        />

        <div className="graph-summary">
          {graph.nodes.length} node
          {' · '}
          {graph.relationships.length} cạnh
          {' · '}
          {paths.length} đường truy xuất
        </div>
      </section>

      {graph.count != null && (
        <section className="graph-card">
          <h3>Kết quả đếm</h3>
          <strong className="aggregate-value">{graph.count}</strong>
          <p className="muted small-text">
            Đơn vị: {graph.count_unit ?? 'Không rõ'}
          </p>
        </section>
      )}

      {!!paths.length && (
        <section className="graph-card">
          <div className="section-heading">
            <h3>Đường truy xuất</h3>
            {selectedPath !== null && (
              <button
                className="text-button"
                onClick={() => setSelectedPath(null)}
              >
                Bỏ chọn
              </button>
            )}
          </div>

          <p className="muted small-text">
            Chọn đường để highlight trên đồ thị.
            Đây là các đường truy xuất, không phải tất cả
            đều đã được dùng để tạo câu trả lời.
          </p>

          <div className="path-list">
            {paths.map((path, index) => (
              <button
                key={index}
                type="button"
                className={
                  `path-item ${index === selectedPath ? 'selected' : ''}`
                }
                onClick={() => setSelectedPath(index)}
              >
                <span>
                  {path.relationships.length} hop
                  {' · '}
                  {path.uncertain
                    ? 'Chưa đủ căn cứ thời gian'
                    : `Đường ${index + 1}`}
                </span>

                <strong>
                  {path.nodes.map((id) => names.get(id) ?? id).join(' — ')}
                </strong>
              </button>
            ))}
          </div>
        </section>
      )}

      {(graph.at_row_limit || graph.context_truncated) && (
        <div className="warning-box">
          Kết quả bị giới hạn bởi ngân sách truy xuất
          hoặc context của mô hình.
        </div>
      )}

      <EvidencePanel
        response={response}
        relationshipId={selectedEdge}
      />
    </aside>
  )
}