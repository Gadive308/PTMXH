import {
  useEffect,
  useState,
  useSyncExternalStore,
} from 'react'

export type ThemePreference = 'light' | 'dark' | 'system'

const STORAGE_KEY = 'vnbizgraph.theme'
const MEDIA_QUERY = '(prefers-color-scheme: dark)'

function readPreference(): ThemePreference {
  try {
    const saved = localStorage.getItem(STORAGE_KEY)

    if (saved === 'light' || saved === 'dark' || saved === 'system') {
      return saved
    }
  } catch {
    // Storage may be unavailable.
  }

  return 'light'
}

function subscribe(callback: () => void) {
  const media = window.matchMedia(MEDIA_QUERY)

  media.addEventListener('change', callback)

  return () => {
    media.removeEventListener('change', callback)
  }
}

function getSystemTheme() {
  return window.matchMedia(MEDIA_QUERY).matches
}

export function useTheme() {
  const [preference, setPreference] = useState(readPreference)

  const systemDark = useSyncExternalStore(
    subscribe,
    getSystemTheme,
    () => false,
  )

  const resolvedTheme =
    preference === 'system'
      ? systemDark ? 'dark' : 'light'
      : preference

  useEffect(() => {
    document.documentElement.dataset.theme = resolvedTheme

    try {
      localStorage.setItem(STORAGE_KEY, preference)
    } catch {
      // Theme still works without persistent storage.
    }
  }, [preference, resolvedTheme])

  return {
    preference,
    setPreference,
    resolvedTheme,
  }
}