import type { ValidationError } from './types'

/**
 * Error kinds used by the UI to choose a message and recovery action.
 * - network: the backend could not be reached (offline / refused).
 * - timeout: the request exceeded its configured deadline.
 * - http: the backend answered with a non-2xx status (404, 409, 422, 500, 503).
 * - parse: the backend answered 2xx but the body was not valid JSON.
 */
export type ApiErrorKind = 'network' | 'timeout' | 'http' | 'parse'

export class ApiError extends Error {
  readonly kind: ApiErrorKind
  readonly status: number | undefined
  readonly detail: unknown

  constructor(kind: ApiErrorKind, message: string, status?: number, detail?: unknown) {
    super(message)
    this.name = 'ApiError'
    this.kind = kind
    this.status = status
    this.detail = detail
  }
}

export function isApiError(error: unknown): error is ApiError {
  return error instanceof ApiError
}

const FALLBACK_TIMEOUT_MS = 20_000

function envNumber(name: string, fallback: number): number {
  const raw = import.meta.env[name]
  const parsed = raw ? Number(raw) : Number.NaN
  return Number.isFinite(parsed) && parsed > 0 ? parsed : fallback
}

export const CHAT_TIMEOUT_MS = envNumber('VITE_CHAT_TIMEOUT_MS', 180_000)
export const DEFAULT_TIMEOUT_MS = envNumber('VITE_DEFAULT_TIMEOUT_MS', FALLBACK_TIMEOUT_MS)

function baseUrl(): string {
  return (import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8000').replace(/\/+$/, '')
}

export interface RequestOptions {
  method?: 'GET' | 'POST'
  body?: unknown
  /** Overrides the default request timeout. */
  timeoutMs?: number
  /** External signal used to cancel the request (component unmount, etc.). */
  signal?: AbortSignal
}

function timeoutSignal(
  timeoutMs: number,
  external?: AbortSignal,
): { signal: AbortSignal; clear: () => void; timedOut: () => boolean } {
  const controller = new AbortController()
  let didTimeout = false
  const timer = window.setTimeout(() => {
    didTimeout = true
    controller.abort()
  }, timeoutMs)

  const onExternalAbort = () => controller.abort()
  if (external) {
    if (external.aborted) controller.abort()
    else external.addEventListener('abort', onExternalAbort, { once: true })
  }

  return {
    signal: controller.signal,
    clear: () => {
      window.clearTimeout(timer)
      if (external) external.removeEventListener('abort', onExternalAbort)
    },
    timedOut: () => didTimeout,
  }
}

/**
 * Low-level JSON request. Returns the parsed body on 2xx, otherwise throws ApiError.
 */
export async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = 'GET', body, timeoutMs = DEFAULT_TIMEOUT_MS, signal } = options
  const url = `${baseUrl()}${path}`

  const { signal: combined, clear, timedOut } = timeoutSignal(timeoutMs, signal)

  let response: Response
  try {
    response = await fetch(url, {
      method,
      signal: combined,
      headers: body !== undefined ? { 'Content-Type': 'application/json' } : undefined,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    })
  } catch (error) {
    clear()
    if (timedOut()) {
      throw new ApiError('timeout', `Yêu cầu tới ${path} đã quá thời gian chờ.`)
    }
    if (signal?.aborted) {
      throw new ApiError('network', 'Yêu cầu đã bị hủy.')
    }
    if (error instanceof DOMException && error.name === 'AbortError') {
      throw new ApiError('timeout', `Yêu cầu tới ${path} đã quá thời gian chờ.`)
    }
    throw new ApiError('network', 'Không kết nối được backend. Hãy kiểm tra backend đang chạy.')
  }
  clear()

  if (!response.ok) {
    let detail: unknown
    try {
      detail = await response.json()
    } catch {
      detail = undefined
    }
    throw new ApiError('http', httpMessage(response.status, path), response.status, detail)
  }

  try {
    return (await response.json()) as T
  } catch {
    throw new ApiError('parse', 'Backend trả về dữ liệu không hợp lệ.')
  }
}

function httpMessage(status: number, path: string): string {
  switch (status) {
    case 404:
      return 'Không tìm thấy tài nguyên yêu cầu.'
    case 409:
      return 'Mã định danh không duy nhất (ambiguous).'
    case 422:
      return 'Dữ liệu gửi đi không hợp lệ.'
    case 500:
      return 'Backend gặp lỗi khi xử lý yêu cầu.'
    case 503:
      return 'Backend chưa sẵn sàng (dịch vụ hoặc dữ liệu không khả dụng).'
    default:
      return `Yêu cầu ${path} thất bại (HTTP ${status}).`
  }
}

/** Render FastAPI 422 validation detail into a single readable message. */
export function formatValidationErrors(detail: unknown): string {
  if (Array.isArray(detail)) {
    const messages = detail
      .map((item) => {
        const entry = item as Partial<ValidationError>
        const loc = Array.isArray(entry.loc) ? entry.loc.filter((x) => typeof x === 'string').join('.') : ''
        return entry.msg ? (loc ? `${loc}: ${entry.msg}` : entry.msg) : ''
      })
      .filter(Boolean)
    if (messages.length > 0) return messages.join('; ')
  }
  return 'Dữ liệu gửi đi không hợp lệ.'
}
