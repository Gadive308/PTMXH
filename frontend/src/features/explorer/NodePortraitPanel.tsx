import { useEffect, useRef, useState } from 'react'
import {
  ArrowDownLeft,
  ArrowUpRight,
  ExternalLink,
  Sparkles,
  X,
} from 'lucide-react'

import { isApiError } from '@/api/client'
import { getPortrait, getPortraitOverview } from '@/api/endpoints'
import { reviewStatus } from '@/api/status'
import type {
  NodePortraitResponse,
  PortraitOverviewResponse,
  PortraitPath,
  PortraitRelationship,
} from '@/api/types'
import { EvidencePanel } from '@/components/EvidencePanel'
import { ErrorState } from '@/components/ErrorState'
import { Loading } from '@/components/Loading'
import { StatusBadge } from '@/components/StatusBadge'
import {
  formatInt,
  formatPagerank,
  formatPercent,
  formatTimestamp,
} from '@/lib/format'
import { safeHref } from '@/lib/safeLinks'

const TYPE_LABELS: Record<string, string> = {
  LISTED_ON: 'Niêm yết trên',
  SUBSIDIARY_OF: 'Công ty con của',
  CHAIRPERSON_OF: 'Chủ tịch của',
  CEO_OF: 'Tổng giám đốc của',
  DEPUTY_CEO_OF: 'Phó tổng giám đốc của',
  FOUNDED: 'Sáng lập',
  OWNS: 'Sở hữu',
  DIRECTOR_OF: 'Giám đốc của',
  VICE_CHAIRPERSON_OF: 'Phó chủ tịch của',
  MEMBER_COMPANY_OF: 'Công ty thành viên của',
  BOARD_MEMBER_OF: 'Thành viên HĐQT của',
  CODESHARES_WITH: 'Cùng niêm yết',
  PRESIDENT_OF: 'Chủ tịch của',
  CFO_OF: 'Giám đốc tài chính của',
  ACQUIRED_STAKE_IN: 'Mua cổ phần',
  COO_OF: 'Giám đốc vận hành của',
  DIVESTED: 'Thoái vốn',
  APPOINTED: 'Bổ nhiệm',
  ACQUIRED: 'Mua lại',
  MERGED_INTO: 'Sáp nhập vào',
}

const IDENTITY_STATUS: Record<string, string> = {
  exact_name_unlinked: 'Tên khớp, chưa liên kết bài',
  context_qualified: 'Phân biệt theo ngữ cảnh',
  article_resolved: 'Đã khớp bài viết',
}

const LIMITATION_LABELS: Record<string, string> = {
  node_metrics_missing: 'Không có chỉ số mạng cho node này',
  relationship_list_truncated: 'Danh sách quan hệ bị giới hạn',
  multihop_sampled: 'Quan hệ nhiều bước chỉ lấy mẫu',
  extended_centrality_not_computed: 'Chưa tính betweenness/closeness/clustering',
  review_status_rule_based: 'Trạng thái thẩm định do luật, chưa kiểm duyệt độc lập',
}

type Tab = 'relationships' | 'multihop' | 'community' | 'timeline' | 'quality'

const TABS: { id: Tab; label: string }[] = [
  { id: 'relationships', label: 'Quan hệ' },
  { id: 'multihop', label: 'Multi-hop' },
  { id: 'community', label: 'Cộng đồng' },
  { id: 'timeline', label: 'Dòng thời gian' },
  { id: 'quality', label: 'Dữ liệu' },
]

function typeLabel(type: string): string {
  return TYPE_LABELS[type] ? `${TYPE_LABELS[type]} (${type})` : type
}

