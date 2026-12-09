import { Info, RefreshCw, ZoomIn, ZoomOut } from 'lucide-react'
import { useCallback, useEffect, useRef, useState } from 'react'

import type { GraphElements } from '@/lib/graph'
import { GraphCanvas, type GraphCanvasControls } from './GraphCanvas'

const controlButtonClass =
  'flex h-8 w-8 items-center justify-center text-slate-500 transition-colors hover:bg-[var(--accent-soft)] hover:text-slate-700 dark:text-slate-400 dark:hover:text-slate-200'

const controlCellClass = 'border-l border-slate-300 dark:border-slate-600'

const ZOOM_PERCENT_STEPS = [25, 50, 75, 100, 125, 150, 175, 200]
const MIN_ZOOM_PERCENT = 25
const MAX_ZOOM_PERCENT = 200
// The visual size previously shown as 150% is the new 100% reference.
const BASE_ZOOM = 1.5
const WHEEL_PERCENT_STEP = 10

const percentToZoom = (percent: number) => (percent / 100) * BASE_ZOOM

function nextZoomPercent(percent: number): number {
  return ZOOM_PERCENT_STEPS.find((step) => step > percent + 0.5) ?? MAX_ZOOM_PERCENT
}

function previousZoomPercent(percent: number): number {
  return (
    [...ZOOM_PERCENT_STEPS].reverse().find((step) => step < percent - 0.5) ?? MIN_ZOOM_PERCENT
  )
}

export interface GraphViewportProps {
  elements: GraphElements
  layout?: 'breadthfirst' | 'cose'
  highlightedNodeIds?: readonly string[]
  highlightedEdgeIds?: readonly string[]
  dimOthers?: boolean
  onSelectNode?: (nodeId: string) => void
  onSelectEdge?: (edgeId: string) => void
  onActivateNode?: (nodeId: string) => void
  onActivateEdge?: (edgeId: string) => void
  onBackgroundTap?: () => void
  emptyMessage?: string
  /** Initial zoom percentage. `null` keeps the fitted zoom (Explorer). */
  initialZoomPercent?: number | null
}

