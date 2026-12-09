import { createContext, useContext } from 'react'

import { useConversations } from '@/features/chat/useConversations'

type ChatState = ReturnType<typeof useConversations>

const ChatContext = createContext<ChatState | null>(null)

export function ChatProvider({ children }: { children: React.ReactNode }) {
  const value = useConversations()
  return <ChatContext.Provider value={value}>{children}</ChatContext.Provider>
}

export function useChatState(): ChatState {
  const context = useContext(ChatContext)
  if (!context) throw new Error('useChatState must be used within a ChatProvider')
  return context
}
