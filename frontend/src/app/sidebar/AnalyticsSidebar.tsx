import { BarChart3, LayoutDashboard, Network, Table2, TrendingUp } from 'lucide-react'

const SECTIONS = [
  { id: 'analytics-overview', label: 'Tổng quan', icon: LayoutDashboard },
  { id: 'analytics-structure', label: 'Cấu trúc mạng', icon: Network },
  { id: 'analytics-distribution', label: 'Phân bố', icon: BarChart3 },
  { id: 'analytics-pagerank', label: 'PageRank', icon: TrendingUp },
  { id: 'analytics-nodes', label: 'Chỉ số node', icon: Table2 },
]

export function AnalyticsSidebar({ onNavigate }: { onNavigate?: () => void } = {}) {
  return (
    <div className="flex h-full flex-col">
      <nav
        className="thin-scrollbar min-h-0 flex-1 overflow-y-auto p-2"
        aria-label="Mục lục phân tích mạng"
      >
        {SECTIONS.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            type="button"
            onClick={() => {
              document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
              onNavigate?.()
            }}
            className="mb-1 flex w-full items-center gap-2.5 rounded-lg px-2 py-2 text-left text-sm font-medium text-slate-700 hover:bg-[var(--accent-soft)] dark:text-slate-200"
          >
            <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-slate-200 text-slate-500 dark:border-slate-700 dark:text-slate-300">
              <Icon className="h-4 w-4" />
            </span>
            <span className="truncate">{label}</span>
          </button>
        ))}
      </nav>
    </div>
  )
}
