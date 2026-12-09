/**
 * Vietnamese labels for backend statuses and flags.
 * These map domain values to display text only; no facts are invented here.
 */

export type Tone = 'success' | 'warning' | 'error' | 'info' | 'neutral'

interface StatusInfo {
  label: string
  tone: Tone
}

const ANSWER_STATUS: Record<string, StatusInfo> = {
  success: { label: 'Trả lời thành công', tone: 'success' },
  empty: { label: 'Không có kết quả phù hợp', tone: 'neutral' },
  unsupported_operation: { label: 'Câu hỏi ngoài phạm vi hỗ trợ', tone: 'neutral' },
  deferred_analytics: { label: 'Chức năng phân tích chưa khả dụng', tone: 'neutral' },
  resource_limit: { label: 'Chạm giới hạn tài nguyên', tone: 'warning' },
  insufficient_context_budget: { label: 'Vượt ngân sách ngữ cảnh', tone: 'warning' },
  insufficient_evidence: { label: 'Chưa đủ chứng cứ', tone: 'warning' },
  insufficient_temporal_evidence: { label: 'Chưa đủ chứng cứ về thời gian', tone: 'warning' },
  entity_not_found: { label: 'Chưa tìm thấy thực thể', tone: 'neutral' },
  ambiguous_entity: { label: 'Thực thể mơ hồ, cần làm rõ', tone: 'warning' },
  missing_reference: { label: 'Cần nêu rõ thực thể', tone: 'info' },
  clarification_required: { label: 'Cần làm rõ câu hỏi', tone: 'info' },
  invalid_plan: { label: 'Truy vấn chưa hợp lệ', tone: 'neutral' },
  stage_error: { label: 'Hệ thống chưa hoàn thành yêu cầu', tone: 'error' },
  database_error: { label: 'Lỗi đọc dữ liệu', tone: 'error' },
}

const EVIDENCE_STATE: Record<string, StatusInfo> = {
  available: { label: 'Chứng cứ khả dụng', tone: 'success' },
  partial: { label: 'Chứng cứ một phần', tone: 'warning' },
  unavailable: { label: 'Chứng cứ không khả dụng', tone: 'warning' },
  empty: { label: 'Không có chứng cứ', tone: 'neutral' },
  not_applicable: { label: 'Không áp dụng chứng cứ', tone: 'neutral' },
}

const REVIEW_STATUS: Record<string, StatusInfo> = {
  accepted_rule_unreviewed: { label: 'Chưa thẩm định độc lập', tone: 'warning' },
}

const DISPOSITION: Record<string, StatusInfo> = {
  selected: { label: 'Được chọn', tone: 'success' },
  duplicate: { label: 'Trùng lặp', tone: 'neutral' },
  same_article: { label: 'Cùng bài viết', tone: 'neutral' },
  selection_limit: { label: 'Vượt giới hạn chọn', tone: 'warning' },
  inconsistent_binding: { label: 'Liên kết không nhất quán', tone: 'warning' },
}

const EVIDENCE_ISSUE_KIND: Record<string, string> = {
  missing: 'Thiếu chứng cứ',
  malformed: 'Chứng cứ sai định dạng',
  inconsistent: 'Không nhất quán',
  temporal_conflict: 'Xung đột thời gian',
  incomplete_provenance: 'Nguồn gốc không đầy đủ',
  limit: 'Vượt giới hạn',
  lookup_error: 'Lỗi tra cứu chứng cứ',
}

const TEMPORAL_VERDICT: Record<string, StatusInfo> = {
  supported: { label: 'Được hỗ trợ', tone: 'success' },
  excluded: { label: 'Bị loại trừ', tone: 'error' },
  uncertain: { label: 'Không chắc chắn', tone: 'warning' },
}

export function answerStatus(status: string): StatusInfo {
  return ANSWER_STATUS[status] ?? { label: status, tone: 'neutral' }
}

export function evidenceState(state: string): StatusInfo {
  return EVIDENCE_STATE[state] ?? { label: state, tone: 'neutral' }
}

export function reviewStatus(status: string | null): StatusInfo {
  if (!status) return { label: 'Chưa xác định', tone: 'neutral' }
  return REVIEW_STATUS[status] ?? { label: status, tone: 'neutral' }
}

export function dispositionStatus(disposition: string): StatusInfo {
  return DISPOSITION[disposition] ?? { label: disposition, tone: 'neutral' }
}

export function evidenceIssueKind(kind: string): string {
  return EVIDENCE_ISSUE_KIND[kind] ?? kind
}

export function temporalVerdict(verdict: string): StatusInfo {
  return TEMPORAL_VERDICT[verdict] ?? { label: verdict, tone: 'neutral' }
}
