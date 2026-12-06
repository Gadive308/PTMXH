import type { GraphEvidenceResponse } from '../../api/client'
import { safeWikipediaUrl } from '../../utils/safeWikipediaUrl'

type Provenance = GraphEvidenceResponse['references'][number]['provenance']

function Source({ data, fallback }: { data?: Provenance, fallback?: string }) {
  const url = safeWikipediaUrl(data?.revision_url) ?? safeWikipediaUrl(data?.url) ?? safeWikipediaUrl(fallback)
  const title = data?.title || fallback || 'Nguồn chưa xác định'
  return url ? <a href={url} target="_blank" rel="noopener noreferrer">{title} ↗</a> : <span>{title}</span>
}

export function RelationshipEvidence({ data }: { data: GraphEvidenceResponse }) {
  const edge = data.relationship
  return (
    <section className="explorer-evidence">
      <h3>Chứng cứ</h3>
      <dl className="explorer-metadata">
        <dt>Trạng thái</dt><dd>{data.evidence_state}</dd>
        <dt>Thẩm định cạnh</dt><dd>{edge.review_status ?? 'Không rõ'}</dd>
        {edge.event_year && <><dt>Năm sự kiện</dt><dd>{edge.event_year}</dd></>}
        {!!edge.temporal_status?.length && <><dt>Thời gian</dt><dd>{edge.temporal_status.join(', ')}</dd></>}
      </dl>
      {edge.review_status === 'accepted_rule_unreviewed' &&
        <p className="warning-text">Quan hệ trích xuất chưa được thẩm định độc lập.</p>}
      {!data.selected_evidence.length && <p>Chưa có đoạn chứng cứ được chọn cho quan hệ này.</p>}
      {data.selected_evidence.map(item => {
        const reference = data.references.find(ref => ref.evidence_id === item.evidence_id)
        const provenance = item.provenance ?? reference?.provenance
        return <article key={item.evidence_id} className="evidence-item">
          <Source data={provenance} fallback={item.source} />
          <blockquote>{item.text || item.excerpt}</blockquote>
          <details>
            <summary>Chi tiết trích xuất</summary>
            {item.text && item.excerpt && item.text !== item.excerpt && <p>{item.excerpt}</p>}
            <dl className="explorer-metadata">
              <dt>ID chứng cứ</dt><dd>{item.evidence_id}</dd>
              <dt>Thẩm định</dt><dd>{item.review_status ?? reference?.review_status ?? 'Không rõ'}</dd>
              <dt>Ngôn ngữ</dt><dd>{provenance?.language ?? 'Không rõ'}</dd>
              <dt>ID phiên bản</dt><dd>{provenance?.revision_id ?? 'Không rõ'}</dd>
              <dt>Ngày phiên bản</dt><dd>{provenance?.revision_timestamp ?? 'Không rõ'}</dd>
              <dt>Vị trí</dt><dd>{provenance?.locator ?? 'Không rõ'}</dd>
              {provenance?.method && <><dt>Phương pháp</dt><dd>{provenance.method}</dd></>}
            </dl>
          </details>
        </article>
      })}
      <details><summary>Tham chiếu ({data.references.length})</summary>
        <ul>{data.references.map(ref => <li key={ref.evidence_id}>
          <Source data={ref.provenance} /> · {ref.disposition} · {ref.evidence_id}
        </li>)}</ul>
      </details>
      {data.evidence_issues.map((issue, index) => <p key={index} className="warning-text">{issue.kind} · {issue.detail}</p>)}
      {data.edge_evidence.map(info => <div key={info.relationship_id} className="warning-text">
        {info.unlisted_reference_count > 0 && <p>Còn {info.unlisted_reference_count} tham chiếu chưa liệt kê.</p>}
        {!!info.unresolved_ids.length && <p>Chưa đối chiếu được {info.unresolved_ids.length} mã chứng cứ.</p>}
      </div>)}
      {!!data.limitations.length && <div className="warning-text"><h3>Giới hạn chứng cứ</h3>
        <ul>{data.limitations.map(note => <li key={note}>{note}</li>)}</ul>
      </div>}
    </section>
  )
}

