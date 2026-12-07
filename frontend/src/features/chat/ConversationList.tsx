import { SquarePen, Trash2 } from 'lucide-react'

import type { Conversation } from '@/lib/session'
import { formatTimestamp } from '@/lib/format'

export function ConversationList({
  conversations,
  activeId,
  onSelect,
  onCreate,
  onDelete,
}: {
  conversations: Conversation[]
  activeId: string | null
  onSelect: (id: string) => void
  onCreate: () => void
  onDelete: (id: string) => void
}) {
  return (
    <div className="flex h-full flex-col">
      <div className="p-2">
        <button
          type="button"
          onClick={onCreate}
          className="flex w-full items-center gap-2.5 rounded-lg px-2 py-2 text-left text-sm font-medium text-slate-700 hover:bg-[var(--accent-soft)] dark:text-slate-200"
        >
          <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-slate-200 text-slate-500 dark:border-slate-700 dark:text-slate-300">
            <SquarePen className="h-4 w-4" />
          </span>
          Hội thoại mới
        </button>
      </div>

      <ul className="thin-scrollbar min-h-0 flex-1 overflow-y-auto px-2 pb-2">
        {conversations.length === 0 ? (
          <li className="px-2 py-6 text-center text-sm text-slate-400 dark:text-slate-500">
            Chưa có hội thoại nào
          </li>
        ) : (
          conversations.map((conversation) => (
            <li key={conversation.sessionId} className="mb-1">
              <button
                type="button"
                onClick={() => onSelect(conversation.sessionId)}
                className={`group flex w-full items-start justify-between gap-2 rounded-md px-2 py-2 text-left ${
                  conversation.sessionId === activeId
                    ? 'bg-[var(--accent-soft)]'
                    : 'hover:bg-[var(--accent-soft)]'
                }`}
              >
                <span className="min-w-0">
                  <span className="block truncate text-sm font-medium text-slate-700 dark:text-slate-200">
                    {conversation.title}
                  </span>
                  <span className="block text-[11px] text-slate-400 dark:text-slate-500">
                    {formatTimestamp(new Date(conversation.updatedAt).toISOString())}
                  </span>
                </span>
                <span
                  role="button"
                  tabIndex={0}
                  aria-label="Xóa hội thoại"
                  onClick={(event) => {
                    event.stopPropagation()
                    onDelete(conversation.sessionId)
                  }}
                  onKeyDown={(event) => {
                    if (event.key === 'Enter' || event.key === ' ') {
                      event.stopPropagation()
                      onDelete(conversation.sessionId)
                    }
                  }}
                  className="shrink-0 rounded p-1 text-slate-300 opacity-100 hover:bg-slate-200 hover:text-red-500 dark:text-slate-600 dark:hover:bg-slate-700 dark:hover:text-red-400 md:opacity-0 md:group-hover:opacity-100"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </span>
              </button>
            </li>
          ))
        )}
      </ul>
    </div>
  )
}
