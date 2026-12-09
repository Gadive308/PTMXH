import { useCallback, useState } from 'react'

import { isApiError } from '@/api/client'
import { getNeighbors, searchEntities } from '@/api/endpoints'
import type { EntitySearchResponse, NeighborsResponse } from '@/api/types'
import { mergeElements, neighborsToElements } from '@/lib/graph'
import type { GraphElements } from '@/lib/graph'

export interface ExplorerState {
  // Search
  results: EntitySearchResponse | null
  searching: boolean
  searchError: string
  search: (query: string, limit?: number) => Promise<void>

  // Graph
  elements: GraphElements
  centerId: string | null
  limit: number
  filter: string | null
  availableTypes: string[]
  hasMoreByNode: Record<string, boolean>
  loadingCenter: boolean
  graphError: string
  selectedEdgeId: string | null
  selectedNodeId: string | null
  openEntity: (entityId: string) => Promise<void>
  expandNode: (nodeId: string) => Promise<void>
  selectEdge: (edgeId: string | null) => void
  selectNode: (nodeId: string | null) => void
  setLimit: (limit: number) => void
  setFilter: (filter: string | null) => void
}

const EMPTY: GraphElements = {
  nodes: [],
  edges: [],
  supportedEdgeIds: new Set(),
  uncertainEdgeIds: new Set(),
  nodeIds: new Set(),
}

export function useExplorer(): ExplorerState {
  const [results, setResults] = useState<EntitySearchResponse | null>(null)
  const [searching, setSearching] = useState(false)
  const [searchError, setSearchError] = useState('')

  const [elements, setElements] = useState<GraphElements>(EMPTY)
  const [centerId, setCenterId] = useState<string | null>(null)
  const [limit, setLimitState] = useState(30)
  const [filter, setFilterState] = useState<string | null>(null)
  const [availableTypes, setAvailableTypes] = useState<string[]>([])
  const [hasMoreByNode, setHasMoreByNode] = useState<Record<string, boolean>>({})
  const [loadedNodes, setLoadedNodes] = useState<Set<string>>(new Set())
  const [loadingCenter, setLoadingCenter] = useState(false)
  const [graphError, setGraphError] = useState('')
  const [selectedEdgeId, setSelectedEdgeId] = useState<string | null>(null)
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null)

  const search = useCallback(async (query: string, searchLimit = 20) => {
    const trimmed = query.trim()
    if (!trimmed) {
      setResults(null)
      setSearchError('')
      return
    }
    setSearching(true)
    setSearchError('')
    try {
      const response = await searchEntities(trimmed, searchLimit)
      setResults(response)
    } catch (error) {
      setSearchError(isApiError(error) ? error.message : 'Không tìm kiếm được.')
    } finally {
      setSearching(false)
    }
  }, [])

  /** Fetch the 1-hop neighborhood of a node and record the available relationship types. */
  const fetchNeighbors = useCallback(
    async (entityId: string, effectiveLimit: number, effectiveFilter: string | null) => {
      const response = await getNeighbors(entityId, effectiveLimit, effectiveFilter)
      const next = neighborsToElements(response)
      if (!effectiveFilter) {
        setAvailableTypes(Array.from(new Set(next.edges.map((edge) => edge.data.label))).sort())
      }
      return { response, elements: next }
    },
    [],
  )

  const loadCenter = useCallback(
    async (entityId: string, effectiveLimit: number, effectiveFilter: string | null) => {
      setLoadingCenter(true)
      setGraphError('')
      setSelectedEdgeId(null)
      setSelectedNodeId(null)
      try {
        const { elements: next, response } = await fetchNeighbors(entityId, effectiveLimit, effectiveFilter)
        setElements(next)
        setCenterId(entityId)
        setHasMoreByNode({ [entityId]: response.has_more })
        setLoadedNodes(new Set([entityId]))
      } catch (error) {
        setGraphError(isApiError(error) ? error.message : 'Không tải được đồ thị.')
      } finally {
        setLoadingCenter(false)
      }
    },
    [fetchNeighbors],
  )

  const openEntity = useCallback(
    async (entityId: string) => {
      await loadCenter(entityId, limit, filter)
    },
    [loadCenter, limit, filter],
  )

  const expandNode = useCallback(
    async (nodeId: string) => {
      if (loadedNodes.has(nodeId)) return
      try {
        const response = await getNeighbors(nodeId, limit, filter)
        const extra = neighborsToElements(response)
        setElements((prev) => mergeElements(prev, extra))
        setHasMoreByNode((prev) => ({ ...prev, [nodeId]: response.has_more }))
        setLoadedNodes((prev) => new Set(prev).add(nodeId))
      } catch {
        // Expansion failure is non-fatal; keep the current graph.
      }
    },
    [loadedNodes, limit, filter],
  )

  const setLimit = useCallback(
    (value: number) => {
      setLimitState(value)
      if (centerId) void loadCenter(centerId, value, filter)
    },
    [centerId, loadCenter, filter],
  )

  const setFilter = useCallback(
    (value: string | null) => {
      setFilterState(value)
      if (centerId) void loadCenter(centerId, limit, value)
    },
    [centerId, loadCenter, limit],
  )

  const selectEdge = useCallback((edgeId: string | null) => {
    setSelectedEdgeId(edgeId)
    setSelectedNodeId(null)
  }, [])

  const selectNode = useCallback((nodeId: string | null) => {
    setSelectedNodeId(nodeId)
    setSelectedEdgeId(null)
  }, [])

  return {
    results,
    searching,
    searchError,
    search,
    elements,
    centerId,
    limit,
    filter,
    availableTypes,
    hasMoreByNode,
    loadingCenter,
    graphError,
    selectedEdgeId,
    selectedNodeId,
    openEntity,
    expandNode,
    selectEdge,
    selectNode,
    setLimit,
    setFilter,
  }
}

// Re-export the neighbor type so consumers can type helpers without a new import.
export type { NeighborsResponse }