/** Shared graph surface: dot grid, labels toggle, legend and zoom toolbar. */
export function GraphViewport({
  elements,
  layout = 'breadthfirst',
  highlightedNodeIds,
  highlightedEdgeIds,
  dimOthers = false,
  onSelectNode,
  onSelectEdge,
  onActivateNode,
  onActivateEdge,
  onBackgroundTap,
  emptyMessage = 'Không có dữ liệu đồ thị.',
  initialZoomPercent = 100,
}: GraphViewportProps) {
  const [showLabels, setShowLabels] = useState(true)
  const [showLegend, setShowLegend] = useState(false)
  const [controls, setControls] = useState<GraphCanvasControls | null>(null)
  const [zoomPercent, setZoomPercent] = useState(initialZoomPercent ?? 100)
  const zoomPercentRef = useRef(initialZoomPercent ?? 100)
  const surfaceRef = useRef<HTMLDivElement>(null)
  const gridRef = useRef<HTMLDivElement>(null)
  const legendRef = useRef<HTMLDivElement>(null)
  const legendButtonRef = useRef<HTMLButtonElement>(null)

  const handleViewport = useCallback(
    ({ zoom, pan }: { zoom: number; pan: { x: number; y: number } }) => {
      const element = gridRef.current
      if (element) {
        element.style.backgroundSize = `${26 * zoom}px ${26 * zoom}px`
        element.style.backgroundPosition = `${pan.x}px ${pan.y}px`
      }
      const percent = Math.min(
        MAX_ZOOM_PERCENT,
        Math.max(MIN_ZOOM_PERCENT, Math.round((zoom / BASE_ZOOM) * 100)),
      )
      if (percent !== zoomPercentRef.current) {
        zoomPercentRef.current = percent
        setZoomPercent(percent)
      }
    },
    [],
  )

  const applyZoomPercent = useCallback(
    (next: number) => {
      const clamped = Math.min(MAX_ZOOM_PERCENT, Math.max(MIN_ZOOM_PERCENT, next))
      zoomPercentRef.current = clamped
      setZoomPercent(clamped)
      controls?.setZoom(percentToZoom(clamped))
    },
    [controls],
  )

  // Wheel zoom: exactly 10 percentage points per notch, clamped to 25–200%.
  useEffect(() => {
    const element = surfaceRef.current
    if (!element) return
    let accumulated = 0
    const onWheel = (event: WheelEvent) => {
      event.preventDefault()
      accumulated += event.deltaY
      if (Math.abs(accumulated) < 40) return
      const direction = accumulated < 0 ? 1 : -1
      accumulated = 0
      const next = Math.min(
        MAX_ZOOM_PERCENT,
        Math.max(MIN_ZOOM_PERCENT, zoomPercentRef.current + direction * WHEEL_PERCENT_STEP),
      )
      zoomPercentRef.current = next
      setZoomPercent(next)
      const rect = element.getBoundingClientRect()
      controls?.setZoom(percentToZoom(next), {
        x: event.clientX - rect.left,
        y: event.clientY - rect.top,
      })
    }
    element.addEventListener('wheel', onWheel, { passive: false })
    return () => element.removeEventListener('wheel', onWheel)
  }, [controls])

  useEffect(() => {
    if (!showLegend) return
    const onPointerDown = (event: MouseEvent) => {
      const target = event.target as Node
      if (legendRef.current?.contains(target) || legendButtonRef.current?.contains(target)) return
      setShowLegend(false)
    }
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setShowLegend(false)
    }
    document.addEventListener('mousedown', onPointerDown)
    document.addEventListener('keydown', onKeyDown)
    return () => {
      document.removeEventListener('mousedown', onPointerDown)
      document.removeEventListener('keydown', onKeyDown)
    }
  }, [showLegend])

  return (
    <div
      ref={surfaceRef}
      className="graph-surface relative h-full w-full overflow-hidden rounded-xl border border-slate-200 dark:border-slate-700"
    >
      {elements.nodes.length === 0 ? (
        <div className="flex h-full items-center justify-center px-4 text-center text-sm text-slate-400 dark:text-slate-500">
          {emptyMessage}
        </div>
      ) : (
        <>
          <div
            ref={gridRef}
            aria-hidden="true"
            className="graph-grid pointer-events-none absolute inset-0 z-0"
          />
          <GraphCanvas
            elements={elements}
            layout={layout}
            defaultZoom={initialZoomPercent == null ? undefined : percentToZoom(initialZoomPercent)}
            manualZoom
            showEdgeLabels={showLabels}
            highlightedNodeIds={highlightedNodeIds}
            highlightedEdgeIds={highlightedEdgeIds}
            dimOthers={dimOthers}
            onSelectNode={onSelectNode}
            onSelectEdge={onSelectEdge}
            onActivateNode={onActivateNode}
            onActivateEdge={onActivateEdge}
            onBackgroundTap={onBackgroundTap}
            onReady={setControls}
            onViewportChange={handleViewport}
          />

          <label className="absolute left-2.5 top-2.5 z-10 flex select-none items-center gap-1.5 text-xs font-medium text-slate-600 dark:text-slate-300">
            <input
              type="checkbox"
              className="accent-[var(--accent)]"
              checked={showLabels}
              onChange={(event) => setShowLabels(event.target.checked)}
            />
            Nhãn quan hệ
          </label>

          {showLegend ? (
            <div
              ref={legendRef}
              role="dialog"
              aria-label="Chú thích đồ thị"
              className="absolute bottom-14 right-2 z-20 w-60 rounded-xl border border-slate-200 bg-[var(--surface)] p-3 text-xs shadow-lg dark:border-slate-700"
            >
              <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                Chú thích
              </p>
              <GraphLegendItems />
            </div>
          ) : null}

          <div className="absolute bottom-2 right-2 z-10 flex items-center overflow-hidden rounded-md bg-[var(--surface)]/70 backdrop-blur-sm">
            <button
              type="button"
              onClick={() => controls?.relayout()}
              aria-label="Sắp xếp lại đồ thị"
              title="Sắp xếp lại"
              className={controlButtonClass}
            >
              <RefreshCw className="h-4 w-4" />
            </button>
            <button
              ref={legendButtonRef}
              type="button"
              onClick={() => setShowLegend((value) => !value)}
              aria-label="Chú thích đồ thị"
              aria-expanded={showLegend}
              title="Chú thích"
              className={`${controlButtonClass} ${controlCellClass} ${
                showLegend ? 'bg-[var(--accent-soft)] text-[var(--accent)]' : ''
              }`}
            >
              <Info className="h-4 w-4" />
            </button>
            <button
              type="button"
              onClick={() => applyZoomPercent(nextZoomPercent(zoomPercent))}
              aria-label="Phóng to đồ thị"
              title="Phóng to"
              className={`${controlButtonClass} ${controlCellClass}`}
            >
              <ZoomIn className="h-4 w-4" />
            </button>
            <span
              className={`${controlCellClass} flex h-8 min-w-14 items-center justify-center px-2 text-[11px] font-medium tabular-nums text-slate-500 dark:text-slate-400`}
            >
              {zoomPercent}%
            </span>
            <button
              type="button"
              onClick={() => applyZoomPercent(previousZoomPercent(zoomPercent))}
              aria-label="Thu nhỏ đồ thị"
              title="Thu nhỏ"
              className={`${controlButtonClass} ${controlCellClass}`}
            >
              <ZoomOut className="h-4 w-4" />
            </button>
          </div>
        </>
      )}
    </div>
  )
}

function GraphLegendItems() {
  return (
    <>
      <div className="flex flex-wrap gap-x-4 gap-y-1">
        <LegendItem color="bg-blue-600" label="Người (Person)" />
        <LegendItem color="bg-amber-600" label="Tổ chức (Organization)" />
        <LegendItem color="border-emerald-500" label="Đường được hỗ trợ" line />
        <LegendItem color="border-red-500" label="Đường không chắc chắn" line dashed />
        <LegendItem color="border-slate-400" label="Quan hệ khác" line />
      </div>
      <p className="mt-1">Mũi tên chỉ chiều source → target.</p>
    </>
  )
}

function LegendItem({
  color,
  label,
  line,
  dashed,
}: {
  color: string
  label: string
  line?: boolean
  dashed?: boolean
}) {
  return (
    <span className="flex items-center gap-1.5">
      {line ? (
        <span
          className={`inline-block h-0 w-4 border-t-2 ${dashed ? 'border-dashed' : 'border-solid'} ${color}`}
        />
      ) : (
        <span className={`inline-block h-2.5 w-2.5 rounded-full ${color}`} />
      )}
      {label}
    </span>
  )
}
