import { http, HttpResponse } from 'msw'
import { setupServer } from 'msw/node'

import {
  analyticsFixture,
  chatBhd,
  entitySearchBhd,
  evidenceBhd,
  healthReady,
  neighborsBhd,
  nodeAnalyticsFixture,
} from './fixtures'

export const handlers = [
  http.get('*/api/health', () => HttpResponse.json(healthReady)),
  http.post('*/api/chat', async ({ request }) => {
    const body = (await request.json()) as { question?: string }
    if (body.question === 'TRIGGER_500') {
      return HttpResponse.json({ detail: 'Chatbot processing failed' }, { status: 500 })
    }
    return HttpResponse.json(chatBhd)
  }),
  http.post('*/api/session/reset', async ({ request }) => {
    const body = (await request.json()) as { session_id?: string }
    return HttpResponse.json({ status: 'success', session_id: body.session_id ?? '' })
  }),
  http.get('*/api/analytics', () => HttpResponse.json(analyticsFixture)),
  http.get('*/api/analytics/nodes', () => HttpResponse.json(nodeAnalyticsFixture)),
  http.get('*/api/entities/search', () => HttpResponse.json(entitySearchBhd)),
  http.get('*/api/graph/neighbors', () => HttpResponse.json(neighborsBhd)),
  http.get('*/api/graph/evidence', () => HttpResponse.json(evidenceBhd)),
]

export const server = setupServer(...handlers)
