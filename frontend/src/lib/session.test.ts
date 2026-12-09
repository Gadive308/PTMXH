import { beforeEach, describe, expect, it } from 'vitest'

import {
  createConversation,
  deriveTitle,
  newSessionId,
  truncateConversation,
} from '@/lib/session'
import type { Conversation, UserMessage } from '@/lib/session'

describe('session helpers', () => {
  beforeEach(() => {
    window.localStorage.clear()
  })

  it('creates a conversation with a unique session id', () => {
    const a = createConversation()
    const b = createConversation()
    expect(a.sessionId).not.toBe(b.sessionId)
    expect(a.messages).toHaveLength(0)
  })

  it('generates a non-empty session id', () => {
    expect(newSessionId().length).toBeGreaterThan(0)
  })

  it('derives a title from a question', () => {
    expect(deriveTitle('Ai sáng lập BHD?')).toBe('Ai sáng lập BHD?')
    expect(deriveTitle('  câu hỏi   dài   nhiều khoảng trắng  ')).toBe('câu hỏi dài nhiều khoảng trắng')
  })

  it('truncates messages beyond the cap', () => {
    const conversation: Conversation = {
      ...createConversation(),
      messages: Array.from({ length: 70 }, (_, i): UserMessage => ({
        id: String(i),
        role: 'user',
        question: `q${i}`,
        sentAt: i,
      })),
    }
    const truncated = truncateConversation(conversation)
    expect(truncated.messages).toHaveLength(60)
  })
})
