import { useCallback, useEffect, useMemo, useState } from 'react'

import { isApiError } from '@/api/client'
import { postChat, postResetSession } from '@/api/endpoints'
import {
  deriveTitle,
  loadConversations,
  newMessageId,
  newSessionId,
  saveConversations,
  truncateConversation,
} from '@/lib/session'
import type { AssistantMessage, Conversation, ErrorMessage, UserMessage } from '@/lib/session'

interface Draft {
  sessionId: string
  createdAt: number
}

export function useConversations() {
  const [conversations, setConversations] = useState<Conversation[]>(() => loadConversations())
  const [activeId, setActiveId] = useState<string | null>(null)
  // Every new page load starts on an empty (draft) conversation.
  const [draft, setDraft] = useState<Draft | null>(() => ({
    sessionId: newSessionId(),
    createdAt: Date.now(),
  }))
  const [sending, setSending] = useState(false)

  useEffect(() => {
    saveConversations(conversations)
  }, [conversations])

  const active = useMemo<Conversation | null>(() => {
    if (draft) {
      return {
        sessionId: draft.sessionId,
        title: '',
        createdAt: draft.createdAt,
        updatedAt: draft.createdAt,
        messages: [],
      }
    }
    return conversations.find((c) => c.sessionId === activeId) ?? conversations[0] ?? null
  }, [conversations, activeId, draft])

  const isDraft = draft !== null
  const isEmpty = !active || active.messages.length === 0

  const create = useCallback(() => {
    // Already on an empty conversation (draft or persisted): do nothing.
    if (draft || (active && active.messages.length === 0)) return
    setDraft({ sessionId: newSessionId(), createdAt: Date.now() })
    setActiveId(null)
  }, [draft, active])

  const select = useCallback((sessionId: string) => {
    setDraft(null)
    setActiveId(sessionId)
  }, [])

  const remove = useCallback(
    (sessionId: string) => {
      const remaining = conversations.filter((c) => c.sessionId !== sessionId)
      setConversations(remaining)
      setActiveId((current) => (current === sessionId ? (remaining[0]?.sessionId ?? null) : current))
      if (remaining.length === 0) {
        setDraft({ sessionId: newSessionId(), createdAt: Date.now() })
      }
      void postResetSession({ session_id: sessionId }).catch(() => {})
    },
    [conversations],
  )

  const update = useCallback((sessionId: string, updater: (c: Conversation) => Conversation) => {
    setConversations((prev) =>
      prev.map((c) => (c.sessionId === sessionId ? truncateConversation(updater(c)) : c)),
    )
  }, [])

  const send = useCallback(
    async (question: string) => {
      const trimmed = question.trim()
      if (!trimmed || sending) return

      let sessionId: string
      if (draft) {
        sessionId = draft.sessionId
        const conversation: Conversation = {
          sessionId,
          title: deriveTitle(trimmed),
          createdAt: draft.createdAt,
          updatedAt: Date.now(),
          messages: [],
        }
        // Commit the draft into the persisted list on the first prompt.
        setConversations((prev) => [conversation, ...prev].slice(0, 10))
        setActiveId(sessionId)
        setDraft(null)
      } else if (active) {
        sessionId = active.sessionId
      } else {
        return
      }

      const userMessage: UserMessage = {
        id: newMessageId(),
        role: 'user',
        question: trimmed,
        sentAt: Date.now(),
      }

      update(sessionId, (c) => ({
        ...c,
        title: c.messages.length === 0 ? deriveTitle(trimmed) : c.title,
        updatedAt: Date.now(),
        messages: [...c.messages, userMessage],
      }))

      setSending(true)
      const startedAt = Date.now()
      try {
        const response = await postChat({ session_id: sessionId, question: trimmed })
        const assistantMessage: AssistantMessage = {
          id: newMessageId(),
          role: 'assistant',
          question: response.question,
          resolvedQuestion: response.resolved_question,
          answer: response.answer,
          graph: response.graph,
          latencyMs: Date.now() - startedAt,
          receivedAt: Date.now(),
        }
        update(sessionId, (c) => ({
          ...c,
          updatedAt: Date.now(),
          messages: [...c.messages, assistantMessage],
        }))
      } catch (error) {
        const errorMessage: ErrorMessage = {
          id: newMessageId(),
          role: 'error',
          question: trimmed,
          message: errorMessageText(error),
          sentAt: Date.now(),
        }
        update(sessionId, (c) => ({
          ...c,
          updatedAt: Date.now(),
          messages: [...c.messages, errorMessage],
        }))
      } finally {
        setSending(false)
      }
    },
    [active, draft, sending, update],
  )

  const retry = useCallback(
    (question: string) => {
      void send(question)
    },
    [send],
  )

  const regenerate = useCallback(
    (messageId: string) => {
      if (!active || sending) return
      const target = active.messages.find((message) => message.id === messageId)
      if (!target || target.role !== 'assistant') return
      const sessionId = active.sessionId
      const question = target.question

      setSending(true)
      void (async () => {
        const startedAt = Date.now()
        try {
          const response = await postChat({ session_id: sessionId, question })
          const assistantMessage: AssistantMessage = {
            id: newMessageId(),
            role: 'assistant',
            question: response.question,
            resolvedQuestion: response.resolved_question,
            answer: response.answer,
            graph: response.graph,
            latencyMs: Date.now() - startedAt,
            receivedAt: Date.now(),
          }
          update(sessionId, (c) => ({
            ...c,
            updatedAt: Date.now(),
            messages: c.messages.map((message) =>
              message.id === messageId ? assistantMessage : message,
            ),
          }))
        } catch (error) {
          const errorMessage: ErrorMessage = {
            id: newMessageId(),
            role: 'error',
            question,
            message: errorMessageText(error),
            sentAt: Date.now(),
          }
          update(sessionId, (c) => ({
            ...c,
            updatedAt: Date.now(),
            messages: c.messages.map((message) =>
              message.id === messageId ? errorMessage : message,
            ),
          }))
        } finally {
          setSending(false)
        }
      })()
    },
    [active, sending, update],
  )

  return {
    conversations,
    active,
    isDraft,
    isEmpty,
    sending,
    create,
    select,
    remove,
    send,
    retry,
    regenerate,
  }
}

function errorMessageText(error: unknown): string {
  if (isApiError(error)) {
    return error.message
  }
  return 'Đã xảy ra lỗi không xác định khi gửi câu hỏi.'
}
