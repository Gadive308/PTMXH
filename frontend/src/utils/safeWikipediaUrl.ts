export function safeWikipediaUrl(value?: string | null) {
  if (!value) return null

  try {
    const url = new URL(value)

    return url.protocol === 'https:' &&
      url.hostname.endsWith('.wikipedia.org')
      ? url.href
      : null
  } catch {
    return null
  }
}
