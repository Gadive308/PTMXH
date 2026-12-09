import type { GroundedAnswer, GraphView } from '@/api/types'

export type Role = 'user' | 'assistant' | 'error'

export interface BaseMessage {
  id: string
  role: Role
}

export interface UserMessage extends BaseMessage {
  role: 'user'
  question: string
  sentAt: number
}

export interface AssistantMessage extends BaseMessage {
  role: 'assistant'
  /** The user question this message answers (echoed from the backend). */
  question: string
  resolvedQuestion: string
  answer: GroundedAnswer
  graph: GraphView
  latencyMs: number
  receivedAt: number
}

export interface ErrorMessage extends BaseMessage {
  role: 'error'
  /** The question that failed, so the user can retry it. */
  question: string
  message: string
  sentAt: number
}

export type ChatMessage = UserMessage | AssistantMessage | ErrorMessage

export interface Conversation {
  /** Backend session id. Reused for follow-up questions. */
  sessionId: string
  title: string
  createdAt: number
  updatedAt: number
  messages: ChatMessage[]
}

const STORAGE_KEY = 'vnbizgraph.conversations.v1'
const MAX_CONVERSATIONS = 10
const MAX_MESSAGES = 60

export function newSessionId(): string {
  return typeof crypto !== 'undefined' && 'randomUUID' in crypto
    ? crypto.randomUUID()
    : `session-${Date.now()}-${Math.random().toString(16).slice(2)}`
}

export function newMessageId(): string {
  return newSessionId()
}

export function createConversation(): Conversation {
  const now = Date.now()
  return {
    sessionId: newSessionId(),
    title: 'Hội thoại mới',
    createdAt: now,
    updatedAt: now,
    messages: [],
  }
}

/** Derive a short title from the first user question. */
export function deriveTitle(question: string): string {
  const normalized = question.replace(/\s+/g, ' ').trim()
  return normalized.length > 60 ? `${normalized.slice(0, 60)}…` : normalized
}

export function loadConversations(): Conversation[] {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY)
    if (!raw) return []
    const parsed = JSON.parse(raw)
    return Array.isArray(parsed) ? (parsed as Conversation[]) : []
  } catch {
    return []
  }
}

export function saveConversations(conversations: Conversation[]): boolean {
  try {
    const trimmed = conversations.slice(0, MAX_CONVERSATIONS)
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(trimmed))
    return true
  } catch {
    // Storage may be full; the app keeps working in memory.
    return false
  }
}

export function truncateConversation(conversation: Conversation): Conversation {
  if (conversation.messages.length <= MAX_MESSAGES) return conversation
  return { ...conversation, messages: conversation.messages.slice(-MAX_MESSAGES) }
}
