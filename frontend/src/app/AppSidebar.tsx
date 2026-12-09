import { AnimatePresence, motion } from 'framer-motion'
import { BarChart3, ChevronLeft, ChevronRight, MessageSquareText, Network, X } from 'lucide-react'
import { useState } from 'react'
import { NavLink, useLocation } from 'react-router-dom'

import { SidebarFooter } from './SidebarFooter'
import { AnalyticsSidebar } from './sidebar/AnalyticsSidebar'
import { ChatSidebar } from './sidebar/ChatSidebar'
import { ExplorerSidebar } from './sidebar/ExplorerSidebar'

export const SIDEBAR_WIDTH = 360
export const SIDEBAR_COLLAPSED_WIDTH = 54
export const SIDEBAR_MIN_WIDTH = 270
export const SIDEBAR_MAX_WIDTH = 540

const MODES = [
  { to: '/chat', label: 'Chatbot', icon: MessageSquareText },
  { to: '/analytics', label: 'Analytics', icon: BarChart3 },
  { to: '/explorer', label: 'Graph', icon: Network },
]

const widthTween = { duration: 0.22, ease: [0.25, 0.1, 0.25, 1] as const }
const contentFade = { duration: 0.15, ease: 'easeOut' as const }

function SidebarContent({ pathname, onNavigate }: { pathname: string; onNavigate?: () => void }) {
  if (pathname.startsWith('/chat')) return <ChatSidebar onNavigate={onNavigate} />
  if (pathname.startsWith('/analytics')) return <AnalyticsSidebar onNavigate={onNavigate} />
  if (pathname.startsWith('/explorer')) return <ExplorerSidebar onNavigate={onNavigate} />
  return null
}

function ModeNav({
  collapsed,
  width,
  resizing,
  onModeClick,
}: {
  collapsed: boolean
  width: number
  resizing: boolean
  onModeClick?: () => void
}) {
  return (
    <nav
      className="flex h-32 shrink-0 flex-col justify-center gap-1 border-b border-slate-100 px-2 py-3 dark:border-slate-800"
      aria-label="Chọn chế độ"
    >
      {MODES.map(({ to, label, icon: Icon }) => (
        <NavLink
          key={to}
          to={to}
          onClick={onModeClick}
          className={({ isActive }) =>
            `relative flex h-8 items-center gap-2.5 overflow-hidden rounded-lg px-2 text-sm font-medium ${
              isActive ? '' : 'text-slate-600 hover:bg-[var(--accent-soft)] dark:text-slate-300'
            }`
          }
        >
          {({ isActive }) => (
            <>
              {isActive ? (
                <motion.span
                  aria-hidden="true"
                  initial={false}
                  animate={{ width: collapsed ? 36 : width - 18 }}
                  transition={resizing ? { duration: 0 } : widthTween}
                  className="absolute inset-y-0 left-0 rounded-lg bg-[var(--accent)]"
                />
              ) : null}
              <Icon
                className={`relative z-10 h-4 w-4 shrink-0 ${
                  isActive ? 'text-[var(--accent-fg)]' : ''
                }`}
              />
              <span
                className={`relative z-10 truncate transition-opacity duration-150 ${
                  collapsed ? 'opacity-0' : ''
                } ${isActive ? 'text-[var(--accent-fg)]' : ''}`}
              >
                {label}
              </span>
            </>
          )}
        </NavLink>
      ))}
    </nav>
  )
}

