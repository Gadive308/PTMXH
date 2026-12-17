import { useMemo, useState } from 'react'

import { useExplorerState } from '@/app/ExplorerContext'
import { EvidencePanel } from '@/components/EvidencePanel'
import { ExplorerGraph } from './ExplorerGraph'
import { NodePortraitPanel } from './NodePortraitPanel'

export function ExplorerPage() {
  const explorer = useExplorerState()

  const selectedNode = useMemo(
    () => explorer.elements.nodes.find((node) => node.data.id === explorer.selectedNodeId) ?? null,
    [explorer.elements, explorer.selectedNodeId],
  )
  const [portraitWidth, setPortraitWidth] = useState(520)

  const startPortraitResize = (event: React.PointerEvent<HTMLDivElement>) => {
    event.preventDefault()
    const startX = event.clientX
    const startWidth = portraitWidth
    const maxWidth = Math.min(window.innerWidth * 0.75, 860)
    const move = (moveEvent: PointerEvent) => {
      const next = startWidth + startX - moveEvent.clientX
      setPortraitWidth(Math.round(Math.min(Math.max(next, 340), maxWidth)))
    }
    const stop = () => {
      window.removeEventListener('pointermove', move)
      window.removeEventListener('pointerup', stop)
    }
    window.addEventListener('pointermove', move)
    window.addEventListener('pointerup', stop)
  }

  const resizePortraitBy = (delta: number) => {
    setPortraitWidth((width) => Math.min(Math.max(width + delta, 340), 860))
  }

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
      </div>

      {selectedNode && !explorer.selectedEdgeId ? (
        <div
          className="portrait-panel absolute inset-y-0 right-0 z-20 flex w-full flex-col border-l border-slate-200 shadow-2xl dark:border-slate-800 md:static md:shrink-0 md:shadow-none"
          style={{ '--portrait-width': `${portraitWidth}px` } as React.CSSProperties}
        >
          <div
            role="separator"
            aria-orientation="vertical"
            aria-label="Kéo để chỉnh độ rộng chân dung"
            aria-valuemin={340}
            aria-valuemax={860}
            aria-valuenow={portraitWidth}
            tabIndex={0}
            title="Kéo hoặc dùng phím ← → để chỉnh độ rộng"
            onPointerDown={startPortraitResize}
            onKeyDown={(event) => {
              if (event.key === 'ArrowLeft') {
                event.preventDefault()
                resizePortraitBy(24)
              } else if (event.key === 'ArrowRight') {
                event.preventDefault()
                resizePortraitBy(-24)
              }
            }}
            className="absolute inset-y-0 left-0 z-30 hidden w-1.5 -translate-x-1/2 cursor-col-resize touch-none bg-transparent transition-colors hover:bg-sky-400/60 focus:bg-sky-400/60 focus:outline-none md:block"
          />
          <NodePortraitPanel
            entityId={selectedNode.data.id}
            onClose={() => explorer.selectNode(null)}
            onOpenNode={(id) => {
              void explorer.openEntity(id).then(() => explorer.selectNode(id))
            }}
          />
        </div>
      ) : null}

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
