import { AlertTriangle, RefreshCw } from 'lucide-react'

import { ErrorState } from '@/components/ErrorState'
import { Loading } from '@/components/Loading'
import { StatCard } from '@/components/StatCard'
import { formatDecimal, formatInt, formatPercent, formatTimestamp, shortHash } from '@/lib/format'
import {
  CoreDistributionChart,
  DegreeDistributionChart,
  SizeDistributionChart,
  SmallWorldPanel,
  SummaryBar,
} from './charts'
import { NodeMetricsTable, PagerankPanels } from './tables'
import { useAnalytics } from './useAnalytics'

export function AnalyticsPage() {
  const { phase, summary, nodes, error, snapshotMismatch, refresh } = useAnalytics()

  if (phase === 'loading') {
    return (
      <div className="thin-scrollbar h-full overflow-y-auto p-4">
        <Loading label="Đang tải dữ liệu phân tích…" />
      </div>
    )
  }

  if (phase === 'error' || !summary || !nodes) {
    return (
      <div className="thin-scrollbar h-full overflow-y-auto p-4">
        <ErrorState title="Không tải được dữ liệu phân tích" message={error} onRetry={refresh} />
      </div>
    )
  }

  const structural = summary.structural_metrics
  const smallWorld = structural.small_world

  return (
    <div className="thin-scrollbar h-full overflow-y-auto">
      <div className="mx-auto max-w-6xl space-y-4 p-4">
        <div id="analytics-overview" className="flex flex-wrap items-center gap-3 scroll-mt-4">
          <div>
            <h2 className="text-lg font-bold text-slate-900 dark:text-slate-100">Phân tích mạng xã hội</h2>
            <p className="text-xs text-slate-400 dark:text-slate-500">
              Snapshot <span className="font-mono">{shortHash(summary.snapshot)}</span> · tạo lúc{' '}
              {formatTimestamp(summary.generated_at)}
            </p>
          </div>
          <button
            type="button"
            onClick={refresh}
            className="ml-auto flex items-center gap-1.5 rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-600 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700"
          >
            <RefreshCw className="h-4 w-4" /> Làm mới
          </button>
        </div>

        {snapshotMismatch ? (
          <div className="flex items-center gap-2 rounded-md border border-amber-300 bg-amber-50 px-3 py-2 text-sm text-amber-800 dark:border-amber-800 dark:bg-amber-950/40 dark:text-amber-300">
            <AlertTriangle className="h-4 w-4" />
            Snapshot của hai endpoint phân tích không khớp nhau.
          </div>
        ) : null}

        <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
          <StatCard label="Node" value={formatInt(summary.nodes)} />
          <StatCard label="Cạnh" value={formatInt(summary.edges)} />
          <StatCard label="Cạnh có hướng (đơn)" value={formatInt(summary.simple_directed_edges)} />
          <StatCard label="Thành phần liên thông" value={formatInt(summary.components)} />
          <StatCard label="Community" value={formatInt(summary.communities)} />
          <StatCard label="LCC (lớn nhất)" value={formatInt(structural.largest_component_size)} />
          <StatCard
            label="Bao phủ LCC"
            value={formatPercent(structural.largest_component_coverage)}
          />
          <StatCard label="Đường kính LCC" value={formatInt(structural.diameter_lcc)} />
          <StatCard label="Đường đi TB (LCC)" value={formatDecimal(structural.average_shortest_path_lcc)} />
          <StatCard
            label="Đường đi TB (có đường)"
            value={formatDecimal(structural.average_shortest_path_reachable_pairs)}
          />
          <StatCard label="K-core lớn nhất" value={formatInt(structural.max_core)} />
          <StatCard label="Modularity" value={formatDecimal(structural.modularity)} />
        </div>

        <div id="analytics-structure" className="grid gap-3 scroll-mt-4 md:grid-cols-2">
          <div className="rounded-lg border border-slate-200 bg-[var(--surface)] p-4 shadow-sm dark:border-slate-800">
            <h3 className="mb-2 text-sm font-semibold text-slate-700 dark:text-slate-200">
              Chỉ số cấu trúc
            </h3>
            <SummaryBar label="Node (projection)" value={formatInt(structural.nodes)} />
            <SummaryBar label="Cạnh (projection)" value={formatInt(structural.edges)} />
            <SummaryBar label="Node cô lập" value={formatInt(structural.isolates)} />
            <SummaryBar
              label="Cặp có đường đi"
              value={`${formatInt(structural.reachable_pairs)} (${formatPercent(structural.reachable_pair_fraction)})`}
            />
            <SummaryBar label="Hệ số cụm TB" value={formatDecimal(structural.average_clustering)} />
            <SummaryBar label="Transitivity" value={formatDecimal(structural.transitivity)} />
            <SummaryBar label="Seed" value={String(structural.seed)} />
            <SummaryBar label="NetworkX" value={structural.networkx_version} />
          </div>

          <SizeDistributionChart title="Phân bố kích thước thành phần liên thông" sizes={summary.component_sizes} maxItems={20} />
        </div>

        <div id="analytics-distribution" className="space-y-3 scroll-mt-4">
          <div className="grid gap-3 md:grid-cols-2">
            <SizeDistributionChart title="Phân bố kích thước community" sizes={summary.community_sizes} maxItems={20} />
            <DegreeDistributionChart nodes={nodes.nodes} />
          </div>

          <div className="grid gap-3 md:grid-cols-2">
            <CoreDistributionChart nodes={nodes.nodes} />
            {smallWorld ? <SmallWorldPanel smallWorld={smallWorld} /> : null}
          </div>
        </div>

        <div id="analytics-pagerank" className="scroll-mt-4">
          <PagerankPanels
            persons={nodes.nodes.filter((row) => row.type === 'Person')}
            organizations={nodes.nodes.filter((row) => row.type === 'Organization')}
          />
        </div>

        <div id="analytics-nodes" className="scroll-mt-4">
          <NodeMetricsTable nodes={nodes.nodes} />
        </div>

        <p className="pb-4 text-xs text-slate-400 dark:text-slate-500">
          PageRank đo tầm quan trọng cấu trúc trong snapshot, không phải sức mạnh kinh tế thực tế.
          Small-world chỉ áp dụng cho thành phần liên thông lớn nhất (LCC). Số liệu đọc trực tiếp từ API, không
          hardcode.
        </p>
      </div>
    </div>
  )
}
