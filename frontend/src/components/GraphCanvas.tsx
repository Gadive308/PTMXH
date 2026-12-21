import cytoscape from 'cytoscape'
import { useEffect, useRef } from 'react'

import { useTheme } from '@/app/ThemeContext'
import type { GraphElements } from '@/lib/graph'

type ElementDefinition = cytoscape.ElementDefinition
type StylesheetStyle = cytoscape.StylesheetStyle

export interface GraphCanvasControls {
  setZoom: (level: number, renderedPosition?: { x: number; y: number }) => void
  fit: () => void
  relayout: () => void
}

export interface GraphCanvasProps {
  elements: GraphElements
  layout?: 'breadthfirst' | 'cose'
  showEdgeLabels?: boolean
  fitPadding?: number
  /** Zoom applied after the initial layout/fit (e.g. 1 = 100%). */
  defaultZoom?: number
  /** Disable cytoscape's built-in wheel/pinch zoom (the caller handles zoom). */
  manualZoom?: boolean
  onSelectNode?: (nodeId: string) => void
  onSelectEdge?: (edgeId: string) => void
  /** Double-click / activate action. */
  onActivateNode?: (nodeId: string) => void
  onActivateEdge?: (edgeId: string) => void
  onReady?: (controls: GraphCanvasControls) => void
  /** Node ids that get the Obsidian-style highlight (bigger node + halo). */
  highlightedNodeIds?: readonly string[]
  /** Edge ids that get the Obsidian-style highlight (thicker accent line). */
  highlightedEdgeIds?: readonly string[]
  /** Dim everything that is not highlighted, like Obsidian's focused graph. */
  dimOthers?: boolean
  /** Called when the empty canvas background is tapped. */
  onBackgroundTap?: () => void
  /** Called whenever the graph pans, zooms or resizes. */
  onViewportChange?: (viewport: { zoom: number; pan: { x: number; y: number } }) => void
}

function nodeStyle(dark: boolean, accent: string): StylesheetStyle[] {
  return [
    {
      selector: 'node',
      style: {
        'background-color': dark ? '#71717a' : '#a1a1aa',
        label: 'data(label)',
        color: dark ? '#d4d4d8' : '#3f3f46',
        'font-size': 11,
        'text-valign': 'center',
        'text-halign': 'right',
        'text-margin-x': 6,
        'text-wrap': 'ellipsis',
        'text-max-width': '140px',
        'border-width': 1,
        'border-color': dark ? '#17171a' : '#ffffff',
        width: 14,
        height: 14,
        'overlay-opacity': 0,
      },
    },
    {
      selector: 'node.kind-person',
      style: { 'background-color': dark ? '#60a5fa' : '#3b82f6' },
    },
    {
      selector: 'node.kind-organization',
      style: { 'background-color': dark ? '#fbbf24' : '#d97706' },
    },
    {
      selector: 'node.kind-other',
      style: { 'background-color': dark ? '#a1a1aa' : '#71717a' },
    },
    {
      selector: 'node.center',
      style: {
        width: 24,
        height: 24,
        'border-width': 2,
        'border-color': dark ? '#f4f4f5' : '#18181b',
        'font-size': 12,
        'font-weight': 600,
      },
    },
    {
      selector: 'node.highlighted',
      style: {
        width: 28,
        height: 28,
        'border-width': 2,
        'border-color': accent,
        'overlay-color': accent,
        'overlay-opacity': 0.1,
        'overlay-padding': 4,
      },
    },
    {
      selector: 'node.dimmed',
      style: { opacity: 0.22 },
    },
  ]
}

