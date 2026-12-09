import type { ReactNode } from 'react'

export function EmptyState({
  title,
  description,
  icon,
}: {
  title: string
  description?: string
  icon?: ReactNode
}) {
  return (
    <div className="flex flex-col items-center justify-center gap-2 py-16 text-center">
      {icon ? <div className="text-slate-300 dark:text-slate-600">{icon}</div> : null}
      <p className="font-medium text-slate-600 dark:text-slate-300">{title}</p>
      {description ? <p className="max-w-md text-sm text-slate-400 dark:text-slate-500">{description}</p> : null}
    </div>
  )
}