export function NodePortraitPanel({
  entityId,
  onClose,
  onOpenNode,
}: {
  entityId: string
  onClose: () => void
  onOpenNode: (entityId: string) => void
}) {
  const [data, setData] = useState<NodePortraitResponse | null>(null)
  const [phase, setPhase] = useState<'loading' | 'ready' | 'error'>('loading')
  const [error, setError] = useState('')
  const [tab, setTab] = useState<Tab>('relationships')
  const [edgeId, setEdgeId] = useState<string | null>(null)
  const [overview, setOverview] = useState<PortraitOverviewResponse | null>(null)
  const [overviewPhase, setOverviewPhase] = useState<'idle' | 'loading' | 'done'>('idle')
  const overviewController = useRef<AbortController | null>(null)

  useEffect(() => {
    const controller = new AbortController()
    setPhase('loading')
    setError('')
    setData(null)
    setEdgeId(null)
    setOverview(null)
    setOverviewPhase('idle')
    getPortrait(entityId, { hops: 3 }, controller.signal)
      .then((result) => {
        setData(result)
        setPhase('ready')
      })
      .catch((err: unknown) => {
        if (controller.signal.aborted) return
        setError(isApiError(err) ? err.message : 'Không tải được chân dung thực thể.')
        setPhase('error')
      })
    return () => {
      controller.abort()
      overviewController.current?.abort()
    }
  }, [entityId])

  const generateOverview = () => {
    overviewController.current?.abort()
    const controller = new AbortController()
    overviewController.current = controller
    setOverviewPhase('loading')
    getPortraitOverview(entityId, controller.signal)
      .then((result) => {
        if (controller.signal.aborted || result.entity_id !== entityId) return
        setOverview(result)
        setOverviewPhase('done')
      })
      .catch((err: unknown) => {
        if (controller.signal.aborted) return
        setOverview({
          schema_version: 1,
          entity_id: entityId,
          status: 'unavailable',
          overview: '',
          model: '',
          generated_at: '',
          cached: false,
          limitations: [isApiError(err) ? err.message : 'overview_failed'],
        })
        setOverviewPhase('done')
      })
  }

  return (
    <aside className="flex h-full flex-col bg-[var(--surface)]">
      {edgeId ? (
        <EvidencePanel
          relationshipId={edgeId}
          onClose={() => setEdgeId(null)}
          extraHeaderActions={
            <button
              type="button"
              onClick={() => setEdgeId(null)}
              className="rounded px-2 py-1 text-xs text-slate-500 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800"
            >
              ← Chân dung
            </button>
          }
        />
      ) : (
        <>
          <header className="flex items-start gap-2 border-b border-slate-200 px-4 py-3 dark:border-slate-800">
            <div className="min-w-0 flex-1">
              <div className="flex items-center gap-2">
                <span
                  className={`shrink-0 rounded px-1.5 py-0.5 text-[10px] font-medium ${
                    data?.identity.entity_type === 'Person'
                      ? 'bg-blue-50 text-blue-700 dark:bg-blue-900/40 dark:text-blue-300'
                      : 'bg-amber-50 text-amber-700 dark:bg-amber-900/40 dark:text-amber-300'
                  }`}
                >
                  {data?.identity.entity_type ?? '…'}
                </span>
                <h2 className="truncate text-sm font-semibold text-slate-900 dark:text-slate-100">
                  {data?.identity.name ?? 'Đang tải…'}
                </h2>
              </div>
              <p className="mt-0.5 truncate font-mono text-[11px] text-slate-400 dark:text-slate-500">
                {entityId}
              </p>
            </div>
            <button
              type="button"
              onClick={onClose}
              className="rounded p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-600 dark:text-slate-500 dark:hover:bg-slate-800 dark:hover:text-slate-300"
              aria-label="Đóng chân dung"
            >
              <X className="h-4 w-4" />
            </button>
          </header>

          <div className="thin-scrollbar min-h-0 flex-1 overflow-y-auto">
            {phase === 'loading' ? <Loading label="Đang tải chân dung…" /> : null}
            {phase === 'error' ? (
              <div className="p-4">
                <ErrorState title="Không tải được chân dung" message={error} />
              </div>
            ) : null}
            {phase === 'ready' && data ? (
              <div className="space-y-4 p-4">
                <IdentityBlock data={data} />
                <MetricsBlock data={data} />
                <OverviewBlock
                  overview={overview}
                  phase={overviewPhase}
                  onGenerate={generateOverview}
                />

                <div className="flex gap-1 overflow-x-auto border-b border-slate-200 dark:border-slate-800">
                  {TABS.map((item) => (
                    <button
                      key={item.id}
                      type="button"
                      onClick={() => setTab(item.id)}
                      className={`shrink-0 border-b-2 px-2.5 py-2 text-xs font-medium ${
                        tab === item.id
                          ? 'border-sky-500 text-sky-600 dark:text-sky-400'
                          : 'border-transparent text-slate-500 hover:text-slate-700 dark:text-slate-400 dark:hover:text-slate-200'
                      }`}
                    >
                      {item.label}
                    </button>
                  ))}
                </div>

                {tab === 'relationships' ? (
                  <RelationshipsTab
                    data={data}
                    onOpenNode={onOpenNode}
                    onOpenEvidence={setEdgeId}
                  />
                ) : null}
                {tab === 'multihop' ? (
                  <MultihopTab data={data} onOpenNode={onOpenNode} />
                ) : null}
                {tab === 'community' ? (
                  <CommunityTab data={data} onOpenNode={onOpenNode} />
                ) : null}
                {tab === 'timeline' ? (
                  <TimelineTab data={data} onOpenNode={onOpenNode} />
                ) : null}
                {tab === 'quality' ? <QualityTab data={data} /> : null}

                <p className="border-t border-slate-100 pt-2 text-[10px] text-slate-400 dark:border-slate-800 dark:text-slate-500">
                  Snapshot {data.snapshot.slice(0, 12)}… · dữ liệu trích xuất tự động,
                  chưa xác nhận precision độc lập.
                </p>
              </div>
            ) : null}
          </div>
        </>
      )}
    </aside>
  )
}

