import { useEffect, useState } from 'react'
import { ExternalLink, X } from 'lucide-react'

import { isApiError } from '@/api/client'
import { getEvidence } from '@/api/endpoints'
import {
  dispositionStatus,
  evidenceIssueKind,
  evidenceState,
  reviewStatus,
  temporalVerdict,
} from '@/api/status'
import type { EvidenceReference, GraphEvidenceResponse } from '@/api/types'
import { formatTimestamp } from '@/lib/format'
import { safeHref } from '@/lib/safeLinks'
import { ErrorState } from '@/components/ErrorState'
import { Loading } from '@/components/Loading'
import { StatusBadge } from '@/components/StatusBadge'

export function EvidencePanel({
  relationshipId,
  onClose,
  extraHeaderActions,
}: {
  relationshipId: string
  onClose?: () => void
  extraHeaderActions?: React.ReactNode
}) {
  const [limit, setLimit] = useState(12)
  const [data, setData] = useState<GraphEvidenceResponse | null>(null)
  const [phase, setPhase] = useState<'loading' | 'ready' | 'error'>('loading')
  const [error, setError] = useState<string>('')

  useEffect(() => {
    let cancelled = false
    setPhase('loading')
    setError('')
    getEvidence(relationshipId, limit)
      .then((result) => {
        if (!cancelled) {
          setData(result)
          setPhase('ready')
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setError(isApiError(err) ? err.message : 'Không tải được chứng cứ.')
          setPhase('error')
        }
      })
    return () => {
      cancelled = true
    }
  }, [relationshipId, limit])

  return (
    <aside className="flex h-full flex-col border-l border-slate-200 bg-[var(--surface)] dark:border-slate-800">
      <header className="flex items-center gap-2 border-b border-slate-100 px-4 py-3 dark:border-slate-800">
        <h3 className="text-sm font-semibold text-slate-800 dark:text-slate-100">Chứng cứ quan hệ</h3>
        <div className="ml-auto flex items-center gap-1">
          {extraHeaderActions}
          {onClose ? (
            <button
              type="button"
              onClick={onClose}
              className="rounded p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-600 dark:text-slate-500 dark:hover:bg-slate-800 dark:hover:text-slate-300"
              aria-label="Đóng bảng chứng cứ"
            >
              <X className="h-4 w-4" />
            </button>
          ) : null}
        </div>
      </header>

      <div className="flex items-center gap-2 border-b border-slate-100 px-4 py-2 dark:border-slate-800">
        <span className="text-xs text-slate-500 dark:text-slate-400">Số chứng cứ tối đa:</span>
        <select
          value={limit}
          onChange={(event) => setLimit(Number(event.target.value))}
          className="rounded border border-slate-300 bg-white px-2 py-1 text-xs text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
          aria-label="Giới hạn chứng cứ"
        >
          {[1, 2, 3, 4, 6, 8, 12].map((value) => (
            <option key={value} value={value}>
              {value}
            </option>
          ))}
        </select>
      </div>

      <div className="thin-scrollbar min-h-0 flex-1 overflow-y-auto p-4">
        {phase === 'loading' ? <Loading label="Đang tải chứng cứ…" /> : null}
        {phase === 'error' ? <ErrorState title="Không tải được chứng cứ" message={error} /> : null}
        {phase === 'ready' && data ? <EvidenceBody data={data} /> : null}
      </div>
    </aside>
  )
}

