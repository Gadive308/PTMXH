import { Route } from 'lucide-react'
import { useEffect, useMemo, useState } from 'react'

import type { GraphView, PathIds } from '@/api/types'
import { GraphViewport } from '@/components/GraphViewport'
import { graphViewToElements } from '@/lib/graph'

type Selection =
  | { kind: 'none' }
  | { kind: 'node'; id: string }
  | { kind: 'edge'; id: string }
  | { kind: 'path'; key: string }

interface PathEntry {
  key: string
  path: PathIds
  uncertain: boolean
}

export function ChatGraphPanel({ graph }: { graph: GraphView }) {
  const [selection, setSelection] = useState<Selection>({ kind: 'none' })

  const elements = useMemo(() => graphViewToElements(graph), [graph])
  const nodeById = useMemo(() => new Map(graph.nodes.map((node) => [node.id, node])), [graph])
  const paths = useMemo<PathEntry[]>(
    () => [
      ...graph.paths.map((path, index) => ({ key: `p-${index}`, path, uncertain: false })),
      ...graph.uncertain_paths.map((path, index) => ({
        key: `u-${index}`,
        path,
        uncertain: true,
      })),
    ],
    [graph],
  )

  const nodeName = (id: string) => nodeById.get(id)?.name ?? id

  // A new answer replaces the graph: drop highlights from the previous one.
  useEffect(() => {
    setSelection({ kind: 'none' })
  }, [graph])

  const { highlightedNodeIds, highlightedEdgeIds } = useMemo(() => {
    if (selection.kind === 'node') {
      return { highlightedNodeIds: [selection.id], highlightedEdgeIds: [] }
    }
    if (selection.kind === 'edge') {
      return { highlightedNodeIds: [], highlightedEdgeIds: [selection.id] }
    }
    if (selection.kind === 'path') {
      const entry = paths.find((item) => item.key === selection.key)
      return {
        highlightedNodeIds: entry?.path.nodes ?? [],
        highlightedEdgeIds: entry?.path.relationships ?? [],
      }
    }
    return { highlightedNodeIds: [], highlightedEdgeIds: [] }
  }, [selection, paths])

  const selectedPathKey = selection.kind === 'path' ? selection.key : ''

  return (
    <div className="flex h-full min-h-0 flex-col">
      <div className="min-h-0 flex-1 p-3">
        <GraphViewport
          elements={elements}
          layout="breadthfirst"
          highlightedNodeIds={highlightedNodeIds}
          highlightedEdgeIds={highlightedEdgeIds}
          dimOthers={false}
          onSelectNode={(id) => setSelection({ kind: 'node', id })}
          onSelectEdge={(id) => setSelection({ kind: 'edge', id })}
          onBackgroundTap={() => setSelection({ kind: 'none' })}
          emptyMessage="Không có dữ liệu đồ thị cho câu trả lời này."
        />
      </div>

      <div className="shrink-0 px-3 pb-3 pt-1">
        <label
          htmlFor="inspect-path-select"
          className="mb-1 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400"
        >
          <Route className="h-3.5 w-3.5" />
          Đường truy xuất <span className="font-normal normal-case">({paths.length})</span>
        </label>
        <select
          id="inspect-path-select"
          value={selectedPathKey}
          disabled={paths.length === 0}
          onChange={(event) => {
            const value = event.target.value
            setSelection(value ? { kind: 'path', key: value } : { kind: 'none' })
          }}
          aria-label="Chọn đường truy xuất"
          className="w-full cursor-pointer rounded-lg border border-slate-300 bg-[var(--surface)] px-2.5 py-2 text-sm text-slate-700 outline-none transition-colors focus:border-[var(--accent)] disabled:cursor-not-allowed disabled:opacity-60 dark:border-slate-700 dark:text-slate-200"
        >
          <option value="">
            {paths.length === 0 ? 'Không có đường truy xuất' : 'Chọn đường truy xuất'}
          </option>
          {paths.map((entry, index) => (
            <option key={entry.key} value={entry.key}>
              {index + 1}. {entry.path.nodes.map(nodeName).join(' → ')}
              {entry.uncertain ? ' (không chắc chắn)' : ''}
            </option>
          ))}
        </select>
      </div>
    </div>
  )
}