function IdentityBlock({ data }: { data: NodePortraitResponse }) {
  const identity = data.identity
  const statusLabel = identity.identity_status
    ? IDENTITY_STATUS[identity.identity_status] ?? identity.identity_status
    : 'Chưa xác định'
  return (
    <section className="rounded-lg border border-slate-200 p-3 dark:border-slate-700">
      <div className="flex flex-wrap items-center gap-1.5">
        <StatusBadge label={statusLabel} tone="neutral" />
        {identity.in_vietnam_scope === false ? (
          <StatusBadge label="Ngoài phạm vi Việt Nam" tone="neutral" />
        ) : null}
      </div>
      {identity.aliases.length > 0 ? (
        <p className="mt-2 text-xs text-slate-600 dark:text-slate-300">
          <span className="text-slate-400 dark:text-slate-500">Tên khác: </span>
          {identity.aliases.slice(0, 6).join('; ')}
          {identity.aliases.length > 6 ? ` (+${identity.aliases.length - 6})` : ''}
        </p>
      ) : null}
      <div className="mt-2 flex flex-wrap gap-2">
        {identity.pages.map((page) => {
          const href = safeHref(page.url)
          return href ? (
            <a
              key={`${page.language}-${page.page_id}`}
              href={href}
              target="_blank"
              rel="noopener noreferrer"
              className="flex items-center gap-1 text-xs text-sky-600 hover:underline dark:text-sky-400"
            >
              Wikipedia {page.language.toUpperCase()}
              <ExternalLink className="h-3 w-3" />
            </a>
          ) : null
        })}
        {identity.merged_ids.length > 0 ? (
          <span className="text-xs text-slate-400 dark:text-slate-500">
            Đã gộp {identity.merged_ids.length} id
          </span>
        ) : null}
      </div>
    </section>
  )
}

function MetricsBlock({ data }: { data: NodePortraitResponse }) {
  const metrics = data.metrics
  const cards = [
    {
      label: 'PageRank',
      value: formatPagerank(metrics.pagerank ?? 0),
      hint: `Hạng ${metrics.pagerank_rank ?? '—'} · percentile ${formatPercent(
        (metrics.pagerank_percentile ?? 0) / 100,
      )}`,
    },
    {
      label: 'Bậc',
      value: formatInt(metrics.degree),
      hint: `Vào ${metrics.in_degree} · Ra ${metrics.out_degree}`,
    },
    {
      label: 'Cộng đồng',
      value: metrics.community ?? '—',
      hint: `Quy mô ${data.community.size ?? '—'} · ${metrics.cross_community} kết nối ngoài`,
    },
    {
      label: 'K-core',
      value: metrics.core_number ?? '—',
      hint: `Local core ${metrics.local_core_number ?? '—'} · ${metrics.neighborhood_diversity} loại quan hệ`,
    },
  ]
  return (
    <section className="grid grid-cols-2 gap-2">
      {cards.map((card) => (
        <div
          key={card.label}
          className="rounded-lg border border-slate-200 p-2.5 dark:border-slate-700"
        >
          <p className="text-[10px] font-medium uppercase tracking-wide text-slate-400 dark:text-slate-500">
            {card.label}
          </p>
          <p className="mt-0.5 text-lg font-semibold text-slate-900 dark:text-slate-100">
            {card.value}
          </p>
          <p className="text-[10px] text-slate-400 dark:text-slate-500">{card.hint}</p>
        </div>
      ))}
    </section>
  )
}

