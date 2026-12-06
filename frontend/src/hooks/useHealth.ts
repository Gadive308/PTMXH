import { useEffect, useState } from 'react'
import { API_BASE_URL } from '../api/config'

type HealthState = {
  status: 'checking' | 'ready' | 'degraded' | 'offline'
  model: string | null
}

export function useHealth() {
  const [health, setHealth] = useState<HealthState>({
    status: 'checking',
    model: null,
  })

  useEffect(() => {
    let active = true
    let timer: number | undefined
    let controller: AbortController | undefined

    async function check() {
      controller = new AbortController()

      const timeout = window.setTimeout(
        () => controller?.abort(),
        4000,
      )

      try {
        const response = await fetch(
          `${API_BASE_URL}/api/health`,
          { signal: controller.signal },
        )

        if (!response.ok && response.status !== 503) {
          throw new Error(`HTTP ${response.status}`)
        }

        const data = await response.json()

        if (
          data.status !== 'ready' &&
          data.status !== 'degraded'
        ) {
          throw new Error('Invalid health response')
        }

        if (active) {
          setHealth({
            status: response.ok && data.status === 'ready'
              ? 'ready'
              : 'degraded',
            model: typeof data.model === 'string'
              ? data.model
              : null,
          })
        }
      } catch {
        if (active) {
          setHealth({
            status: 'offline',
            model: null,
          })
        }
      } finally {
        window.clearTimeout(timeout)

        if (active) {
          timer = window.setTimeout(check, 15000)
        }
      }
    }

    void check()

    return () => {
      active = false
      controller?.abort()
      window.clearTimeout(timer)
    }
  }, [])

  return health
}