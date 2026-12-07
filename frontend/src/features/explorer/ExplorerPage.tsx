import { useMemo } from 'react'

import { useExplorerState } from '@/app/ExplorerContext'
import { EvidencePanel } from '@/components/EvidencePanel'
import { ExplorerGraph } from './ExplorerGraph'

export function ExplorerPage() {
  const explorer = useExplorerState()

  const selectedNode = useMemo(
    () => explorer.elements.nodes.find((node) => node.data.id === explorer.selectedNodeId) ?? null,
    [explorer.elements, explorer.selectedNodeId],
  )

  return (
    <div className="relative flex h-full">
      <div className="flex min-w-0 flex-1 flex-col">
        <ExplorerGraph
          elements={explorer.elements}
          limit={explorer.limit}
          onLimitChange={explorer.setLimit}
          filter={explorer.filter}
          onFilterChange={explorer.setFilter}
          availableTypes={explorer.availableTypes}
          hasMoreByNode={explorer.hasMoreByNode}
          loadingCenter={explorer.loadingCenter}
          graphError={explorer.graphError}
          onSelectEdge={explorer.selectEdge}
          onSelectNode={(id) => {
            explorer.selectNode(id)
            void explorer.expandNode(id)
          }}
        />
        {selectedNode && !explorer.selectedEdgeId ? (
          <div className="border-t border-slate-200 bg-[var(--surface)] px-3 py-2 text-xs text-slate-600 dark:border-slate-800 dark:text-slate-300">
            <span className="font-medium">{selectedNode.data.label}</span>
            <span className="ml-2 text-slate-400 dark:text-slate-500">{selectedNode.data.kind}</span>
            <span className="ml-2 font-mono text-[11px] text-slate-400 dark:text-slate-500">
              {selectedNode.data.id}
            </span>
            {explorer.hasMoreByNode[selectedNode.data.id] ? (
              <span className="ml-2 text-amber-600 dark:text-amber-400">(đã giới hạn khi mở rộng)</span>
            ) : null}
          </div>
        ) : null}
      </div>

      {explorer.selectedEdgeId ? (
        <div className="absolute inset-y-0 right-0 z-20 w-full border-l border-slate-200 bg-white shadow-2xl dark:border-slate-800 dark:bg-slate-900 md:static md:w-[420px] md:shrink-0 md:shadow-none">
          <EvidencePanel
            relationshipId={explorer.selectedEdgeId}
            onClose={() => explorer.selectEdge(null)}
          />
        </div>
      ) : null}
    </div>
  )
}
