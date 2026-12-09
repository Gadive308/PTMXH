const numberFormatter = new Intl.NumberFormat('vi-VN')

const percentFormatter = new Intl.NumberFormat('vi-VN', {
  style: 'percent',
  maximumFractionDigits: 1,
})

const decimalFormatter = new Intl.NumberFormat('vi-VN', {
  maximumFractionDigits: 4,
})

export function formatInt(value: number): string {
  return numberFormatter.format(value)
}

export function formatDecimal(value: number): string {
  return decimalFormatter.format(value)
}

export function formatPercent(value: number): string {
  return percentFormatter.format(value)
}

/** Short, stable display of a snapshot hash (first 12 characters). */
export function shortHash(hash: string): string {
  return hash.length > 12 ? `${hash.slice(0, 12)}…` : hash
}

export function formatTimestamp(iso: string): string {
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) return iso
  return new Intl.DateTimeFormat('vi-VN', {
    dateStyle: 'medium',
    timeStyle: 'medium',
  }).format(date)
}

export function formatDuration(ms: number): string {
  if (ms < 1000) return `${Math.round(ms)} ms`
  const seconds = ms / 1000
  if (seconds < 60) return `${seconds.toFixed(1)} s`
  const minutes = Math.floor(seconds / 60)
  const rest = Math.round(seconds % 60)
  return `${minutes} phút ${rest} giây`
}

export function formatPagerank(value: number): string {
  return value.toExponential(2)
}
