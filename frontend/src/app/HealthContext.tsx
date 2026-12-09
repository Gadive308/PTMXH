import { createContext, useCallback, useContext, useEffect, useState } from 'react'

import { getHealth } from '@/api/endpoints'
import type { HealthResponse } from '@/api/types'

interface HealthState {
  phase: 'loading' | 'ready' | 'degraded' | 'offline'
  data: HealthResponse | null
  lastCheckedAt: number | null
  refresh: () => void
}

const HealthContext = createContext<HealthState | null>(null)

const POLL_INTERVAL_MS = 60_000

export function HealthProvider({ children }: { children: React.ReactNode }) {
  const [phase, setPhase] = useState<HealthState['phase']>('loading')
  const [data, setData] = useState<HealthResponse | null>(null)
  const [lastCheckedAt, setLastCheckedAt] = useState<number | null>(null)

  const refresh = useCallback(async () => {
    try {
      const health = await getHealth()
      setData(health)
      setPhase(health.status === 'ready' ? 'ready' : 'degraded')
    } catch {
      setPhase('offline')
    } finally {
      setLastCheckedAt(Date.now())
    }
  }, [])

  useEffect(() => {
    void refresh()
    const timer = window.setInterval(() => void refresh(), POLL_INTERVAL_MS)
    return () => window.clearInterval(timer)
  }, [refresh])

  return (
    <HealthContext.Provider value={{ phase, data, lastCheckedAt, refresh }}>
      {children}
    </HealthContext.Provider>
  )
}

export function useHealth(): HealthState {
  const context = useContext(HealthContext)
  if (!context) throw new Error('useHealth must be used within a HealthProvider')
  return context
}