function OverviewBlock({
  overview,
  phase,
  onGenerate,
}: {
  overview: PortraitOverviewResponse | null
  phase: 'idle' | 'loading' | 'done'
  onGenerate: () => void
}) {
  return (
    <section className="rounded-lg border border-sky-200 bg-sky-50/50 p-3 dark:border-sky-900 dark:bg-sky-950/30">
      <div className="flex items-center gap-2">
        <Sparkles className="h-4 w-4 text-sky-500" />
        <h3 className="text-xs font-semibold uppercase tracking-wide text-sky-700 dark:text-sky-300">
          AI Overview
        </h3>
        {phase === 'idle' ? (
          <button
            type="button"
            onClick={onGenerate}
            className="ml-auto rounded-md border border-sky-300 px-2 py-1 text-xs font-medium text-sky-700 hover:bg-sky-100 dark:border-sky-800 dark:text-sky-300 dark:hover:bg-sky-900/50"
          >
            Tạo tổng quan
          </button>
        ) : null}
      </div>
      {phase === 'loading' ? (
        <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">
          SLM đang tổng hợp từ bằng chứng…
        </p>
      ) : null}
      {phase === 'done' && overview?.status === 'success' ? (
        <p className="mt-2 whitespace-pre-wrap text-sm leading-relaxed text-slate-700 dark:text-slate-200">
          {overview.overview}
        </p>
      ) : null}
      {phase === 'done' && overview?.status !== 'success' ? (
        <p className="mt-2 text-xs text-amber-700 dark:text-amber-400">
          Chưa tạo được tổng quan AI: {overview?.limitations.join(', ') || 'không rõ lý do'}.
        </p>
      ) : null}
    </section>
  )
}

function RelationshipsTab({
  data,
  onOpenNode,
  onOpenEvidence,
}: {
  data: NodePortraitResponse
  onOpenNode: (id: string) => void
  onOpenEvidence: (id: string) => void
}) {
  const directions: ('incoming' | 'outgoing')[] = ['incoming', 'outgoing']
  return (
    <div className="space-y-3">
      {directions.map((direction) => {
        const groups = data.relationship_groups.filter(
          (group) => group.direction === direction,
        )
        if (groups.length === 0) return null
        return (
          <section key={direction}>
            <h3 className="mb-1.5 flex items-center gap-1 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
              {direction === 'incoming' ? (
                <ArrowDownLeft className="h-3.5 w-3.5" />
              ) : (
                <ArrowUpRight className="h-3.5 w-3.5" />
              )}
              {direction === 'incoming' ? 'Quan hệ đến' : 'Quan hệ đi'}
            </h3>
            <div className="space-y-1">
              {groups.map((group) => {
                const items = data.relationships.filter(
                  (item) =>
                    item.type === group.type && item.direction === direction,
                )
                return (
                  <details
                    key={`${direction}-${group.type}`}
                    className="rounded-md border border-slate-200 dark:border-slate-700"
                  >
                    <summary className="cursor-pointer px-2.5 py-1.5 text-xs font-medium text-slate-700 dark:text-slate-200">
                      {typeLabel(group.type)}
                      <span className="ml-1.5 text-slate-400 dark:text-slate-500">
                        ({group.count})
                      </span>
                      {items.length < group.count ? (
                        <span className="ml-1.5 text-amber-600 dark:text-amber-400">
                          hiển thị {items.length}
                        </span>
                      ) : null}
                    </summary>
                    <ul className="border-t border-slate-100 dark:border-slate-800">
                      {items.map((item) => (
                        <RelationshipRow
                          key={item.id}
                          item={item}
                          onOpenNode={onOpenNode}
                          onOpenEvidence={onOpenEvidence}
                        />
                      ))}
                    </ul>
                  </details>
                )
              })}
            </div>
          </section>
        )
      })}
      {data.relationships.length === 0 ? (
        <p className="text-sm text-slate-400 dark:text-slate-500">
          Node này chưa có quan hệ nào trong đồ thị.
        </p>
      ) : null}
    </div>
  )
}

