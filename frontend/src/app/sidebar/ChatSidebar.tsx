import { useChatState } from '@/app/ChatContext'
import { ConversationList } from '@/features/chat/ConversationList'

export function ChatSidebar({ onNavigate }: { onNavigate?: () => void } = {}) {
  const { conversations, active, create, select, remove } = useChatState()
  return (
    <ConversationList
      conversations={conversations}
      activeId={active?.sessionId ?? null}
      onSelect={(id) => {
        select(id)
        onNavigate?.()
      }}
      onCreate={() => {
        create()
        onNavigate?.()
      }}
      onDelete={remove}
    />
  )
}
