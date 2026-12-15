import { AnimatePresence, motion } from 'framer-motion'
import { Settings } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'

import { useHealth } from './HealthContext'
import { ThemeCycleButton } from './ThemeCycleButton'

function ConnectionSignal() {
  const { phase, data, refresh } = useHealth()
  const version = data?.api_version
    ? `v${data.api_version.split('.').slice(0, 2).join('.')}`
    : 'v1.0'

  const signal =
    phase === 'ready'
      ? { color: 'bg-emerald-500', ring: 'ring-emerald-500/25', label: 'Đã kết nối backend' }
      : phase === 'degraded'
        ? { color: 'bg-amber-500', ring: 'ring-amber-500/25', label: 'Kết nối hạn chế (degraded)' }
        : phase === 'offline'
          ? { color: 'bg-red-500', ring: 'ring-red-500/25', label: 'Mất kết nối backend' }
          : { color: 'bg-slate-400', ring: 'ring-slate-400/25', label: 'Đang kiểm tra kết nối' }

  return (
    <div className="flex items-center gap-2">
      <button
        type="button"
        onClick={refresh}
        title={`${signal.label} — bấm để kiểm tra lại`}
        aria-label={signal.label}
        className="flex h-5 w-5 items-center justify-center rounded-full"
      >
        <span
          className={`h-2.5 w-2.5 rounded-full ring-2 ${signal.color} ${signal.ring} ${
            phase === 'loading' ? 'animate-pulse' : ''
          }`}
        />
      </button>
      <span className="text-xs font-semibold text-slate-600 dark:text-slate-300">{version}</span>
    </div>
  )
}

function SettingRow({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex items-center justify-between gap-3 border-b border-slate-100 py-2 last:border-0 dark:border-slate-800">
      <span className="shrink-0 text-xs text-slate-500 dark:text-slate-400">{label}</span>
      <div className="min-w-0 text-right">{children}</div>
    </div>
  )
}

function SidebarSettings({ active }: { active: boolean }) {
  const { data } = useHealth()
  const [open, setOpen] = useState(false)
  const [coords, setCoords] = useState<{ left: number; bottom: number } | null>(null)
  const buttonRef = useRef<HTMLButtonElement>(null)
  const popoverRef = useRef<HTMLDivElement>(null)

  // Close when this settings button belongs to the hidden sidebar variant.
  useEffect(() => {
    if (!active) setOpen(false)
  }, [active])

  const openPopover = () => {
    const rect = buttonRef.current?.getBoundingClientRect()
    if (!rect) return
    const width = 288
    const left = Math.min(
      Math.max(8, rect.right - width),
      Math.max(8, window.innerWidth - width - 8),
    )
    const bottom = Math.max(8, window.innerHeight - rect.top + 8)
    setCoords({ left, bottom })
    setOpen(true)
  }

  useEffect(() => {
    if (!open) return
    const onPointerDown = (event: MouseEvent) => {
      const target = event.target as Node
      if (popoverRef.current?.contains(target) || buttonRef.current?.contains(target)) return
      setOpen(false)
    }
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setOpen(false)
    }
    const onViewportChange = () => setOpen(false)
    document.addEventListener('mousedown', onPointerDown)
    document.addEventListener('keydown', onKeyDown)
    window.addEventListener('resize', onViewportChange)
    window.addEventListener('scroll', onViewportChange, true)
    return () => {
      document.removeEventListener('mousedown', onPointerDown)
      document.removeEventListener('keydown', onKeyDown)
      window.removeEventListener('resize', onViewportChange)
      window.removeEventListener('scroll', onViewportChange, true)
    }
  }, [open])

  const model = data?.display_model ?? data?.model ?? '—'

  return (
    <div>
      <button
        ref={buttonRef}
        type="button"
        onClick={() => (open ? setOpen(false) : openPopover())}
        aria-label="Mở cài đặt"
        aria-expanded={open}
        title="Cài đặt"
        className="flex h-7 w-7 items-center justify-center rounded-md text-slate-500 hover:bg-[var(--accent-soft)] hover:text-slate-700 dark:text-slate-400 dark:hover:text-slate-200"
      >
        <Settings className="h-4 w-4" />
      </button>

      {createPortal(
        <AnimatePresence>
          {open && coords ? (
            <motion.div
              ref={popoverRef}
              role="dialog"
              aria-label="Cài đặt"
              initial={{ opacity: 0, y: 6, scale: 0.98 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, y: 6, scale: 0.98 }}
              transition={{ duration: 0.16, ease: 'easeOut' }}
              style={{
                position: 'fixed',
                left: coords.left,
                bottom: coords.bottom,
                width: 288,
                maxHeight: 'min(60vh, 360px)',
              }}
              className="z-[100] overflow-y-auto rounded-lg border border-slate-200 bg-[var(--surface)] p-3 shadow-lg dark:border-slate-700"
            >
              {data?.provider ? <SettingRow label="Provider">{data.provider}</SettingRow> : null}
              <SettingRow label="Backend">
                <span
                  className="block truncate text-xs font-medium text-slate-700 dark:text-slate-200"
                  title={model}
                >
                  {model}
                </span>
              </SettingRow>

              <SettingRow label="Hiển thị">
                <div className="flex justify-end">
                  <ThemeCycleButton />
                </div>
              </SettingRow>
            </motion.div>
          ) : null}
        </AnimatePresence>,
        document.body,
      )}
    </div>
  )
}

export function SidebarFooter({ collapsed }: { collapsed: boolean }) {
  return (
    <div className="relative h-12 shrink-0 border-t border-slate-200 dark:border-slate-800">
      {/* Expanded footer: connection signal + version + settings */}
      <div
        aria-hidden={collapsed}
        className={`absolute inset-y-0 left-0 right-0 flex items-center gap-2 px-2 transition-opacity duration-150 ${
          collapsed ? 'pointer-events-none opacity-0' : 'opacity-100'
        }`}
      >
        <ConnectionSignal />
        <div className="ml-auto">
          <SidebarSettings active={!collapsed} />
        </div>
      </div>

      {/* Compact footer: only the settings gear, centered in the rail */}
      <div
        aria-hidden={!collapsed}
        className={`absolute inset-y-0 left-0 flex w-12 items-center justify-center transition-opacity duration-150 ${
          collapsed ? 'opacity-100' : 'pointer-events-none opacity-0'
        }`}
      >
        <SidebarSettings active={collapsed} />
      </div>
    </div>
  )
}
