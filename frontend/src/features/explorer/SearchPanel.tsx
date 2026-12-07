import { useEffect, useState } from 'react'
import { Search } from 'lucide-react'

import type { EntitySearchResponse, NodeRecord } from '@/api/types'
import { nodeKind } from '@/lib/graph'
import { InlineSpinner } from '@/components/Loading'

export function SearchPanel({
  query,
  onQueryChange,
  results,
  searching,
  error,
  onSelect,
}: {
  query: string
  onQueryChange: (query: string) => void
  results: EntitySearchResponse | null
  searching: boolean
  error: string
  onSelect: (entityId: string) => void
}) {
  return (
    <div className="flex h-full flex-col">
      <div className="border-b border-slate-100 p-3 dark:border-slate-800">
        <label className="mb-2 block text-xs font-semibold uppercase tracking-wide text-slate-400 dark:text-slate-500">
          Tìm thực thể
        </label>
        <div className="flex items-center gap-2 rounded-md border border-slate-300 bg-white px-2 py-1.5 dark:border-slate-700 dark:bg-slate-800">
          <Search className="h-4 w-4 text-slate-400 dark:text-slate-500" />
          <input
            value={query}
            onChange={(event) => onQueryChange(event.target.value)}
            placeholder="Tên doanh nhân, doanh nghiệp…"
            maxLength={100}
            className="w-full bg-transparent text-sm text-slate-900 outline-none placeholder:text-slate-400 dark:text-slate-100 dark:placeholder:text-slate-500"
            aria-label="Tìm kiếm thực thể"
          />
          {searching ? <InlineSpinner /> : null}
        </div>
      </div>

      <div className="thin-scrollbar min-h-0 flex-1 overflow-y-auto p-2">
        {error ? <p className="px-2 py-4 text-sm text-red-600 dark:text-red-400">{error}</p> : null}
        {!error && results ? (
          <>
            <p className="px-2 py-1 text-xs text-slate-400 dark:text-slate-500">
              {results.total.toLocaleString('vi-VN')} kết quả
              {results.has_more ? ' (đã giới hạn)' : ''}
            </p>
            {results.items.length === 0 ? (
              <p className="px-2 py-6 text-center text-sm text-slate-400 dark:text-slate-500">
                Không có kết quả.
              </p>
            ) : (
              <ul>
                {results.items.map((item) => (
                  <ResultItem key={item.id} item={item} onSelect={onSelect} />
                ))}
              </ul>
            )}
          </>
        ) : null}
        {!error && !results ? (
          <p className="px-2 py-6 text-center text-sm text-slate-400 dark:text-slate-500">
            Nhập từ khóa để tìm theo tên hoặc bí danh (không phân biệt dấu).
          </p>
        ) : null}
      </div>
    </div>
  )
}

function ResultItem({ item, onSelect }: { item: NodeRecord; onSelect: (id: string) => void }) {
  const kind = nodeKind(item.labels)
  const kindColor =
    kind === 'Person'
      ? 'bg-blue-50 text-blue-700 dark:bg-blue-900/40 dark:text-blue-300'
      : 'bg-amber-50 text-amber-700 dark:bg-amber-900/40 dark:text-amber-300'
  return (
    <li>
      <button
        type="button"
        onClick={() => onSelect(item.id)}
        className="mb-1 w-full rounded-md px-2 py-2 text-left hover:bg-slate-50 dark:hover:bg-slate-800"
      >
        <span className="flex items-center gap-2">
          <span className="truncate text-sm font-medium text-slate-700 dark:text-slate-200">{item.name}</span>
          <span className={`shrink-0 rounded px-1.5 py-0.5 text-[10px] font-medium ${kindColor}`}>
            {kind}
          </span>
        </span>
        <span className="mt-0.5 block truncate font-mono text-[11px] text-slate-400 dark:text-slate-500">
          {item.id}
        </span>
        {item.aliases && item.aliases.length > 0 ? (
          <span className="block truncate text-[11px] text-slate-400 dark:text-slate-500">
            Bí danh: {item.aliases.slice(0, 3).join(', ')}
          </span>
        ) : null}
      </button>
    </li>
  )
}

/** Debounce hook for the search input. Returns the query and its setter. */
export function useDebouncedSearch(
  onSearch: (query: string) => void,
  delay = 300,
): [string, (value: string) => void] {
  const [query, setQuery] = useState('')

  useEffect(() => {
    const timer = window.setTimeout(() => onSearch(query), delay)
    return () => window.clearTimeout(timer)
  }, [query, onSearch, delay])

  return [query, setQuery]
}