function RelationshipRow({
  item,
  onOpenNode,
  onOpenEvidence,
}: {
  item: PortraitRelationship
  onOpenNode: (id: string) => void
  onOpenEvidence: (id: string) => void
}) {
  const review = reviewStatus(item.review_status)
  return (
    <li className="flex items-start gap-2 px-2.5 py-1.5 text-xs">
      <div className="min-w-0 flex-1">
        <button
          type="button"
          onClick={() => onOpenNode(item.neighbor.id)}
          className="block max-w-full truncate text-left font-medium text-slate-700 hover:text-sky-600 dark:text-slate-200 dark:hover:text-sky-400"
        >
          {item.neighbor.name}
        </button>
        <p className="text-[10px] text-slate-400 dark:text-slate-500">
          {item.event_year ? `Năm ${item.event_year} · ` : ''}
          {item.evidence_count} chứng cứ · {review.label}
        </p>
      </div>
      <button
        type="button"
        onClick={() => onOpenEvidence(item.id)}
        className="shrink-0 rounded border border-slate-200 px-1.5 py-0.5 text-[10px] text-slate-500 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-400 dark:hover:bg-slate-800"
      >
        Chứng cứ
      </button>
    </li>
  )
}

function MultihopTab({
  data,
  onOpenNode,
}: {
  data: NodePortraitResponse
  onOpenNode: (id: string) => void
}) {
  const max = Math.max(...data.multihop.hop_distribution.map((hop) => hop.distinct_nodes), 1)
  return (
    <div className="space-y-3">
      <section>
        <h3 className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
          Phân bố theo khoảng cách ngắn nhất
        </h3>
        <ul className="space-y-1">
          {data.multihop.hop_distribution.map((hop) => (
            <li key={hop.hop} className="flex items-center gap-2 text-xs">
              <span className="w-12 shrink-0 text-slate-500 dark:text-slate-400">
                {hop.hop} hop
              </span>
              <span className="h-2 rounded bg-sky-200 dark:bg-sky-900">
                <span
                  className="block h-2 rounded bg-sky-500"
                  style={{ width: `${Math.max(2, (hop.distinct_nodes / max) * 100)}%` }}
                />
              </span>
              <span className="shrink-0 text-slate-600 dark:text-slate-300">
                {formatInt(hop.distinct_nodes)}
              </span>
            </li>
          ))}
        </ul>
      </section>

      <section>
        <h3 className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
          Đường dẫn mẫu
        </h3>
        {data.multihop.paths.length === 0 ? (
          <p className="text-xs text-slate-400 dark:text-slate-500">Không có đường dẫn.</p>
        ) : (
          <ul className="space-y-1.5">
            {data.multihop.paths.map((path, index) => (
              <PathRow key={`${path.target.id}-${index}`} path={path} onOpenNode={onOpenNode} />
            ))}
          </ul>
        )}
      </section>
    </div>
  )
}

function PathRow({
  path,
  onOpenNode,
}: {
  path: PortraitPath
  onOpenNode: (id: string) => void
}) {
  return (
    <li className="rounded-md border border-slate-200 p-2 text-xs dark:border-slate-700">
      <div className="flex flex-wrap items-center gap-1">
        <span className="rounded bg-slate-100 px-1 text-[10px] text-slate-500 dark:bg-slate-800 dark:text-slate-400">
          {path.hop} hop
        </span>
        {path.edges.map((edge, index) => (
          <span key={edge.id} className="flex items-center gap-1">
            {index === 0 ? null : <span className="text-slate-300">→</span>}
            <span className="text-slate-600 dark:text-slate-300" title={edge.type}>
              {TYPE_LABELS[edge.type] ?? edge.type}
            </span>
          </span>
        ))}
      </div>
      <p className="mt-1 text-[11px] text-slate-500 dark:text-slate-400">
        Qua: {path.intermediates.map((item) => item.name).join(' → ') || '—'}
      </p>
      <button
        type="button"
        onClick={() => onOpenNode(path.target.id)}
        className="mt-0.5 max-w-full truncate text-left font-medium text-slate-700 hover:text-sky-600 dark:text-slate-200 dark:hover:text-sky-400"
      >
        {path.target.name}
      </button>
    </li>
  )
}

