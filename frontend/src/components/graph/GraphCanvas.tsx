import { useEffect, useEffectEvent, useRef } from 'react'
import cytoscape from 'cytoscape'
import type { Core } from 'cytoscape'
import { Plus, Minus, Scan } from 'lucide-react'
import type { GraphView, NeighborsResponse } from '../../api/client'

type Props = {
  graph: Pick<NeighborsResponse, 'nodes' | 'relationships'> &
    Partial<Pick<GraphView, 'paths' | 'uncertain_paths'>>
  theme: 'light' | 'dark'
  highlightedEdges: string[]
  onEdgeSelect: (id: string | null) => void
  onNodeSelect?: (id: string) => void
  selectedNode?: string
  relationshipType?: string
  centerId?: string
}

export function GraphCanvas({
  graph,
  theme,
  highlightedEdges,
  onEdgeSelect,
  onNodeSelect,
  selectedNode,
  relationshipType,
  centerId,
}: Props) {
  const container = useRef<HTMLDivElement>(null)
  const instance = useRef<Core | null>(null)
  const selectEdge = useEffectEvent(onEdgeSelect)
  const selectNode = useEffectEvent((id: string) => onNodeSelect?.(id))

  useEffect(() => {
    if (!container.current || !graph.nodes.length) return

    const dark = theme === 'dark'
    const primary = dark ? '#60A5FA' : '#3B82F6'
    const text = dark ? '#E5E7EB' : '#1F2937'
    const background = dark ? '#1B1E24' : '#FFFFFF'
    const uncertain = dark ? '#FBBF24' : '#B45309'

    const supportedIds = new Set(
      graph.paths?.flatMap((path) => path.relationships),
    )

    const uncertainIds = new Set(
      graph.uncertain_paths?.flatMap(
        (path) => path.relationships,
      ),
    )

    const ids = new Set(graph.nodes.map((node) => node.id))

    const cy = cytoscape({
      container: container.current,

      elements: [
        ...graph.nodes.map((node) => ({
          data: {
            id: node.id,
            label: node.name,
          },
          classes: node.labels.includes('Person')
            ? 'person'
            : 'organization',
        })),

        ...graph.relationships
          .filter((edge) =>
            ids.has(edge.source) && ids.has(edge.target),
          )
          .map((edge) => ({
            data: {
              id: edge.id,
              source: edge.source,
              target: edge.target,
              label: edge.type,
            },
            classes: uncertainIds.has(edge.id) &&
              !supportedIds.has(edge.id)
              ? 'uncertain'
              : '',
          })),
      ],

      style: [
        {
          selector: 'node',
          style: {
            label: 'data(label)',
            width: 30,
            height: 30,
            'font-size': 10,
            color: text,
            'text-wrap': 'wrap',
            'text-max-width': '120px',
            'text-valign': 'bottom',
            'text-margin-y': 6,
            'text-outline-color': background,
            'text-outline-width': 2,
            'background-color': primary,
          },
        },
        {
          selector: 'node.person',
          style: {
            'background-color': '#94A3B8',
            shape: 'ellipse',
          },
        },
        {
          selector: 'node.organization',
          style: {
            'background-color': primary,
            shape: 'round-rectangle',
          },
        },
        {
          selector: 'edge',
          style: {
            label: 'data(label)',
            width: 1.5,
            'curve-style': 'bezier',
            'line-color': '#64748B',
            'target-arrow-color': '#64748B',
            'target-arrow-shape': 'triangle',
            'font-size': 8,
            color: text,
            'text-background-color': background,
            'text-background-opacity': 1,
            'text-background-padding': '2px',
            'text-rotation': 'autorotate',
          },
        },
        {
          selector: 'edge.uncertain',
          style: {
            'line-style': 'dashed',
            'line-color': uncertain,
            'target-arrow-color': uncertain,
          },
        },
        {
          selector: 'edge.highlight',
          style: {
            width: 3,
            'line-color': primary,
            'target-arrow-color': primary,
          },
        },
        {
          selector: 'edge.uncertain.highlight',
          style: {
            width: 3,
            'line-color': uncertain,
            'target-arrow-color': uncertain,
          },
        },
        {
          selector: 'node:selected, node.focused',
          style: {
            'border-width': 3,
            'border-color': primary,
          },
        },
        {
          selector: 'edge:selected',
          style: { width: 4 },
        },
      ],

      layout: {
        name: 'cose',
        animate: false,
        padding: 40,
      },

      minZoom: 0.2,
      maxZoom: 4,
    })

    instance.current = cy

    cy.on('tap', 'edge', (event) => {
      selectEdge(event.target.id())
    })

    cy.on('tap', 'node', (event) => selectNode(event.target.id()))

    cy.on('tap', (event) => {
      if (event.target === cy) {
        selectEdge(null)
      }
    })

    const observer = new ResizeObserver(() => cy.resize())
    observer.observe(container.current)

    return () => {
      observer.disconnect()
      cy.destroy()
      instance.current = null
    }
  }, [graph, theme])

  useEffect(() => {
    const cy = instance.current
    if (!cy || !centerId) return
    cy.batch(() => {
      cy.elements().removeStyle('display')
      if (!relationshipType) return
      const matching = cy.edges().filter(edge => edge.data('label') === relationshipType)
      const visible = matching.union(matching.connectedNodes()).union(cy.getElementById(centerId))
      cy.elements().difference(visible).style('display', 'none')
    })
    cy.fit(cy.elements(':visible'), 40)
  }, [graph, theme, relationshipType, centerId])

  useEffect(() => {
    const cy = instance.current
    if (!cy || !centerId) return
    cy.nodes().removeClass('focused')
    if (selectedNode) cy.getElementById(selectedNode).addClass('focused')
  }, [graph, theme, selectedNode, centerId])

  useEffect(() => {
    const cy = instance.current

    if (!cy) return

    cy.edges().removeClass('highlight')

    for (const id of highlightedEdges) {
      cy.getElementById(id).addClass('highlight')
    }
  }, [graph, theme, highlightedEdges])

  if (!graph.nodes.length) {
    return (
      <div className="graph-empty">
        Không có đồ thị cho câu trả lời này.
      </div>
    )
  }

  return (
    <div className="graph-canvas-wrapper">
      <div ref={container} className="graph-canvas" />

      <div className="graph-toolbar">
        <button
          type="button"
          aria-label="Phóng to đồ thị"
          title="Phóng to"
          onClick={() => {
            const cy = instance.current
            if (cy) cy.zoom(cy.zoom() * 1.2)
          }}
        >
          <Plus size={16} />
        </button>

        <button
          type="button"
          aria-label="Thu nhỏ đồ thị"
          title="Thu nhỏ"
          onClick={() => {
            const cy = instance.current
            if (cy) cy.zoom(cy.zoom() / 1.2)
          }}
        >
          <Minus size={16} />
        </button>

        <button
          type="button"
          aria-label="Căn chỉnh đồ thị"
          title="Căn chỉnh"
          onClick={() => {
            const cy = instance.current
            if (cy) cy.fit(cy.elements(':visible'), 30)
          }}
        >
          <Scan size={16} />
        </button>
      </div>
    </div>
  )
}
