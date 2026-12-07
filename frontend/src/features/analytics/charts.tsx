import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

import { useTheme } from '@/app/ThemeContext'
import { formatDecimal, formatInt } from '@/lib/format'
import type { NodeMetric, SmallWorldMetric } from '@/api/types'

function useChartTheme() {
  const { resolved } = useTheme()
  const dark = resolved === 'dark'
  return {
    dark,
    axis: dark ? '#a1a1aa' : '#52525b',
    grid: dark ? '#27272a' : '#e4e4e7',
    tooltip: {
      borderRadius: 8,
      border: `1px solid ${dark ? '#3f3f46' : '#e4e4e7'}`,
      background: dark ? '#17171a' : '#ffffff',
      color: dark ? '#e4e4e7' : '#18181b',
      fontSize: 12,
    },
    primary: dark ? '#3b82f6' : '#2563eb',
    accent: dark ? '#f59e0b' : '#d97706',
    purple: dark ? '#a78bfa' : '#7c3aed',
    purpleStrong: dark ? '#8b5cf6' : '#4c1d95',
  }
}

function ChartCard({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="rounded-lg border border-slate-200 bg-[var(--surface)] p-4 shadow-sm dark:border-slate-800">
      <h3 className="mb-3 text-sm font-semibold text-slate-700 dark:text-slate-200">{title}</h3>
      {children}
    </div>
  )
}

export function SizeDistributionChart({
  title,
  sizes,
  maxItems = 20,
}: {
  title: string
  sizes: number[]
  maxItems?: number
}) {
  const theme = useChartTheme()
  const sorted = [...sizes].sort((a, b) => b - a)
  const top = sorted.slice(0, maxItems).map((value, index) => ({
    name: String(index + 1),
    value,
  }))
  const rest = sorted.length - top.length

  return (
    <ChartCard title={title}>
      {rest > 0 ? (
        <p className="mb-2 text-xs text-slate-400 dark:text-slate-500">
          Hiển thị {top.length} thành phần lớn nhất; còn {rest} thành phần nhỏ hơn.
        </p>
      ) : null}
      <ResponsiveContainer width="100%" height={220}>
        <BarChart data={top} margin={{ top: 8, right: 8, left: 0, bottom: 8 }}>
          <CartesianGrid strokeDasharray="3 3" stroke={theme.grid} />
          <XAxis dataKey="name" tick={{ fontSize: 11, fill: theme.axis }} stroke={theme.axis} />
          <YAxis tick={{ fontSize: 11, fill: theme.axis }} stroke={theme.axis} />
          <Tooltip contentStyle={theme.tooltip} />
          <Bar dataKey="value" fill={theme.primary} name="Kích thước" />
        </BarChart>
      </ResponsiveContainer>
    </ChartCard>
  )
}

export function DegreeDistributionChart({ nodes }: { nodes: NodeMetric[] }) {
  const theme = useChartTheme()
  const buckets = [
    { name: '0', min: 0, max: 0 },
    { name: '1', min: 1, max: 1 },
    { name: '2', min: 2, max: 2 },
    { name: '3', min: 3, max: 3 },
    { name: '4', min: 4, max: 4 },
    { name: '5', min: 5, max: 5 },
    { name: '6–10', min: 6, max: 10 },
    { name: '11+', min: 11, max: Infinity },
  ]
  const data = buckets.map((bucket) => ({
    name: bucket.name,
    value: nodes.filter((n) => n.degree >= bucket.min && n.degree <= bucket.max).length,
  }))

  return (
    <ChartCard title="Phân bố bậc (degree)">
      <ResponsiveContainer width="100%" height={220}>
        <BarChart data={data} margin={{ top: 8, right: 8, left: 0, bottom: 8 }}>
          <CartesianGrid strokeDasharray="3 3" stroke={theme.grid} />
          <XAxis dataKey="name" tick={{ fontSize: 11, fill: theme.axis }} stroke={theme.axis} />
          <YAxis tick={{ fontSize: 11, fill: theme.axis }} stroke={theme.axis} />
          <Tooltip contentStyle={theme.tooltip} />
          <Bar dataKey="value" fill={theme.accent} name="Số node" />
        </BarChart>
      </ResponsiveContainer>
    </ChartCard>
  )
}