export function AppSidebar({
  collapsed,
  width,
  onResize,
  onToggle,
  mobile = false,
  open = false,
  onClose,
}: {
  collapsed: boolean
  width: number
  onResize: (width: number) => void
  onToggle: () => void
  mobile?: boolean
  open?: boolean
  onClose?: () => void
}) {
  const { pathname } = useLocation()
  const [resizing, setResizing] = useState(false)

  const startResize = (event: React.PointerEvent) => {
    if (collapsed) return
    event.preventDefault()
    const startX = event.clientX
    const startWidth = width
    setResizing(true)
    const onMove = (moveEvent: PointerEvent) => {
      const next = Math.min(
        SIDEBAR_MAX_WIDTH,
        Math.max(SIDEBAR_MIN_WIDTH, startWidth + moveEvent.clientX - startX),
      )
      onResize(next)
    }
    const onUp = () => {
      setResizing(false)
      window.removeEventListener('pointermove', onMove)
      window.removeEventListener('pointerup', onUp)
    }
    window.addEventListener('pointermove', onMove)
    window.addEventListener('pointerup', onUp)
  }

  if (mobile) {
    return (
      <motion.aside
        initial={false}
        animate={{ x: open ? 0 : '-100%' }}
        transition={widthTween}
        className="fixed inset-y-0 left-0 z-40 flex h-full flex-col overflow-hidden border-r border-slate-200 bg-[var(--surface)] shadow-2xl dark:border-slate-800"
        style={{ width }}
        aria-hidden={!open}
        inert={!open}
      >
        <div className="flex h-full flex-col" style={{ width }}>
          <div className="flex h-14 shrink-0 items-center gap-2 border-b border-slate-200 px-2 dark:border-slate-800">
            <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-[var(--accent)] text-[11px] font-bold text-[var(--accent-fg)]">
              VN
            </span>
            <p className="min-w-0 truncate text-sm font-bold text-slate-900 dark:text-slate-100">
              VN BizGraph
            </p>
            <button
              type="button"
              onClick={onClose}
              aria-label="Đóng menu"
              title="Đóng menu"
              className="ml-auto flex h-8 w-8 shrink-0 items-center justify-center rounded-md text-slate-400 hover:bg-[var(--accent-soft)] hover:text-slate-600 dark:text-slate-500 dark:hover:text-slate-300"
            >
              <X className="h-4 w-4" />
            </button>
          </div>

          <ModeNav collapsed={false} width={width} resizing={false} onModeClick={onClose} />

          <div className="min-h-0 flex-1">
            <SidebarContent pathname={pathname} onNavigate={onClose} />
          </div>

          <SidebarFooter collapsed={false} />
        </div>
      </motion.aside>
    )
  }

  return (
    <motion.aside
      initial={false}
      animate={{ width: collapsed ? SIDEBAR_COLLAPSED_WIDTH : width }}
      transition={resizing ? { duration: 0 } : widthTween}
      className="relative z-20 h-full shrink-0 overflow-hidden border-r border-slate-200 bg-[var(--surface)] dark:border-slate-800"
    >
      <div className="flex h-full flex-col" style={{ width }}>
        <header className="relative h-14 shrink-0 border-b border-slate-200 dark:border-slate-800">
          <div
            aria-hidden={collapsed}
            className={`flex h-full items-center gap-2 px-2 transition-opacity duration-150 ${
              collapsed ? 'pointer-events-none opacity-0' : 'opacity-100'
            }`}
          >
            <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-[var(--accent)] text-[11px] font-bold text-[var(--accent-fg)]">
              VN
            </span>
            <p className="min-w-0 truncate text-sm font-bold text-slate-900 dark:text-slate-100">
              VN BizGraph
            </p>
            <button
              type="button"
              onClick={onToggle}
              aria-label="Thu gọn thanh bên"
              title="Thu gọn thanh bên"
              className="ml-auto flex h-7 w-7 shrink-0 items-center justify-center rounded-md text-slate-400 hover:bg-[var(--accent-soft)] hover:text-slate-600 dark:text-slate-500 dark:hover:text-slate-300"
            >
              <ChevronLeft className="h-4 w-4" />
            </button>
          </div>

          <div
            aria-hidden={!collapsed}
            className={`absolute inset-y-0 left-0 flex w-12 items-center justify-center bg-[var(--surface)] transition-opacity duration-150 ${
              collapsed ? 'opacity-100' : 'pointer-events-none opacity-0'
            }`}
          >
            <button
              type="button"
              onClick={onToggle}
              aria-label="Mở rộng thanh bên"
              title="Mở rộng thanh bên"
              className="flex h-7 w-7 items-center justify-center rounded-md text-slate-400 hover:bg-[var(--accent-soft)] hover:text-slate-600 dark:text-slate-500 dark:hover:text-slate-300"
            >
              <ChevronRight className="h-4 w-4" />
            </button>
          </div>
        </header>

        <ModeNav collapsed={collapsed} width={width} resizing={resizing} />

        <div
          aria-hidden={collapsed}
          inert={collapsed}
          className={`min-h-0 flex-1 transition-opacity duration-150 ${
            collapsed ? 'pointer-events-none opacity-0' : 'opacity-100'
          }`}
        >
          <AnimatePresence mode="wait" initial={false}>
            <motion.div
              key={pathname}
              initial={{ opacity: 0, y: 4 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -4 }}
              transition={contentFade}
              className="h-full"
            >
              <SidebarContent pathname={pathname} />
            </motion.div>
          </AnimatePresence>
        </div>

        <SidebarFooter collapsed={collapsed} />

        {!collapsed ? (
          <div
            role="separator"
            aria-orientation="vertical"
            aria-label="Kéo để đổi độ rộng thanh bên"
            onPointerDown={startResize}
            className="absolute right-0 top-0 z-30 h-full w-1.5 cursor-col-resize bg-transparent hover:bg-slate-300/50 dark:hover:bg-slate-700/50"
          />
        ) : null}
      </div>
    </motion.aside>
  )
}
