import { useEffect, useMemo, useState } from 'react'

import { GraphViewport } from '@/components/GraphViewport'
import { Loading } from '@/components/Loading'
import type { GraphElements } from '@/lib/graph'

type Highlight = { kind: 'node' | 'edge'; id: string } | null

export function ExplorerGraph({
  elements,
  limit,
  onLimitChange,
  filter,
  onFilterChange,
  availableTypes,
  hasMoreByNode,
  loadingCenter,
  graphError,
  onSelectEdge,
  onSelectNode,
}: {
  elements: GraphElements
  limit: number
  onLimitChange: (limit: number) => void
  filter: string | null
  onFilterChange: (filter: string | null) => void
  availableTypes: string[]
  hasMoreByNode: Record<string, boolean>
  loadingCenter: boolean
  graphError: string
  onSelectEdge: (edgeId: string) => void
  onSelectNode: (nodeId: string) => void
}) {
  const [highlight, setHighlight] = useState<Highlight>(null)
  const moreNodes = useMemo(
    () => Object.entries(hasMoreByNode).filter(([, value]) => value).map(([id]) => id),
    [hasMoreByNode],
  )

  // Drop a highlight that no longer exists after the graph is replaced.
  useEffect(() => {
    if (!highlight) return
    const exists =
      highlight.kind === 'node'
        ? elements.nodes.some((node) => node.data.id === highlight.id)
        : elements.edges.some((edge) => edge.data.id === highlight.id)
    if (!exists) setHighlight(null)
  }, [elements, highlight])

  return (
    <div className="flex h-full flex-col">
      <div className="flex flex-wrap items-center gap-2 border-b border-slate-200 px-3 py-2 dark:border-slate-800">
        <label className="flex items-center gap-1.5 text-xs text-slate-500 dark:text-slate-400">
          Giới hạn cạnh:
          <select
            value={limit}
            onChange={(event) => onLimitChange(Number(event.target.value))}
            className="rounded border border-slate-300 bg-white px-1.5 py-1 text-xs text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
            aria-label="Giới hạn cạnh"
          >
            {[10, 20, 30, 50, 100].map((value) => (
              <option key={value} value={value}>
                {value}
              </option>
            ))}
          </select>
        </label>
        <span className="ml-auto text-xs text-slate-400 dark:text-slate-500">
          {elements.nodes.length} node · {elements.edges.length} cạnh
        </span>
      </div>

      {availableTypes.length > 0 ? (
        <div className="flex flex-wrap items-center gap-1.5 border-b border-slate-200 px-3 py-2 dark:border-slate-800">
          <span className="text-xs text-slate-400 dark:text-slate-500">Loại quan hệ:</span>
          <FilterChip active={filter === null} onClick={() => onFilterChange(null)} label="Tất cả" />
          {availableTypes.map((type) => (
            <FilterChip key={type} active={filter === type} onClick={() => onFilterChange(type)} label={type} />
          ))}
        </div>
      ) : null}

      {moreNodes.length > 0 ? (
        <div className="border-b border-amber-200 bg-amber-50 px-3 py-1.5 text-xs text-amber-800 dark:border-amber-800 dark:bg-amber-950/40 dark:text-amber-300">
          Một số node đã bị giới hạn khi mở rộng (has_more): {moreNodes.length} node. Đồ thị hiện tại chưa phải
          toàn bộ.
        </div>
      ) : null}

      <div className="relative min-h-0 flex-1 p-3">
        {loadingCenter ? (
          <div className="absolute inset-0 z-10 flex items-center justify-center bg-white/70 dark:bg-slate-950/70">
            <Loading label="Đang tải đồ thị…" />
          </div>
        ) : null}
        {graphError && elements.nodes.length === 0 ? (
          <div className="flex h-full items-center justify-center px-6 text-sm text-red-600 dark:text-red-400">
            {graphError}
          </div>
        ) : null}
        {elements.nodes.length === 0 && !graphError && !loadingCenter ? (
          <div className="flex h-full items-center justify-center px-6 text-center text-sm text-slate-400 dark:text-slate-500">
            Tìm và chọn một thực thể để bắt đầu. Nhấn để làm nổi node/cạnh; nhấp đúp node để mở rộng,
            nhấp đúp cạnh để xem chứng cứ.
          </div>
        ) : null}
        {elements.nodes.length > 0 ? (
          <GraphViewport
            elements={elements}
            layout="cose"
            initialZoomPercent={null}
            highlightedNodeIds={highlight?.kind === 'node' ? [highlight.id] : []}
            highlightedEdgeIds={highlight?.kind === 'edge' ? [highlight.id] : []}
            dimOthers={false}
            onSelectNode={(id) => setHighlight({ kind: 'node', id })}
            onSelectEdge={(id) => setHighlight({ kind: 'edge', id })}
            onActivateNode={onSelectNode}
            onActivateEdge={onSelectEdge}
            onBackgroundTap={() => setHighlight(null)}
          />
        ) : null}
      </div>
    </div>
  )
}

function FilterChip({
  active,
  onClick,
  label,
}: {
  active: boolean
  onClick: () => void
  label: string
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`rounded-full border px-2 py-0.5 text-xs font-medium ${
        active
          ? 'border-[var(--accent)] bg-[var(--accent)] text-[var(--accent-fg)]'
          : 'border-slate-300 bg-[var(--surface)] text-slate-600 hover:bg-[var(--accent-soft)] dark:border-slate-700 dark:text-slate-300'
      }`}
    >
      {label}
    </button>
  )
}