function edgeStyle(dark: boolean, showLabels: boolean, accent: string): StylesheetStyle[] {
  return [
    {
      selector: 'edge',
      style: {
        width: 1,
        'line-color': dark ? 'rgba(161, 161, 170, 0.4)' : 'rgba(82, 82, 91, 0.35)',
        'target-arrow-shape': 'triangle',
        'target-arrow-color': dark ? 'rgba(161, 161, 170, 0.4)' : 'rgba(82, 82, 91, 0.35)',
        'arrow-scale': 0.6,
        'curve-style': 'bezier',
        label: 'data(label)',
        color: dark ? '#d4d4d8' : '#3f3f46',
        'font-size': 9,
        'text-rotation': 'autorotate',
        'text-background-color': dark ? '#17171a' : '#ffffff',
        'text-background-opacity': 0.85,
        'text-background-padding': '2px',
        'text-opacity': showLabels ? 1 : 0,
        'text-max-width': '80px',
        'text-wrap': 'ellipsis',
      },
    },
    {
      selector: 'edge.supported',
      style: {
        'line-color': dark ? 'rgba(74, 222, 128, 0.7)' : 'rgba(22, 163, 74, 0.65)',
        'target-arrow-color': dark ? 'rgba(74, 222, 128, 0.7)' : 'rgba(22, 163, 74, 0.65)',
        width: 1.4,
      },
    },
    {
      selector: 'edge.uncertain',
      style: {
        'line-color': dark ? 'rgba(248, 113, 113, 0.7)' : 'rgba(220, 38, 38, 0.65)',
        'target-arrow-color': dark ? 'rgba(248, 113, 113, 0.7)' : 'rgba(220, 38, 38, 0.65)',
        'line-style': 'dashed',
        width: 1.4,
      },
    },
    {
      selector: 'edge.highlighted',
      style: {
        width: 3,
        'line-color': accent,
        'target-arrow-color': accent,
        opacity: 1,
      },
    },
    {
      selector: 'edge.dimmed',
      style: { opacity: 0.15 },
    },
  ]
}

