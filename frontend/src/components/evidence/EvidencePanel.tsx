import { safeWikipediaUrl } from '../../utils/safeWikipediaUrl'
import { ExternalLink } from 'lucide-react'
import type { ChatResponse } from '../../api/client'

export function EvidencePanel({
  response,
  relationshipId,
}: {
  response: ChatResponse
  relationshipId: string | null
}) {
  const graph = response.graph

  const items = graph.selected_evidence.filter(
    (item) => !relationshipId ||
      item.relationship_id === relationshipId,
  )

  const citations = response.answer.citations ?? []

  return (
    <section className="evidence-panel">
      <div className="section-heading">
        <h3>Chứng cứ</h3>
        <span>{items.length}</span>
      </div>

      <p className="muted small-text">
        Trạng thái: {graph.evidence_state}
        {' · '}
        {graph.references.length} tham chiếu
      </p>

      {relationshipId && (
        <p className="technical-id">
          Cạnh đang chọn: {relationshipId}
        </p>
      )}

      {!items.length && (
        <p className="muted small-text">
          Không có đoạn chứng cứ được chọn cho phạm vi này.
        </p>
      )}

      {items.map((item) => {
        const citation = citations.find(
          (value) =>
            value.reference.evidence_id === item.evidence_id,
        )

        const url = safeWikipediaUrl(
          item.provenance?.revision_url ||
          item.provenance?.url ||
          item.source,
        )

        return (
          <article className="evidence-item" key={item.evidence_id}>
            <div className="section-heading">
              <strong>
                {citation ? `[${citation.marker}] ` : ''}
                {item.provenance?.title || 'Wikipedia'}
              </strong>

              {url && (
                <a
                  href={url}
                  target="_blank"
                  rel="noopener noreferrer"
                  aria-label="Mở nguồn Wikipedia"
                >
                  <ExternalLink size={15} />
                </a>
              )}
            </div>

            <p>{item.text || item.excerpt}</p>

            <details>
              <summary>Đoạn trích gốc và provenance</summary>
              <pre>{item.excerpt}</pre>

              <dl className="evidence-metadata">
                <dt>Ngôn ngữ</dt>
                <dd>{item.provenance?.language ?? 'Không rõ'}</dd>

                <dt>Revision</dt>
                <dd>{item.provenance?.revision_id ?? 'Không rõ'}</dd>

                <dt>Thời gian revision</dt>
                <dd>
                  {item.provenance?.revision_timestamp ?? 'Không rõ'}
                </dd>

                <dt>Vị trí trích xuất</dt>
                <dd>{item.provenance?.locator ?? 'Không rõ'}</dd>

                <dt>Review status</dt>
                <dd>{item.review_status ?? 'Không rõ'}</dd>
              </dl>
            </details>

            {item.review_status === 'accepted_rule_unreviewed' && (
              <span className="warning-text small-text">
                Chưa được thẩm định độc lập.
              </span>
            )}
          </article>
        )
      })}

      {!!graph.evidence_issues.length && (
        <details className="warning-text small-text">
          <summary>
            Vấn đề chứng cứ ({graph.evidence_issues.length})
          </summary>

          {graph.evidence_issues.map((issue, index) => (
            <p key={index}>{issue.kind}: {issue.detail}</p>
          ))}
        </details>
      )}

      {!!graph.evidence_limits.length && (
        <p className="warning-text small-text">
          Giới hạn: {graph.evidence_limits.join(', ')}
        </p>
      )}
    </section>
  )
}