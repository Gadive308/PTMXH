// @vitest-environment jsdom
import { act, cleanup, renderHook } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import { useExplorerRequest } from '../src/features/explorer/useExplorerRequest'

afterEach(cleanup)

it('ignores an older completion even when its loader does not honor cancellation', async () => {
  const { result } = renderHook(useExplorerRequest)
  const old = Promise.withResolvers<string>()
  const current = Promise.withResolvers<string>()
  const accept = vi.fn()
  let signal!: AbortSignal
  act(() => {
    void result.current.run(s => { signal = s; return old.promise }, accept)
    void result.current.run(() => current.promise, accept)
  })
  await act(async () => old.resolve('older'))
  expect(signal.aborted).toBe(true)
  expect(result.current.pending).toBe(true)
  expect(accept).not.toHaveBeenCalled()
  await act(async () => current.resolve('current'))
  expect(accept).toHaveBeenCalledExactlyOnceWith('current')
  expect(result.current.pending).toBe(false)
})

it('reports a failure, clears it on retry, and ignores failures after reset', async () => {
  const { result } = renderHook(useExplorerRequest)
  const accept = vi.fn()
  await act(() => result.current.run(() => Promise.reject(new Error('offline')), accept))
  expect(result.current.error).toBe('offline')
  const pending = Promise.withResolvers<void>()
  act(() => {
    void result.current.run(() => pending.promise, accept)
    result.current.clear()
  })
  await act(async () => pending.reject(new Error('late failure')))
  expect(result.current).toMatchObject({ error: '', pending: false })
  expect(accept).not.toHaveBeenCalled()
})

it('cancels in-flight work when leaving the page', async () => {
  const { result, unmount } = renderHook(useExplorerRequest)
  const pending = Promise.withResolvers<void>()
  const accept = vi.fn()
  let signal!: AbortSignal
  act(() => { void result.current.run(s => { signal = s; return pending.promise }, accept) })
  unmount()
  expect(signal.aborted).toBe(true)
  pending.resolve()
  await pending.promise
  expect(accept).not.toHaveBeenCalled()
})

