import { AlertTriangle } from 'lucide-react'

export function ErrorState({
  title,
  message,
  onRetry,
}: {
  title?: string
  message?: string
  onRetry?: () => void
}) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 py-12 text-center">
      <AlertTriangle className="h-8 w-8 text-red-400" aria-hidden="true" />
      <p className="font-medium text-red-700 dark:text-red-400">{title ?? 'Đã xảy ra lỗi'}</p>
      {message ? <p className="max-w-md text-sm text-slate-500 dark:text-slate-400">{message}</p> : null}
      {onRetry ? (
        <button
          type="button"
          onClick={onRetry}
          className="mt-1 rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
        >
          Thử lại
        </button>
      ) : null}
    </div>
  )
}
