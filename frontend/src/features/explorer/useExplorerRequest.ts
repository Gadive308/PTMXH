import { useCallback, useEffect, useRef, useState } from 'react'

export function useExplorerRequest() {
  const active = useRef<AbortController | null>(null)
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => () => active.current?.abort(), [])

  const clear = useCallback(() => {
    active.current?.abort()
    active.current = null
    setPending(false)
    setError('')
  }, [])

  async function run<T>(load: (signal: AbortSignal) => Promise<T>, accept: (data: T) => void) {
    active.current?.abort()
    const controller = new AbortController()
    active.current = controller
    setPending(true)
    setError('')
    try {
      const data = await load(controller.signal)
      if (!controller.signal.aborted) accept(data)
    } catch (cause) {
      if (!controller.signal.aborted) {
        setError(cause instanceof Error ? cause.message : 'Yêu cầu thất bại.')
      }
    } finally {
      if (!controller.signal.aborted) setPending(false)
    }
  }

  return { run, clear, pending, error }
}

