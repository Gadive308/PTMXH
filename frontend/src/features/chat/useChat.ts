import { useRef, useState } from 'react'
import { api } from '../../api/client'
import type { ChatResponse } from '../../api/client'

export type ChatTurn = {
  id: string
  question: string
  response?: ChatResponse
  error?: string
}

export type Conversation = {
  id: string
  title: string
  turns: ChatTurn[]
  activeTurnId: string | null
}

function createConversation(): Conversation {
  return {
    id: crypto.randomUUID(),
    title: 'Hội thoại mới',
    turns: [],
    activeTurnId: null,
  }
}

export function useChat() {
  const [conversations, setConversations] = useState(
    () => [createConversation()],
  )

  const [activeId, setActiveId] = useState(
    () => conversations[0].id,
  )

  const [pending, setPending] = useState(false)
  const inFlight = useRef(false)

  const conversation =
    conversations.find((item) => item.id === activeId)
    ?? conversations[0]

  function newConversation() {
    const next = createConversation()

    setConversations((old) => [next, ...old])
    setActiveId(next.id)
  }

  function selectConversation(id: string) {
    setActiveId(id)
  }

  function selectTurn(turnId: string) {
    setConversations((old) =>
      old.map((item) =>
        item.id === conversation.id
          ? { ...item, activeTurnId: turnId }
          : item,
      ),
    )
  }

  async function send(input: string) {
    const question = input.trim()

    if (
      !question ||
      question.length > 2000 ||
      inFlight.current
    ) return

    const sessionId = conversation.id
    const turnId = crypto.randomUUID()

    inFlight.current = true
    setPending(true)

    setConversations((old) =>
      old.map((item) =>
        item.id === sessionId
          ? {
              ...item,
              title: item.turns.length === 0
                ? question.slice(0, 60)
                : item.title,
              activeTurnId: turnId,
              turns: [...item.turns, { id: turnId, question }],
            }
          : item,
      ),
    )

    function complete(update: Partial<ChatTurn>) {
      setConversations((old) =>
        old.map((item) =>
          item.id === sessionId
            ? {
                ...item,
                turns: item.turns.map((turn) =>
                  turn.id === turnId
                    ? { ...turn, ...update }
                    : turn,
                ),
              }
            : item,
        ),
      )
    }

    try {
      const response = await api.chat(sessionId, question)
      complete({ response })
    } catch (error) {
      complete({
        error: error instanceof Error
          ? error.message
          : 'Không thể kết nối backend.',
      })
    } finally {
      inFlight.current = false
      setPending(false)
    }
  }

  return {
    conversations,
    conversation,
    pending,
    send,
    newConversation,
    selectConversation,
    selectTurn,
  }
}