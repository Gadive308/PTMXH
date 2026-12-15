import { AlertTriangle, Check, Copy, ExternalLink, RotateCcw, User } from 'lucide-react'
import { useState } from 'react'

import type { AssistantMessage, ChatMessage } from '@/lib/session'

const actionClass =
  'flex h-8 w-8 items-center justify-center rounded-md text-slate-400 transition-colors hover:bg-[var(--accent-soft)] hover:text-slate-700 disabled:cursor-not-allowed disabled:opacity-50 dark:text-slate-500 dark:hover:text-slate-200'

export function MessageList({
  messages,
  onRetry,
  onInspect,
  onRegenerate,
  model,
  busy = false,
}: {
  messages: ChatMessage[]
  onRetry: (question: string) => void
  onInspect?: (message: AssistantMessage) => void
  onRegenerate?: (messageId: string) => void
  model?: string
  busy?: boolean
}) {
  if (messages.length === 0) {
    return (
      <div className="flex h-full flex-col items-center justify-center gap-2 text-center text-slate-400 dark:text-slate-500">
        <p className="font-medium text-slate-500 dark:text-slate-400">Bắt đầu hội thoại</p>
        <p className="max-w-sm text-sm">
          Đặt câu hỏi về doanh nhân, doanh nghiệp hoặc mối quan hệ trong đồ thị tri thức.
        </p>
      </div>
    )
  }

  return (
    <div className="space-y-4">
      {messages.map((message) => (
        <MessageItem
          key={message.id}
          message={message}
          onRetry={onRetry}
          onInspect={onInspect}
          onRegenerate={onRegenerate}
          model={model}
          busy={busy}
        />
      ))}
    </div>
  )
}

function MessageItem({
  message,
  onRetry,
  onInspect,
  onRegenerate,
  model,
  busy,
}: {
  message: ChatMessage
  onRetry: (question: string) => void
  onInspect?: (message: AssistantMessage) => void
  onRegenerate?: (messageId: string) => void
  model?: string
  busy: boolean
}) {
  const [copied, setCopied] = useState(false)

  if (message.role === 'user') {
    return (
      <div className="flex justify-end">
        <div className="max-w-full rounded-2xl rounded-br-sm bg-[var(--accent)] px-4 py-2.5 text-sm text-[var(--accent-fg)]">
          {message.question}
        </div>
      </div>
    )
  }

  if (message.role === 'error') {
    return (
      <div className="flex items-start gap-2">
        <Avatar />
        <div className="max-w-full rounded-2xl rounded-bl-sm border border-red-200 bg-red-50 px-4 py-3 dark:border-red-800 dark:bg-red-950/40">
          <div className="flex items-center gap-2 text-sm font-medium text-red-700 dark:text-red-300">
            <AlertTriangle className="h-4 w-4" /> Không nhận được câu trả lời
          </div>
          <p className="mt-1 text-sm text-red-600 dark:text-red-300">{message.message}</p>
          <button
            type="button"
            onClick={() => onRetry(message.question)}
            className="mt-2 flex items-center gap-1.5 rounded border border-red-300 px-2 py-1 text-xs font-medium text-red-700 hover:bg-red-100 dark:border-red-700 dark:text-red-300 dark:hover:bg-red-900/40"
          >
            <RotateCcw className="h-3 w-3" /> Thử lại
          </button>
        </div>
      </div>
    )
  }

  const modelLine = model ? `${model} - ${message.answer.method}` : message.answer.method

  const copyAnswer = async () => {
    try {
      await navigator.clipboard.writeText(message.answer.text)
      setCopied(true)
      window.setTimeout(() => setCopied(false), 1500)
    } catch {
      // Clipboard can be unavailable (permissions/insecure context).
    }
  }

  return (
    <div className="min-w-0 max-w-full">
      <div className="mb-1 flex min-w-0 items-center gap-2">
        <Avatar />
        <p className="min-w-0 truncate text-[11px] font-medium text-slate-400 dark:text-slate-500" title={modelLine}>
          {modelLine}
        </p>
      </div>

      <div className="rounded-2xl rounded-bl-sm border border-slate-200 bg-[var(--surface)] px-4 py-3 text-sm leading-relaxed text-slate-800 dark:border-slate-800 dark:text-slate-200">
        <p className="whitespace-pre-wrap">{message.answer.text}</p>
        {message.answer.limitations.length > 0 ? (
          <div className="mt-2 border-t border-slate-200 pt-2 dark:border-slate-800">
            <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
              Giới hạn
            </p>
            <ul className="mt-0.5 list-inside list-disc space-y-0.5 text-xs text-slate-500 dark:text-slate-400">
              {message.answer.limitations.map((item, index) => (
                <li key={index}>{item}</li>
              ))}
            </ul>
          </div>
        ) : null}
      </div>

      <div className="mt-1 flex items-center gap-0.5">
        <button
          type="button"
          onClick={() => onInspect?.(message)}
          aria-label="Pop out cửa sổ inspect"
          title="Pop out"
          className={actionClass}
        >
          <ExternalLink className="h-4 w-4" />
        </button>
        <button
          type="button"
          onClick={() => onRegenerate?.(message.id)}
          disabled={busy}
          aria-label="Trả lời lại"
          title="Trả lời lại"
          className={actionClass}
        >
          <RotateCcw className="h-4 w-4" />
        </button>
        <button
          type="button"
          onClick={() => void copyAnswer()}
          aria-label={copied ? 'Đã copy câu trả lời' : 'Copy câu trả lời'}
          title={copied ? 'Đã copy' : 'Copy câu trả lời'}
          className={actionClass}
        >
          {copied ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
        </button>
      </div>
    </div>
  )
}

function Avatar() {
  return (
    <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-slate-200 text-slate-500 dark:bg-slate-800 dark:text-slate-400">
      <User className="h-4 w-4" />
    </span>
  )
}