export function GraphCanvas({
  elements,
  layout = 'breadthfirst',
  showEdgeLabels = false,
  fitPadding = 64,
  defaultZoom,
  manualZoom = false,
  onSelectNode,
  onSelectEdge,
  onActivateNode,
  onActivateEdge,
  onReady,
  highlightedNodeIds,
  highlightedEdgeIds,
  dimOthers = true,
  onBackgroundTap,
  onViewportChange,
}: GraphCanvasProps) {
  const { resolved } = useTheme()
  const dark = resolved === 'dark'
  const containerRef = useRef<HTMLDivElement>(null)
  const cyRef = useRef<cytoscape.Core | null>(null)
  const handlersRef = useRef({
    onSelectNode,
    onSelectEdge,
    onActivateNode,
    onActivateEdge,
    onBackgroundTap,
  })
  const onReadyRef = useRef(onReady)
  const onViewportRef = useRef(onViewportChange)
  const fitPaddingRef = useRef(fitPadding)
  const darkRef = useRef(dark)
  darkRef.current = dark
  fitPaddingRef.current = fitPadding
  const layoutRef = useRef(layout)
  layoutRef.current = layout
  const arrangedPositionsRef = useRef<Map<string, { x: number; y: number }> | null>(null)
  const zoomAnimationRef = useRef<number | null>(null)
  const zoomLockedRef = useRef(false)
  const defaultZoomAppliedRef = useRef(false)

  const accentColor = dark ? '#f4f4f5' : '#18181b'

  const fitToView = (cy: cytoscape.Core) => {
    cy.fit(undefined, fitPaddingRef.current)
    // A handful of nodes would otherwise be blown up to the whole box.
    if (cy.zoom() > 2) {
      cy.zoom({
        level: 2,
        renderedPosition: { x: cy.width() / 2, y: cy.height() / 2 },
      })
    }
    onViewportRef.current?.({ zoom: cy.zoom(), pan: { x: cy.pan().x, y: cy.pan().y } })
  }

  const runLayout = (
    animated = false,
    mode: 'breadthfirst' | 'cose' = layoutRef.current,
    fitAfter = true,
  ) => {
    const cy = cyRef.current
    if (!cy || cy.elements().length === 0) return
    const edges = cy.edges()
    const roots =
      edges.length > 0 ? [String(edges[0].data('source'))] : cy.nodes().map((node) => node.id())
    const layoutOptions =
      mode === 'cose'
        ? {
            name: 'cose' as const,
            animate: animated,
            animationDuration: 320,
            // Start from a randomized cloud so force-directed layouts do not
            // collapse into a tiny clump around a single point.
            randomize: true,
            nodeOverlap: 48,
            idealEdgeLength: 220,
            nodeRepulsion: 400000,
            // Weak gravity lets the components use the whole canvas instead of
            // pulling every node towards the centre.
            gravity: 0.05,
            componentSpacing: 160,
            numIter: 2500,
            initialTemp: 1200,
            coolingFactor: 0.985,
            minTemp: 1,
            nodeDimensionsIncludeLabels: true,
            padding: 28,
            fit: false,
          }
        : {
            name: 'breadthfirst' as const,
            directed: true,
            roots,
            padding: 24,
            spacingFactor: 1.5,
            animate: animated,
            animationDuration: 320,
            animationEasing: 'ease-out' as const,
            fit: false,
          }

    const layout = cy.layout(layoutOptions)
    layout.run()
    if (fitAfter) {
      if (animated) {
        layout.one('layoutstop', () => fitToView(cy))
      } else {
        fitToView(cy)
      }
    }
  }

  useEffect(() => {
    handlersRef.current = { onSelectNode, onSelectEdge, onActivateNode, onActivateEdge, onBackgroundTap }
  }, [onSelectNode, onSelectEdge, onActivateNode, onActivateEdge, onBackgroundTap])

  useEffect(() => {
    onReadyRef.current = onReady
  }, [onReady])

  useEffect(() => {
    onViewportRef.current = onViewportChange
  }, [onViewportChange])

  useEffect(() => {
    if (!containerRef.current) return

    // Stricter mode can recreate the cytoscape instance; the one-time zoom
    // defaults belong to that instance, not to the React component.
    defaultZoomAppliedRef.current = false
    zoomLockedRef.current = false

    const cy = cytoscape({
      container: containerRef.current,
      style: [
        ...nodeStyle(darkRef.current, accentColor),
        ...edgeStyle(darkRef.current, showEdgeLabels, accentColor),
      ],
      wheelSensitivity: 0.2,
      minZoom: 0.05,
      maxZoom: 4,
    })
    cyRef.current = cy

    if (manualZoom) cy.userZoomingEnabled(false)

    cy.on('tap', 'node', (event) => {
      handlersRef.current.onSelectNode?.(event.target.id())
    })
    cy.on('tap', 'edge', (event) => {
      handlersRef.current.onSelectEdge?.(event.target.id())
    })
    cy.on('dbltap', 'node', (event) => {
      handlersRef.current.onActivateNode?.(event.target.id())
    })
    cy.on('dbltap', 'edge', (event) => {
      handlersRef.current.onActivateEdge?.(event.target.id())
    })
    cy.on('tap', (event) => {
      if (event.target === cy) handlersRef.current.onBackgroundTap?.()
    })

    const emitViewport = () => {
      onViewportRef.current?.({
        zoom: cy.zoom(),
        pan: { x: cy.pan().x, y: cy.pan().y },
      })
    }
    cy.on('pan zoom resize', emitViewport)

    onReadyRef.current?.({
      setZoom: (level, renderedPosition) => {
        zoomLockedRef.current = true
        if (zoomAnimationRef.current != null) {
          cancelAnimationFrame(zoomAnimationRef.current)
          zoomAnimationRef.current = null
        }
        const start = cy.zoom()
        const target = Math.min(cy.maxZoom(), Math.max(cy.minZoom(), level))
        const point = renderedPosition ?? { x: cy.width() / 2, y: cy.height() / 2 }
        const duration = 180
        const startedAt = performance.now()
        const tick = (now: number) => {
          const progress = Math.min(1, (now - startedAt) / duration)
          const eased = 1 - Math.pow(1 - progress, 3)
          cy.zoom({
            level: start + (target - start) * eased,
            renderedPosition: point,
          })
          if (progress < 1) {
            zoomAnimationRef.current = requestAnimationFrame(tick)
          } else {
            zoomAnimationRef.current = null
          }
        }
        zoomAnimationRef.current = requestAnimationFrame(tick)
      },
      fit: () => fitToView(cy),
      relayout: () => {
        const cached = arrangedPositionsRef.current
        if (cached) {
          cy.batch(() => {
            cy.nodes().forEach((node) => {
              const position = cached.get(node.id())
              if (position) node.position(position)
            })
          })
          cy.center()
          return
        }
        // Arrange once, without changing the current zoom %.
        runLayout(false, layoutRef.current, false)
        cy.center()
        const positions = new Map<string, { x: number; y: number }>()
        cy.nodes().forEach((node) => {
          const position = node.position()
          positions.set(node.id(), { x: position.x, y: position.y })
        })
        arrangedPositionsRef.current = positions
      },
    })

    emitViewport()

    let fitTimer = 0
    const resizeObserver = new ResizeObserver(() => {
      cy.resize()
      // Debounce the fit so a width animation doesn't refit every frame.
      window.clearTimeout(fitTimer)
      fitTimer = window.setTimeout(() => {
        if (!zoomLockedRef.current && cy.width() > 0 && cy.height() > 0) fitToView(cy)
      }, 120)
    })
    resizeObserver.observe(containerRef.current)

    return () => {
      window.clearTimeout(fitTimer)
      resizeObserver.disconnect()
      cy.off('pan zoom resize', emitViewport)
      if (zoomAnimationRef.current != null) {
        cancelAnimationFrame(zoomAnimationRef.current)
        zoomAnimationRef.current = null
      }
      cy.destroy()
      cyRef.current = null
    }
    // showEdgeLabels is applied by the style effect below.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  useEffect(() => {
    cyRef.current?.style([
      ...nodeStyle(dark, accentColor),
      ...edgeStyle(dark, showEdgeLabels, accentColor),
    ])
  }, [dark, showEdgeLabels, accentColor])

  useEffect(() => {
    const cy = cyRef.current
    if (!cy) return

    const nodeElements = elements.nodes.map((node): ElementDefinition => ({
      group: 'nodes',
      data: node.data,
      classes: node.classes,
    }))
    const edgeElements = elements.edges.map((edge): ElementDefinition => ({
      group: 'edges',
      data: edge.data,
      classes: edge.classes,
    }))

    cy.elements().remove()
    cy.add([...nodeElements, ...edgeElements])

    arrangedPositionsRef.current = null
    runLayout()
    if (!defaultZoomAppliedRef.current && defaultZoom != null) {
      cy.zoom({
        level: Math.min(cy.maxZoom(), Math.max(cy.minZoom(), defaultZoom)),
        renderedPosition: { x: cy.width() / 2, y: cy.height() / 2 },
      })
      defaultZoomAppliedRef.current = true
      zoomLockedRef.current = true
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [elements, layout, fitPadding, defaultZoom])

  useEffect(() => {
    const cy = cyRef.current
    if (!cy) return
    const nodeIds = new Set(highlightedNodeIds ?? [])
    const edgeIds = new Set(highlightedEdgeIds ?? [])
    const dim = dimOthers && nodeIds.size + edgeIds.size > 0

    cy.batch(() => {
      cy.nodes().forEach((node) => {
        const active = nodeIds.has(node.id())
        node.toggleClass('highlighted', active)
        node.toggleClass('dimmed', dim && !active)
      })
      cy.edges().forEach((edge) => {
        const active = edgeIds.has(edge.id())
        edge.toggleClass('highlighted', active)
        edge.toggleClass('dimmed', dim && !active)
      })
    })
  }, [highlightedNodeIds, highlightedEdgeIds, dimOthers, elements])

  return <div ref={containerRef} className="graph-canvas" aria-label="Đồ thị quan hệ" />
}
