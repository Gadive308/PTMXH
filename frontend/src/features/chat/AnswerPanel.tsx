import { ExternalLink } from 'lucide-react'

import { dispositionStatus, reviewStatus } from '@/api/status'
import type { GroundedAnswer, GraphView } from '@/api/types'
import { safeHref } from '@/lib/safeLinks'
import { StatusBadge } from '@/components/StatusBadge'

/** Citations, warnings and evidence limits for the inspect dialog. */
export function AnswerDetails({ answer, graph }: { answer: GroundedAnswer; graph: GraphView }) {
  const qualifications = answer.qualifications.filter((item) => !answer.text.includes(item))
  const limitations = answer.limitations.filter((item) => !answer.text.includes(item))
  const excerptById = new Map<string, string>()
  for (const item of graph.selected_evidence) excerptById.set(item.evidence_id, item.excerpt)

  return (
    <div className="space-y-3">
      {answer.citations.length > 0 ? (
        <div className="rounded-md border border-slate-200 bg-slate-50 p-3 dark:border-slate-700 dark:bg-slate-800/50">
          <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
            Dẫn nguồn
          </h4>
          <ol className="space-y-2">
            {answer.citations.map((citation) => {
              const reference = citation.reference
              const url = safeHref(reference.provenance.revision_url ?? reference.provenance.url)
              const disposition = dispositionStatus(reference.disposition)
              return (
                <li key={citation.marker} className="text-xs">
                  <div className="flex items-center gap-2">
                    <span className="flex h-4 w-4 shrink-0 items-center justify-center rounded-full bg-[var(--accent)] text-[10px] font-bold text-[var(--accent-fg)]">
                      {citation.marker}
                    </span>
                    <span className="min-w-0 flex-1 font-medium text-slate-700 dark:text-slate-200">
                      {reference.provenance.title ?? 'Nguồn'}
                    </span>
                    <span className="shrink-0 whitespace-nowrap">
                      <StatusBadge label={disposition.label} tone={disposition.tone} />
                    </span>
                  </div>
                  <div className="mt-1 flex flex-wrap items-center gap-2 pl-6 text-[11px] text-slate-500 dark:text-slate-400">
                    <span>{reviewStatus(reference.review_status).label}</span>
                    {url ? (
                      <a
                        href={url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="flex items-center gap-1 text-[var(--accent)] hover:underline"
                      >
                        Bản sửa đổi <ExternalLink className="h-3 w-3" />
                      </a>
                    ) : null}
                  </div>
                  {excerptById.has(reference.evidence_id) ? (
                    <p className="mt-1 whitespace-pre-wrap pl-6 text-[11px] text-slate-600 dark:text-slate-400">
                      “{excerptById.get(reference.evidence_id)}”
                    </p>
                  ) : null}
                </li>
              )
            })}
          </ol>
        </div>
      ) : null}

      {qualifications.length > 0 ? (
        <Warnings title="Lưu ý" items={qualifications} tone="amber" />
      ) : null}

      {limitations.length > 0 ? (
        <Warnings title="Giới hạn" items={limitations} tone="slate" />
      ) : null}

      {graph.evidence_limits.length > 0 ? (
        <Warnings title="Giới hạn chứng cứ" items={graph.evidence_limits} tone="amber" />
      ) : null}

      {graph.evidence_issues.length > 0 ? (
        <Warnings
          title="Cảnh báo chứng cứ"
          items={graph.evidence_issues.map((issue) => `${issue.kind}: ${issue.detail}`)}
          tone="amber"
        />
      ) : null}
    </div>
  )
}

function Warnings({ title, items, tone }: { title: string; items: string[]; tone: 'amber' | 'slate' }) {
  const color =
    tone === 'amber'
      ? 'text-amber-700 border-amber-200 bg-amber-50 dark:text-amber-300 dark:border-amber-800 dark:bg-amber-950/40'
      : 'text-slate-600 border-slate-200 bg-slate-50 dark:text-slate-300 dark:border-slate-700 dark:bg-slate-800/50'
  return (
    <div className={`rounded-md border p-3 ${color}`}>
      <h4 className="mb-1 text-xs font-semibold uppercase tracking-wide">{title}</h4>
      <ul className="list-inside list-disc space-y-1 text-xs">
        {items.map((item, index) => (
          <li key={index}>{item}</li>
        ))}
      </ul>
    </div>
  )
}
