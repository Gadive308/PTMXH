import { CHAT_TIMEOUT_MS, isApiError, request } from './client'
import type {
  AnalyticsResponse,
  ChatRequest,
  ChatResponse,
  EntitySearchResponse,
  GraphEvidenceResponse,
  HealthResponse,
  NeighborsResponse,
  NodeAnalyticsResponse,
  NodePortraitResponse,
  PortraitOverviewResponse,
  ResetResponse,
  SessionRequest,
} from './types'

export async function getHealth(signal?: AbortSignal): Promise<HealthResponse> {
  try {
    return await request<HealthResponse>('/api/health', { signal })
  } catch (error) {
    // The backend answers HTTP 503 with a valid HealthResponse body when
    // Neo4j or Ollama is unavailable (status "degraded"). Surface that body
    // instead of treating it as a generic HTTP error.
    if (isApiError(error) && error.status === 503 && error.detail) {
      return error.detail as HealthResponse
    }
    throw error
  }
}

export function postChat(payload: ChatRequest, signal?: AbortSignal): Promise<ChatResponse> {
  return request<ChatResponse>('/api/chat', {
    method: 'POST',
    body: payload,
    timeoutMs: CHAT_TIMEOUT_MS,
    signal,
  })
}

export function postResetSession(payload: SessionRequest, signal?: AbortSignal): Promise<ResetResponse> {
  return request<ResetResponse>('/api/session/reset', { method: 'POST', body: payload, signal })
}

export function getAnalytics(signal?: AbortSignal): Promise<AnalyticsResponse> {
  return request<AnalyticsResponse>('/api/analytics', { signal })
}

export function getAnalyticsNodes(signal?: AbortSignal): Promise<NodeAnalyticsResponse> {
  return request<NodeAnalyticsResponse>('/api/analytics/nodes', { signal })
}

export function searchEntities(
  q: string,
  limit = 20,
  signal?: AbortSignal,
): Promise<EntitySearchResponse> {
  const params = new URLSearchParams({ q, limit: String(limit) })
  return request<EntitySearchResponse>(`/api/entities/search?${params}`, { signal })
}

export function getNeighbors(
  entityId: string,
  limit = 30,
  relationshipType?: string | null,
  signal?: AbortSignal,
): Promise<NeighborsResponse> {
  const params = new URLSearchParams({ entity_id: entityId, limit: String(limit) })
  if (relationshipType) params.set('relationship_type', relationshipType)
  return request<NeighborsResponse>(`/api/graph/neighbors?${params}`, { signal })
}

export function getEvidence(
  relationshipId: string,
  limit = 12,
  signal?: AbortSignal,
): Promise<GraphEvidenceResponse> {
  const params = new URLSearchParams({ relationship_id: relationshipId, limit: String(limit) })
  return request<GraphEvidenceResponse>(`/api/graph/evidence?${params}`, { signal })
}

export function getPortrait(
  entityId: string,
  opts: { relationshipLimit?: number; hops?: number } = {},
  signal?: AbortSignal,
): Promise<NodePortraitResponse> {
  const params = new URLSearchParams({ entity_id: entityId })
  if (opts.relationshipLimit) params.set('relationship_limit', String(opts.relationshipLimit))
  if (opts.hops) params.set('hops', String(opts.hops))
  return request<NodePortraitResponse>(`/api/graph/portrait?${params}`, {
    timeoutMs: 30000,
    signal,
  })
}

export function getPortraitOverview(
  entityId: string,
  signal?: AbortSignal,
): Promise<PortraitOverviewResponse> {
  const params = new URLSearchParams({ entity_id: entityId })
  return request<PortraitOverviewResponse>(`/api/graph/portrait/overview?${params}`, {
    timeoutMs: 180000,
    signal,
  })
}
