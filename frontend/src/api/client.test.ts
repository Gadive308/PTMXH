import { http, HttpResponse, delay } from 'msw'
import { describe, expect, it } from 'vitest'

import { getHealth } from '@/api/endpoints'
import { ApiError, request } from '@/api/client'
import { server } from '@/test/server'

describe('API client error handling', () => {
  it('returns parsed JSON on success', async () => {
    const health = await getHealth()
    expect(health.status).toBe('ready')
  })

  it('throws a 422 http ApiError with detail', async () => {
    server.use(
      http.get('*/api/health', () =>
        HttpResponse.json({ detail: [{ loc: ['query', 'q'], msg: 'field required', type: 'missing' }] }, { status: 422 }),
      ),
    )
    await expect(getHealth()).rejects.toMatchObject({ kind: 'http', status: 422 })
  })

  it('throws a 503 http ApiError', async () => {
    server.use(
      http.get('*/api/analytics', () => HttpResponse.json({ detail: 'Analytics results unavailable' }, { status: 503 })),
    )
    await expect(request('/api/analytics')).rejects.toMatchObject({ kind: 'http', status: 503 })
  })

  it('throws a network ApiError when the request fails', async () => {
    server.use(http.get('*/api/health', () => HttpResponse.error()))
    const error = await getHealth().catch((e) => e)
    expect(error).toBeInstanceOf(ApiError)
    expect(error.kind).toBe('network')
  })

  it('throws a timeout ApiError when the request exceeds its deadline', async () => {
    server.use(
      http.get('*/api/health', async () => {
        await delay(500)
        return HttpResponse.json({})
      }),
    )
    await expect(request('/api/health', { timeoutMs: 50 })).rejects.toMatchObject({
      kind: 'timeout',
    })
  })

  it('returns the degraded body when health responds 503', async () => {
    server.use(
      http.get('*/api/health', () =>
        HttpResponse.json(
          {
            status: 'degraded',
            neo4j: false,
            ollama_model_available: true,
            model: 'qwen3:4b-instruct',
            api_version: '1.0.0',
          },
          { status: 503 },
        ),
      ),
    )
    const health = await getHealth()
    expect(health.status).toBe('degraded')
    expect(health.neo4j).toBe(false)
  })
})
