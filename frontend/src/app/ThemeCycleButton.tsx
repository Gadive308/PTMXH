import { AnimatePresence, motion } from 'framer-motion'
import { Monitor, Moon, Sun } from 'lucide-react'

import { useTheme } from './ThemeContext'
import type { ThemeMode } from './ThemeContext'

const ICONS: Record<ThemeMode, typeof Sun> = {
  light: Sun,
  dark: Moon,
  auto: Monitor,
}

const LABELS: Record<ThemeMode, string> = {
  light: 'Sáng sứ',
  dark: 'Tối graphite',
  auto: 'Tự động',
}

export function ThemeCycleButton() {
  const { mode, cycle } = useTheme()
  const Icon = ICONS[mode]
  const label = LABELS[mode]

  return (
    <button
      type="button"
      onClick={cycle}
      aria-label={`Chế độ màu: ${label}. Bấm để đổi.`}
      title={`Hiển thị: ${label} — bấm để đổi`}
      className="flex h-7 w-7 items-center justify-center rounded-md border border-slate-200 bg-slate-50 text-slate-600 transition-colors hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700"
    >
      <AnimatePresence mode="wait" initial={false}>
        <motion.span
          key={mode}
          initial={{ opacity: 0, scale: 0.7, rotate: -20 }}
          animate={{ opacity: 1, scale: 1, rotate: 0 }}
          exit={{ opacity: 0, scale: 0.7, rotate: 20 }}
          transition={{ duration: 0.18, ease: 'easeOut' }}
          className="flex items-center justify-center"
        >
          <Icon className="h-4 w-4" />
        </motion.span>
      </AnimatePresence>
    </button>
  )
}

export { LABELS as themeLabels }
