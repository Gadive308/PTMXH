import { useEffect, useRef, useState } from 'react'
import { SendHorizontal } from 'lucide-react'

export function Composer({
  disabled,
  sending,
  onSend,
}: {
  disabled: boolean
  sending: boolean
  onSend: (question: string) => void
}) {
  const [value, setValue] = useState('')
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  useEffect(() => {
    if (!sending) textareaRef.current?.focus()
  }, [sending])

  const submit = () => {
    const question = value.trim()
    if (!question || disabled || sending) return
    onSend(question)
    setValue('')
  }

  return (
    <div className="rounded-2xl border border-slate-200 bg-[var(--surface)] p-2 shadow-sm transition-shadow duration-200 hover:border-slate-300 hover:shadow-md dark:border-slate-700 dark:hover:border-slate-600">
      <div className="flex items-end gap-2">
        <textarea
          ref={textareaRef}
          value={value}
          onChange={(event) => setValue(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === 'Enter' && !event.shiftKey) {
              event.preventDefault()
              submit()
            }
          }}
          placeholder="Đặt câu hỏi… (Enter để gửi, Shift+Enter để xuống dòng)"
          rows={1}
          maxLength={2000}
          disabled={disabled}
          className="thin-scrollbar max-h-40 min-h-[38px] flex-1 resize-none border-0 bg-transparent px-2 py-2 text-sm text-slate-900 outline-none placeholder:text-slate-400 disabled:opacity-60 dark:text-slate-100 dark:placeholder:text-slate-500"
        />
        <button
          type="button"
          onClick={submit}
          disabled={disabled || sending || !value.trim()}
          className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-[var(--accent)] text-[var(--accent-fg)] shadow-sm transition-colors hover:bg-[var(--accent-hover)] disabled:bg-slate-300 dark:disabled:bg-slate-700"
          aria-label="Gửi câu hỏi"
        >
          {sending ? (
            <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/40 border-t-white" />
          ) : (
            <SendHorizontal className="h-4 w-4" />
          )}
        </button>
      </div>
    </div>
  )
}