function EvidenceBody({ data }: { data: GraphEvidenceResponse }) {
  const state = evidenceState(data.evidence_state)
  const relationship = data.relationship

  return (
    <div className="space-y-4 text-sm">
      <div className="flex flex-wrap items-center gap-2">
        <StatusBadge label={state.label} tone={state.tone} />
        <span className="text-xs text-slate-400 dark:text-slate-500">giới hạn {data.limit}</span>
      </div>

      <div className="rounded-md border border-slate-200 bg-slate-50 p-3 dark:border-slate-700 dark:bg-slate-800/50">
        <p className="font-mono text-xs text-slate-500 dark:text-slate-400">{relationship.id}</p>
        <p className="mt-1 font-medium text-slate-800 dark:text-slate-100">
          {relationship.type}: {relationship.source} → {relationship.target}
        </p>
        <dl className="mt-2 space-y-1 text-xs text-slate-600 dark:text-slate-300">
          <Row label="Năm sự kiện" value={relationship.event_year ?? '—'} />
          <Row label="Trạng thái thời gian" value={(relationship.temporal_status ?? []).join(', ') || '—'} />
          <Row label="Trạng thái thẩm định" value={reviewStatus(relationship.review_status).label} />
          <Row label="Phạm vi thời gian" value={data.temporal_scope} />
          <Row label="Đánh giá lúc" value={formatTimestamp(data.evaluated_at)} />
        </dl>
      </div>

      {data.selected_evidence.length > 0 ? (
        <section>
          <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
            Đoạn trích được chọn ({data.selected_evidence.length})
          </h4>
          <ul className="space-y-2">
            {data.selected_evidence.map((item) => (
              <EvidenceExcerpt key={item.evidence_id} evidence={item} />
            ))}
          </ul>
        </section>
      ) : (
        <p className="text-xs text-slate-400 dark:text-slate-500">Không có đoạn trích nào được chọn.</p>
      )}

      {data.references.length > 0 ? (
        <section>
          <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
            Nguồn tham chiếu ({data.references.length})
          </h4>
          <ul className="space-y-2">
            {data.references.map((reference, index) => (
              <ReferenceItem key={`${reference.evidence_id}-${index}`} reference={reference} />
            ))}
          </ul>
          <p className="mt-2 text-xs text-slate-400 dark:text-slate-500">
            Nhiều nguồn tham chiếu không đồng nghĩa nhiều nguồn độc lập.
          </p>
        </section>
      ) : null}

      {data.evidence_issues.length > 0 ? (
        <section>
          <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
            Cảnh báo
          </h4>
          <ul className="list-inside list-disc space-y-1 text-xs text-amber-700 dark:text-amber-400">
            {data.evidence_issues.map((issue, index) => (
              <li key={index}>
                {evidenceIssueKind(issue.kind)}: {issue.detail}
              </li>
            ))}
          </ul>
        </section>
      ) : null}

      {data.limitations.length > 0 ? (
        <section>
          <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
            Giới hạn
          </h4>
          <ul className="list-inside list-disc space-y-1 text-xs text-slate-600 dark:text-slate-300">
            {data.limitations.map((limitation, index) => (
              <li key={index}>{limitation}</li>
            ))}
          </ul>
        </section>
      ) : null}
    </div>
  )
}

function EvidenceExcerpt({
  evidence,
}: {
  evidence: { evidence_id: string; excerpt: string; provenance?: unknown; review_status?: string | null }
}) {
  const provenance = evidence.provenance as
    | { url?: string | null; revision_url?: string | null; title?: string | null }
    | undefined
  const url = safeHref(provenance?.revision_url ?? provenance?.url)
  return (
    <li className="rounded-md border border-slate-200 p-3 dark:border-slate-700">
      <div className="flex items-start justify-between gap-2">
        <span className="font-mono text-[11px] text-slate-400 dark:text-slate-500">{evidence.evidence_id}</span>
        {url ? (
          <a
            href={url}
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center gap-1 text-xs text-sky-600 hover:underline dark:text-sky-400"
          >
            Mở nguồn <ExternalLink className="h-3 w-3" />
          </a>
        ) : null}
      </div>
      <p className="mt-1 whitespace-pre-wrap text-xs text-slate-700 dark:text-slate-300">{evidence.excerpt}</p>
    </li>
  )
}

function ReferenceItem({ reference }: { reference: EvidenceReference }) {
  const disposition = dispositionStatus(reference.disposition)
  const url = safeHref(reference.provenance.revision_url ?? reference.provenance.url)
  return (
    <li className="rounded-md border border-slate-200 p-3 dark:border-slate-700">
      <div className="flex flex-wrap items-center gap-2">
        <StatusBadge label={disposition.label} tone={disposition.tone} />
        {reference.temporal ? (
          <StatusBadge
            label={temporalVerdict(reference.temporal.verdict).label}
            tone={temporalVerdict(reference.temporal.verdict).tone}
          />
        ) : null}
      </div>
      <p className="mt-1.5 text-xs font-medium text-slate-700 dark:text-slate-200">
        {reference.provenance.title ?? 'Nguồn không rõ tiêu đề'}
      </p>
      <p className="mt-0.5 font-mono text-[11px] text-slate-400 dark:text-slate-500">{reference.evidence_id}</p>
      {url ? (
        <a
          href={url}
          target="_blank"
          rel="noopener noreferrer"
          className="mt-1 flex items-center gap-1 text-xs text-sky-600 hover:underline dark:text-sky-400"
        >
          Xem bản sửa đổi <ExternalLink className="h-3 w-3" />
        </a>
      ) : null}
    </li>
  )
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between gap-4">
      <dt className="text-slate-400 dark:text-slate-500">{label}</dt>
      <dd className="text-right">{value}</dd>
    </div>
  )
}
