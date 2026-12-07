/**
 * A URL is safe to link only when it uses an allowlisted protocol.
 * Backend provenance URLs come from Wikipedia; we still validate before rendering.
 */
export function isSafeUrl(value: string | null | undefined): value is string {
  if (!value) return false
  try {
    const url = new URL(value)
    return url.protocol === 'http:' || url.protocol === 'https:'
  } catch {
    return false
  }
}

/** Render a link as text if the value is unsafe, so we never create a dangerous anchor. */
export function safeHref(value: string | null | undefined): string | undefined {
  return isSafeUrl(value) ? value : undefined
}
