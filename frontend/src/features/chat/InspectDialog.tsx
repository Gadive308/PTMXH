import { motion } from 'framer-motion'
import { X } from 'lucide-react'
import { useEffect, useLayoutEffect, useRef, useState } from 'react'

import { answerStatus } from '@/api/status'
import { StatusBadge } from '@/components/StatusBadge'
import { useMediaQuery } from '@/lib/useMediaQuery'
import type { AssistantMessage } from '@/lib/session'
import { AnswerDetails } from './AnswerPanel'
import { ChatGraphPanel } from './ChatGraphPanel'

const MAX_CARD_WIDTH = 1320

export function InspectDialog({
  message,
  onClose,
}: {
  message: AssistantMessage
  onClose: () => void
}) {
  const isDesktop = useMediaQuery('(min-width: 1024px)')
  const cardAreaRef = useRef<HTMLDivElement>(null)
  const [available, setAvailable] = useState<{ width: number; height: number } | null>(null)

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onClose()
    }
    document.addEventListener('keydown', onKeyDown)
    return () => document.removeEventListener('keydown', onKeyDown)
  }, [onClose])

  // Largest 4:3 (landscape) rectangle that still fits the chat area.
  useLayoutEffect(() => {
    const element = cardAreaRef.current
    if (!element) return
    const measure = () => {
      const width = element.clientWidth
      const height = element.clientHeight
      if (width <= 0 || height <= 0) return
      const cardWidth = Math.min(width, MAX_CARD_WIDTH, (height * 4) / 3)
      setAvailable({
        width: Math.round(cardWidth),
        height: Math.round((cardWidth * 3) / 4),
      })
    }
    measure()
    const observer = new ResizeObserver(measure)
    observer.observe(element)
    return () => observer.disconnect()
  }, [isDesktop])

  const cardStyle =
    isDesktop && available ? { width: available.width, height: available.height } : undefined

  const status = answerStatus(message.answer.status)
  const coverage = message.answer.coverage ?? message.graph.coverage

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      transition={{ duration: 0.16, ease: 'easeOut' }}
      role="dialog"
      aria-modal="true"
      aria-label="Inspect câu trả lời"
      className="fixed inset-0 z-50 lg:absolute lg:z-30"
    >
      <div
        className="absolute inset-0 bg-slate-950/25 backdrop-blur-[2px]"
        onClick={onClose}
        aria-hidden="true"
      />

      <div className="absolute inset-0 flex items-center justify-center p-0 lg:p-4" onClick={onClose}>
        <div ref={cardAreaRef} className="flex h-full w-full items-center justify-center">
          <motion.div
            initial={{ opacity: 0, y: 12, scale: 0.99 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 10, scale: 0.99 }}
            transition={{ duration: 0.18, ease: 'easeOut' }}
            style={cardStyle}
            onClick={(event) => event.stopPropagation()}
            className="relative flex h-full w-full flex-col overflow-hidden bg-[var(--surface)] shadow-2xl lg:rounded-2xl lg:border lg:border-slate-200 dark:border-slate-700"
          >
            <header className="flex shrink-0 items-center gap-2 border-b border-slate-200 px-3 py-2 dark:border-slate-800">
              <span className="shrink-0">
                <StatusBadge label={status.label} tone={status.tone} />
              </span>
              <div className="flex min-w-0 flex-1 flex-wrap items-center gap-x-2 gap-y-0.5 text-[11px] text-slate-500 dark:text-slate-400">
                {coverage ? (
                  <>
                    <span>Đường truy xuất: {coverage.retrieved_paths}</span>
                    <span aria-hidden="true" className="text-slate-300 dark:text-slate-600">
                      ·
                    </span>
                    <span>Đường được hỗ trợ: {coverage.supported_paths}</span>
                    {coverage.uncertain_paths.length > 0 ? (
                      <>
                        <span aria-hidden="true" className="text-slate-300 dark:text-slate-600">
                          ·
                        </span>
                        <span>Đường không chắc chắn: {coverage.uncertain_paths.length}</span>
                      </>
                    ) : null}
                    <span aria-hidden="true" className="text-slate-300 dark:text-slate-600">
                      ·
                    </span>
                  </>
                ) : null}
                <span>
                  Ngữ cảnh mô hình: {message.graph.context_truncated ? 'đã cắt bớt' : 'đầy đủ'}
                </span>
                <span aria-hidden="true" className="text-slate-300 dark:text-slate-600">
                  ·
                </span>
                <span>{Math.round(message.latencyMs)} ms</span>
              </div>
              <button
                type="button"
                onClick={onClose}
                aria-label="Đóng inspect"
                title="Đóng inspect"
                className="ml-auto flex h-8 w-8 shrink-0 items-center justify-center rounded-md text-slate-500 hover:bg-[var(--accent-soft)] hover:text-slate-700 dark:text-slate-400 dark:hover:text-slate-200"
              >
                <X className="h-4 w-4" />
              </button>
            </header>

            <div className="flex min-h-0 flex-1 flex-col overflow-y-auto lg:flex-row lg:overflow-hidden">
              <div className="h-[65vh] min-h-0 shrink-0 border-b border-slate-200 dark:border-slate-800 lg:h-full lg:min-w-0 lg:flex-1 lg:border-b-0 lg:border-r">
                <ChatGraphPanel graph={message.graph} />
              </div>

              <aside className="thin-scrollbar min-h-0 p-4 lg:w-[340px] lg:shrink-0 lg:overflow-y-auto xl:w-[380px] 2xl:w-[420px]">
                <h3 className="mb-1 text-[11px] font-semibold uppercase tracking-wide text-slate-400 dark:text-slate-500">
                  Câu hỏi
                </h3>
                <p className="mb-3 text-xs text-slate-500 dark:text-slate-400">{message.question}</p>
                {message.resolvedQuestion && message.resolvedQuestion !== message.question ? (
                  <p className="mb-3 text-xs italic text-slate-400 dark:text-slate-500">
                    Hiểu là: {message.resolvedQuestion}
                  </p>
                ) : null}

                <h3 className="mb-1 text-[11px] font-semibold uppercase tracking-wide text-slate-400 dark:text-slate-500">
                  Câu trả lời
                </h3>
                <p className="mb-3 whitespace-pre-wrap rounded-md border border-slate-200 bg-slate-50 p-3 text-sm leading-relaxed text-slate-700 dark:border-slate-700 dark:bg-slate-800/50 dark:text-slate-200">
                  {message.answer.text}
                </p>

                <AnswerDetails answer={message.answer} graph={message.graph} />
              </aside>
            </div>
          </motion.div>
        </div>
      </div>
    </motion.div>
  )
}