export function CoreDistributionChart({ nodes }: { nodes: NodeMetric[] }) {
  const theme = useChartTheme()
  const maxCore = nodes.reduce((max, node) => Math.max(max, node.core_number), 0)
  const data = []
  for (let core = 0; core <= maxCore; core += 1) {
    data.push({ name: String(core), value: nodes.filter((n) => n.core_number === core).length })
  }

  return (
    <ChartCard title="Phân bố k-core">
      <ResponsiveContainer width="100%" height={220}>
        <BarChart data={data} margin={{ top: 8, right: 8, left: 0, bottom: 8 }}>
          <CartesianGrid strokeDasharray="3 3" stroke={theme.grid} />
          <XAxis dataKey="name" tick={{ fontSize: 11, fill: theme.axis }} stroke={theme.axis} />
          <YAxis tick={{ fontSize: 11, fill: theme.axis }} stroke={theme.axis} />
          <Tooltip contentStyle={theme.tooltip} />
          <Bar dataKey="value" fill={theme.purple} name="Số node">
            {data.map((entry) => (
              <Cell key={entry.name} fill={entry.name === String(maxCore) ? theme.purpleStrong : theme.purple} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </ChartCard>
  )
}

export function SmallWorldPanel({ smallWorld }: { smallWorld: SmallWorldMetric }) {
  const theme = useChartTheme()
  const data = [
    { name: 'Hệ số cụm', observed: smallWorld.observed_clustering, random: smallWorld.random_mean_clustering },
    {
      name: 'Đường đi TB',
      observed: smallWorld.observed_average_path_length,
      random: smallWorld.random_mean_path_length,
    },
  ]

  const metrics = [
    { label: 'Gamma (γ)', value: smallWorld.gamma },
    { label: 'Lambda (λ)', value: smallWorld.lambda },
    { label: 'Sigma (σ)', value: smallWorld.sigma },
  ]

  return (
    <ChartCard title="Small-world">
      <p className="mb-3 text-xs text-slate-400 dark:text-slate-500">
        Phạm vi: {smallWorld.scope} · {smallWorld.reference_samples} mẫu đối chứng
      </p>
      <ResponsiveContainer width="100%" height={200}>
        <BarChart data={data} margin={{ top: 8, right: 8, left: 0, bottom: 8 }}>
          <CartesianGrid strokeDasharray="3 3" stroke={theme.grid} />
          <XAxis dataKey="name" tick={{ fontSize: 11, fill: theme.axis }} stroke={theme.axis} />
          <YAxis tick={{ fontSize: 11, fill: theme.axis }} stroke={theme.axis} />
          <Tooltip contentStyle={theme.tooltip} />
          <Bar dataKey="observed" fill={theme.primary} name="Quan sát" />
          <Bar dataKey="random" fill={theme.accent} name="Ngẫu nhiên" />
        </BarChart>
      </ResponsiveContainer>
      <div className="mt-3 grid grid-cols-3 gap-2">
        {metrics.map((metric) => (
          <div key={metric.label} className="rounded-md bg-slate-50 p-2 text-center dark:bg-slate-800/50">
            <p className="text-[11px] text-slate-400 dark:text-slate-500">{metric.label}</p>
            <p className="text-sm font-semibold text-slate-800 dark:text-slate-100">
              {metric.value === null ? '—' : formatDecimal(metric.value)}
            </p>
          </div>
        ))}
      </div>
      {smallWorld.status !== 'comparison_available' ? (
        <p className="mt-2 text-xs text-amber-700 dark:text-amber-400">
          So sánh hiện ở trạng thái: {smallWorld.status}.
        </p>
      ) : null}
      <p className="mt-2 text-xs text-slate-400 dark:text-slate-500">
        So sánh chỉ áp dụng cho thành phần liên thông lớn nhất, không phải toàn đồ thị.
      </p>
    </ChartCard>
  )
}

export function SummaryBar({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between gap-4 border-b border-slate-100 py-1.5 text-sm last:border-0 dark:border-slate-800">
      <span className="text-slate-500 dark:text-slate-400">{label}</span>
      <span className="font-medium text-slate-800 dark:text-slate-100">{value}</span>
    </div>
  )
}

export function formatCount(value: number): string {
  return formatInt(value)
}
