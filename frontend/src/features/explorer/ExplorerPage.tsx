import { useEffect, useMemo, useRef, useState } from 'react'

import { useExplorerState } from '@/app/ExplorerContext'
import { EvidencePanel } from '@/components/EvidencePanel'
import { ExplorerGraph } from './ExplorerGraph'
import { NodePortraitPanel } from './NodePortraitPanel'

const MIN_PORTRAIT_WIDTH = 280
const MAX_PORTRAIT_WIDTH = 860

export function ExplorerPage() {
  const explorer = useExplorerState()
  const containerRef = useRef<HTMLDivElement>(null)
  const [containerWidth, setContainerWidth] = useState(0)
  // The entity panel takes about 35% of the workspace; the graph gets the remaining 65%.
  const [portraitRatio, setPortraitRatio] = useState(0.35)

  useEffect(() => {
    const element = containerRef.current
    if (!element) return
    const update = (width: number) => setContainerWidth(width)
    update(element.getBoundingClientRect().width)
    const observer = new ResizeObserver((entries) => {
      const width = entries[0]?.contentRect.width ?? element.getBoundingClientRect().width
      if (width > 0) update(width)
    })
    observer.observe(element)
    return () => observer.disconnect()
  }, [])

  const selectedNode = useMemo(
    () => explorer.elements.nodes.find((node) => node.data.id === explorer.selectedNodeId) ?? null,
    [explorer.elements, explorer.selectedNodeId],
  )

  const totalWidth = containerWidth > 0 ? containerWidth : typeof window === 'undefined' ? 1200 : window.innerWidth
  const portraitMax = Math.min(Math.max(totalWidth * 0.75, MIN_PORTRAIT_WIDTH), MAX_PORTRAIT_WIDTH)
  const portraitWidth = Math.round(
    Math.min(Math.max(totalWidth * portraitRatio, MIN_PORTRAIT_WIDTH), portraitMax),
  )
  const portraitWidthFor = (width: number) =>
    Math.min(Math.max(width, MIN_PORTRAIT_WIDTH), portraitMax)

  const startPortraitResize = (event: React.PointerEvent<HTMLDivElement>) => {
    event.preventDefault()
    const startX = event.clientX
    const startWidth = portraitWidth
    const move = (moveEvent: PointerEvent) => {
      const next = startWidth + startX - moveEvent.clientX
      setPortraitRatio(portraitWidthFor(next) / totalWidth)
    }
    const stop = () => {
      window.removeEventListener('pointermove', move)
      window.removeEventListener('pointerup', stop)
    }
    window.addEventListener('pointermove', move)
    window.addEventListener('pointerup', stop)
  }

  const resizePortraitBy = (delta: number) => {
    setPortraitRatio(portraitWidthFor(portraitWidth + delta) / totalWidth)
  }

  return (
    <div ref={containerRef} className="relative flex h-full">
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
            aria-valuemin={MIN_PORTRAIT_WIDTH}
            aria-valuemax={MAX_PORTRAIT_WIDTH}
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
