import { PanelLeftOpen } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Outlet } from 'react-router-dom'

import { useMediaQuery } from '@/lib/useMediaQuery'
import {
  AppSidebar,
  SIDEBAR_MAX_WIDTH,
  SIDEBAR_MIN_WIDTH,
  SIDEBAR_WIDTH,
} from './AppSidebar'

const WIDTH_KEY = 'vnbizgraph.sidebarWidth'

function loadWidth(): number {
  try {
    const raw = Number(window.localStorage.getItem(WIDTH_KEY))
    if (Number.isFinite(raw) && raw >= SIDEBAR_MIN_WIDTH) {
      return Math.min(raw, SIDEBAR_MAX_WIDTH)
    }
  } catch {
    // ignore storage access errors
  }
  return SIDEBAR_WIDTH
}

export function AppShell() {
  const isDesktop = useMediaQuery('(min-width: 1024px)')
  const [collapsed, setCollapsed] = useState(false)
  const [mobileOpen, setMobileOpen] = useState(false)
  const [sidebarWidth, setSidebarWidth] = useState(loadWidth)
  const [mobileWidth, setMobileWidth] = useState(() =>
    Math.min(window.innerWidth * 0.88, 360),
  )

  useEffect(() => {
    const onResize = () => setMobileWidth(Math.min(window.innerWidth * 0.88, 360))
    window.addEventListener('resize', onResize)
    return () => window.removeEventListener('resize', onResize)
  }, [])

  useEffect(() => {
    if (isDesktop) setMobileOpen(false)
  }, [isDesktop])

  const handleResize = (width: number) => {
    setSidebarWidth(width)
    try {
      window.localStorage.setItem(WIDTH_KEY, String(width))
    } catch {
      // ignore storage access errors
    }
  }

  return (
    <div className="relative flex h-full w-full overflow-hidden">
      {isDesktop ? (
        <AppSidebar
          collapsed={collapsed}
          width={sidebarWidth}
          onResize={handleResize}
          onToggle={() => setCollapsed((value) => !value)}
        />
      ) : (
        <AppSidebar
          mobile
          open={mobileOpen}
          width={mobileWidth}
          collapsed={false}
          onResize={() => {}}
          onToggle={() => {}}
          onClose={() => setMobileOpen(false)}
        />
      )}

      {!isDesktop && mobileOpen ? (
        <div
          className="fixed inset-0 z-30 bg-black/40"
          onClick={() => setMobileOpen(false)}
          aria-hidden="true"
        />
      ) : null}

      <main className="relative flex min-w-0 flex-1 flex-col overflow-hidden">
        {!isDesktop ? (
          <div className="flex h-12 shrink-0 items-center gap-2 border-b border-slate-200 bg-[var(--surface)] px-2 dark:border-slate-800">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              aria-label="Mở menu"
              title="Mở menu"
              className="flex h-8 w-8 items-center justify-center rounded-lg text-slate-600 hover:bg-[var(--accent-soft)] dark:text-slate-300"
            >
              <PanelLeftOpen className="h-4 w-4" />
            </button>
            <span className="truncate text-sm font-bold text-slate-900 dark:text-slate-100">
              VN BizGraph
            </span>
          </div>
        ) : null}

        <div className="min-h-0 flex-1 overflow-hidden">
          <Outlet />
        </div>
      </main>
    </div>
  )
}