function CommunityTab({
  data,
  onOpenNode,
}: {
  data: NodePortraitResponse
  onOpenNode: (id: string) => void
}) {
  const community = data.community
  return (
    <div className="space-y-3 text-xs">
      <div className="grid grid-cols-2 gap-2">
        <Info label="Mã cộng đồng" value={community.id ?? '—'} />
        <Info label="Quy mô" value={community.size ?? '—'} />
        <Info label="Cạnh nội bộ" value={community.internal_edges ?? '—'} />
        <Info label="Kết nối ra ngoài" value={community.cross_community_connections} />
        <Info label="Local core" value={community.max_local_core ?? '—'} />
        <Info label="Percentile PageRank" value={
          formatPercent((data.metrics.community_pagerank_percentile ?? 0) / 100)
        } />
      </div>
      <section>
        <h3 className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
          Thành viên nổi bật
        </h3>
        <ul className="flex flex-wrap gap-1">
          {community.central_nodes.map((node) => (
            <li key={node.id}>
              <button
                type="button"
                onClick={() => onOpenNode(node.id)}
                className="rounded-full border border-slate-200 px-2 py-0.5 text-[11px] text-slate-600 hover:border-sky-300 hover:text-sky-600 dark:border-slate-700 dark:text-slate-300"
              >
                {node.name}
              </button>
            </li>
          ))}
        </ul>
      </section>
    </div>
  )
}

function TimelineTab({
  data,
  onOpenNode,
}: {
  data: NodePortraitResponse
  onOpenNode: (id: string) => void
}) {
  if (data.timeline.length === 0) {
    return (
      <p className="text-sm text-slate-400 dark:text-slate-500">
        Chưa có quan hệ nào kèm năm sự kiện.
      </p>
    )
  }
  return (
    <ol className="space-y-1.5 text-xs">
      {data.timeline.map((event) => (
        <li
          key={event.relationship_id}
          className="flex items-start gap-2 rounded-md border border-slate-200 p-2 dark:border-slate-700"
        >
          <span className="shrink-0 rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] text-slate-600 dark:bg-slate-800 dark:text-slate-300">
            {event.event_year}
          </span>
          <div className="min-w-0">
            <p className="text-slate-500 dark:text-slate-400">
              {event.direction === 'incoming' ? '←' : '→'}{' '}
              {TYPE_LABELS[event.type] ?? event.type}
            </p>
            <button
              type="button"
              onClick={() => onOpenNode(event.neighbor.id)}
              className="max-w-full truncate text-left font-medium text-slate-700 hover:text-sky-600 dark:text-slate-200 dark:hover:text-sky-400"
            >
              {event.neighbor.name}
            </button>
          </div>
        </li>
      ))}
    </ol>
  )
}

function QualityTab({ data }: { data: NodePortraitResponse }) {
  const quality = data.data_quality
  return (
    <div className="space-y-3 text-xs">
      <div className="grid grid-cols-2 gap-2">
        <Info label="Tổng quan hệ" value={quality.relationship_count} />
        <Info label="Có chứng cứ" value={quality.relationships_with_evidence} />
        <Info label="Thiếu chứng cứ" value={quality.relationships_without_evidence} />
        <Info label="Có năm sự kiện" value={quality.relationships_with_event_year} />
      </div>
      <section>
        <h3 className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
          Trạng thái thẩm định
        </h3>
        <ul className="space-y-0.5">
          {Object.entries(quality.by_review_status).map(([status, count]) => {
            const review = reviewStatus(status)
            return (
              <li key={status} className="flex items-center justify-between gap-2">
                <StatusBadge label={review.label} tone={review.tone} />
                <span className="text-slate-600 dark:text-slate-300">{count}</span>
              </li>
            )
          })}
        </ul>
      </section>
      {quality.missing_identity_fields.length > 0 ? (
        <p className="text-slate-500 dark:text-slate-400">
          Trường danh tính còn thiếu: {quality.missing_identity_fields.join(', ')}.
        </p>
      ) : null}
      <ul className="list-inside list-disc space-y-0.5 text-slate-500 dark:text-slate-400">
        {quality.limitations.map((limitation) => (
          <li key={limitation}>{LIMITATION_LABELS[limitation] ?? limitation}</li>
        ))}
      </ul>
      <p className="text-slate-400 dark:text-slate-500">
        Snapshot: <span className="font-mono">{data.snapshot}</span>
        <br />
        Sinh lúc {formatTimestamp(data.generated_at)}.
      </p>
    </div>
  )
}

function Info({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="rounded-md border border-slate-200 p-2 dark:border-slate-700">
      <p className="text-[10px] uppercase tracking-wide text-slate-400 dark:text-slate-500">
        {label}
      </p>
      <p className="mt-0.5 font-semibold text-slate-800 dark:text-slate-100">{value}</p>
    </div>
  )
}


