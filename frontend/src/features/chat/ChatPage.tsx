import { AnimatePresence, motion } from 'framer-motion'
import { useEffect, useState } from 'react'

import { useChatState } from '@/app/ChatContext'
import { useHealth } from '@/app/HealthContext'
import type { AssistantMessage } from '@/lib/session'
import { Composer } from './Composer'
import { InspectDialog } from './InspectDialog'
import { MessageList } from './MessageList'
import { pickSampleQuestions } from './sampleQuestions'

function EmptyChat({
  disabled,
  sending,
  onSend,
}: {
  disabled: boolean
  sending: boolean
  onSend: (question: string) => void
}) {
  const [samples] = useState(() => pickSampleQuestions(3))

  return (
    <div className="flex min-h-full flex-col">
      <div className="flex flex-1 flex-col items-center justify-center px-4 py-10">
        <div className="w-full max-w-2xl space-y-8">
          <div className="text-center">
            <h1 className="empty-brand text-5xl font-semibold leading-tight sm:text-6xl">
              VN Biz Graph
            </h1>
            <p className="mx-auto mt-4 max-w-2xl text-sm leading-relaxed text-slate-500 dark:text-slate-400 sm:text-base">
              Hỏi đáp về doanh nhân, doanh nghiệp và các mối quan hệ trong đồ thị tri thức Việt Nam.
            </p>
          </div>

          <div className="grid gap-2 sm:grid-cols-3">
            {samples.map((question) => (
              <button
                key={question}
                type="button"
                onClick={() => onSend(question)}
                disabled={disabled || sending}
                className="rounded-xl border border-slate-200 bg-[var(--surface)] p-3 text-left text-sm text-slate-600 shadow-sm transition hover:border-slate-300 hover:shadow-md disabled:opacity-50 dark:border-slate-700 dark:text-slate-300 dark:hover:border-slate-600"
              >
                {question}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="mx-auto w-full max-w-2xl px-4 pb-6">
        <Composer disabled={disabled} sending={sending} onSend={onSend} />
      </div>
    </div>
  )
}

export function ChatPage() {
  const { active, sending, send, retry, regenerate } = useChatState()
  const { phase, data } = useHealth()
  const [inspect, setInspect] = useState<AssistantMessage | null>(null)

  const messages = active?.messages ?? []
  const isEmpty = messages.length === 0
  const chatDisabled = phase === 'offline' || phase === 'degraded'
  const contentKey = `${active?.sessionId ?? 'none'}-${isEmpty ? 'empty' : 'chat'}`

  // Switching conversations closes the inspector of the previous one.
  useEffect(() => {
    setInspect(null)
  }, [active?.sessionId])

  return (
    <div className="relative flex h-full min-w-0 flex-col overflow-hidden">
      <AnimatePresence mode="popLayout" initial={false}>
        <motion.div
          key={contentKey}
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -8 }}
          transition={{ duration: 0.12, ease: 'easeOut' }}
          className={
            isEmpty
              ? 'thin-scrollbar h-full w-full overflow-y-auto'
              : 'flex h-full w-full flex-col'
          }
        >
          {isEmpty ? (
            <EmptyChat disabled={chatDisabled} sending={sending} onSend={send} />
          ) : (
            <>
              <div className="thin-scrollbar min-h-0 flex-1 overflow-y-auto px-3 pb-2 pt-3 md:px-4">
                <div className="mx-auto w-full max-w-4xl">
                  <MessageList
                    messages={messages}
                    onRetry={retry}
                    onInspect={setInspect}
                    onRegenerate={regenerate}
                    model={data?.display_model ?? data?.model}
                    busy={sending}
                  />
                </div>
              </div>

              <section className="border-t border-slate-200 bg-slate-100/60 px-3 py-3 dark:border-slate-800 dark:bg-slate-950/40 md:px-4 md:py-4">
                <div className="mx-auto w-full max-w-4xl">
                  <Composer disabled={chatDisabled} sending={sending} onSend={send} />
                </div>
              </section>
            </>
          )}
        </motion.div>
      </AnimatePresence>

      <AnimatePresence>
        {inspect ? (
          <InspectDialog key={inspect.id} message={inspect} onClose={() => setInspect(null)} />
        ) : null}
      </AnimatePresence>
    </div>
  )
}
