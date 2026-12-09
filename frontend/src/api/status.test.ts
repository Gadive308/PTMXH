import { describe, expect, it } from 'vitest'

import { answerStatus, dispositionStatus, evidenceState, reviewStatus } from '@/api/status'

describe('answerStatus', () => {
  it('maps success', () => {
    expect(answerStatus('success').tone).toBe('success')
  })
  it('maps clarification to info', () => {
    expect(answerStatus('clarification_required').tone).toBe('info')
  })
  it('maps insufficient_evidence to warning', () => {
    expect(answerStatus('insufficient_evidence').tone).toBe('warning')
  })
  it('falls back to the raw value', () => {
    expect(answerStatus('unknown_status').label).toBe('unknown_status')
  })
})

describe('reviewStatus', () => {
  it('warns for accepted_rule_unreviewed', () => {
    expect(reviewStatus('accepted_rule_unreviewed').tone).toBe('warning')
  })
  it('handles null', () => {
    expect(reviewStatus(null).tone).toBe('neutral')
  })
})

describe('evidenceState and disposition', () => {
  it('maps evidence states', () => {
    expect(evidenceState('available').tone).toBe('success')
    expect(evidenceState('partial').tone).toBe('warning')
  })
  it('maps dispositions', () => {
    expect(dispositionStatus('selected').tone).toBe('success')
    expect(dispositionStatus('selection_limit').tone).toBe('warning')
  })
})
