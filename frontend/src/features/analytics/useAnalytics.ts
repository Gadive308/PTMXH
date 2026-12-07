import { useCallback, useEffect, useState } from 'react'

import { isApiError } from '@/api/client'
import { getAnalytics, getAnalyticsNodes } from '@/api/endpoints'
import type { AnalyticsResponse, NodeAnalyticsResponse } from '@/api/types'

export interface AnalyticsState {
  phase: 'loading' | 'ready' | 'error'
  summary: AnalyticsResponse | null
  nodes: NodeAnalyticsResponse | null
  error: string
  snapshotMismatch: boolean
  refresh: () => void
}

export function useAnalytics(): AnalyticsState {
  const [phase, setPhase] = useState<AnalyticsState['phase']>('loading')
  const [summary, setSummary] = useState<AnalyticsResponse | null>(null)
  const [nodes, setNodes] = useState<NodeAnalyticsResponse | null>(null)
  const [error, setError] = useState('')

  const load = useCallback(async () => {
    setPhase('loading')
    setError('')
    try {
      const [summaryResult, nodesResult] = await Promise.all([getAnalytics(), getAnalyticsNodes()])
      setSummary(summaryResult)
      setNodes(nodesResult)
      setPhase('ready')
    } catch (err) {
      setError(isApiError(err) ? err.message : 'Không tải được dữ liệu phân tích.')
      setPhase('error')
    }
  }, [])

  useEffect(() => {
    void load()
  }, [load])

  const snapshotMismatch =
    !!summary && !!nodes && summary.snapshot !== nodes.snapshot

  return { phase, summary, nodes, error, snapshotMismatch, refresh: load }
}
