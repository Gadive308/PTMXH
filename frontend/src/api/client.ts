import type { components } from '../types/api.generated'
import { API_BASE_URL } from './config'

type Schemas = components['schemas']

export type ChatResponse = Schemas['ChatResponse']
export type GraphView = Schemas['GraphView']
export type NodeRecord = Schemas['NodeRecord']
export type EdgeRecord = Schemas['EdgeRecord']
export type EvidenceItem = Schemas['EvidenceItem']

export type AnalyticsResponse = Schemas['AnalyticsResponse']
export type NodeAnalyticsResponse = Schemas['NodeAnalyticsResponse']
export type NeighborsResponse = Schemas['NeighborsResponse']
export type EntitySearchResponse = Schemas['EntitySearchResponse']
export type GraphEvidenceResponse = Schemas['GraphEvidenceResponse']

export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

async function request<T>(
  path: string,
  options: RequestInit = {},
  timeout = 30000,
): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers: {
      Accept: 'application/json',
      ...(options.body
        ? { 'Content-Type': 'application/json' }
        : {}),
      ...options.headers,
    },
    signal: options.signal ?? AbortSignal.timeout(timeout),
  })

  if (!response.ok) {
    const data = await response.json().catch(() => null)

    const detail = typeof data?.detail === 'string'
      ? data.detail
      : `HTTP ${response.status}`

    throw new ApiError(response.status, detail)
  }

  return await response.json() as T
}

export const api = {
  health: () =>
    request<Schemas['HealthResponse']>('/api/health'),

  chat: (sessionId: string, question: string) =>
    request<ChatResponse>(
      '/api/chat',
      {
        method: 'POST',
        body: JSON.stringify({
          session_id: sessionId,
          question,
        }),
      },
      300000,
    ),

  reset: (sessionId: string) =>
    request<Schemas['ResetResponse']>('/api/session/reset', {
      method: 'POST',
      body: JSON.stringify({ session_id: sessionId }),
    }),

  analytics: () =>
    request<AnalyticsResponse>('/api/analytics'),

  nodeAnalytics: () =>
    request<NodeAnalyticsResponse>('/api/analytics/nodes'),

  search: (query: string, limit = 20, signal?: AbortSignal) => {
    const params = new URLSearchParams({
      q: query,
      limit: String(limit),
    })

    return request<EntitySearchResponse>(
      `/api/entities/search?${params}`,
      { signal: boundedSignal(signal) },
    )
  },

  neighbors: (
    entityId: string,
    limit = 30,
    relationshipType?: string,
    signal?: AbortSignal,
  ) => {
    const params = new URLSearchParams({
      entity_id: entityId,
      limit: String(limit),
    })

    if (relationshipType) {
      params.set('relationship_type', relationshipType)
    }

    return request<NeighborsResponse>(
      `/api/graph/neighbors?${params}`,
      { signal: boundedSignal(signal) },
    )
  },

  evidence: (relationshipId: string, limit = 12, signal?: AbortSignal) => {
    const params = new URLSearchParams({
      relationship_id: relationshipId,
      limit: String(limit),
    })

    return request<GraphEvidenceResponse>(
      `/api/graph/evidence?${params}`,
      { signal: boundedSignal(signal) },
    )
  },
}

function boundedSignal(signal?: AbortSignal) {
  return signal && AbortSignal.any([signal, AbortSignal.timeout(30000)])
}
