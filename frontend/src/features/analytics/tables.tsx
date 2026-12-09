import { useMemo, useState } from 'react'
import { ArrowDown, ArrowUp, Search } from 'lucide-react'

import { formatPagerank } from '@/lib/format'
import type { NodeMetric } from '@/api/types'

function PagerankTable({ items, title, maxRows }: { items: NodeMetric[]; title: string; maxRows: number }) {
  const rows = items.slice(0, maxRows)
  if (rows.length === 0) {
    return (
      <div className="rounded-lg border border-slate-200 bg-[var(--surface)] p-4 shadow-sm dark:border-slate-800">
        <h3 className="mb-2 text-sm font-semibold text-slate-700 dark:text-slate-200">{title}</h3>
        <p className="text-sm text-slate-400 dark:text-slate-500">Không có dữ liệu.</p>
      </div>
    )
  }

  return (
    <div className="overflow-hidden rounded-lg border border-slate-200 bg-[var(--surface)] shadow-sm dark:border-slate-800">
      <h3 className="border-b border-slate-100 px-4 py-3 text-sm font-semibold text-slate-700 dark:border-slate-800 dark:text-slate-200">
        {title} · top {rows.length}
      </h3>
      <div className="thin-scrollbar overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-slate-50 text-left text-xs uppercase tracking-wide text-slate-400 dark:bg-slate-800/60 dark:text-slate-500">
              <Th>Hạng</Th>
              <Th>Tên</Th>
              <Th className="text-right">PageRank</Th>
              <Th className="text-right">Bậc</Th>
              <Th className="text-right">Community</Th>
              <Th className="text-right">Core</Th>
            </tr>
          </thead>
          <tbody>
            {rows.map((node) => (
              <tr key={node.id} className="border-t border-slate-100 dark:border-slate-800">
                <Td>{node.rank}</Td>
                <Td>
                  <span className="font-medium text-slate-700 dark:text-slate-200">{node.name}</span>
                  <span className="ml-1.5 font-mono text-[11px] text-slate-400 dark:text-slate-500">{node.id}</span>
                </Td>
                <Td right>{formatPagerank(node.pagerank)}</Td>
                <Td right>{node.degree}</Td>
                <Td right>{node.community}</Td>
                <Td right>{node.core_number}</Td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export function PagerankPanels({
  persons,
  organizations,
}: {
  persons: NodeMetric[]
  organizations: NodeMetric[]
}) {
  const [rows, setRows] = useState(10)
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-end gap-2">
        <span className="text-xs text-slate-500 dark:text-slate-400">Hiển thị:</span>
        {[10, 25, 50].map((value) => (
          <button
            key={value}
            type="button"
            onClick={() => setRows(value)}
            className={`rounded px-2 py-1 text-xs font-medium ${
              rows === value
                ? 'bg-[var(--accent)] text-[var(--accent-fg)]'
                : 'bg-[var(--surface)] text-slate-600 hover:bg-[var(--accent-soft)] dark:text-slate-300'
            }`}
          >
            {value}
          </button>
        ))}
      </div>
      <PagerankTable items={persons} title="PageRank — Người (Person)" maxRows={rows} />
      <PagerankTable items={organizations} title="PageRank — Tổ chức (Organization)" maxRows={rows} />
    </div>
  )
}

type SortKey = 'rank' | 'name' | 'pagerank' | 'degree' | 'community' | 'core_number'

export function NodeMetricsTable({ nodes }: { nodes: NodeMetric[] }) {
  const [query, setQuery] = useState('')
  const [sortKey, setSortKey] = useState<SortKey>('rank')
  const [sortDesc, setSortDesc] = useState(false)
  const [page, setPage] = useState(0)
  const pageSize = 25

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()
    const base = q
      ? nodes.filter((node) => node.name.toLowerCase().includes(q) || node.id.toLowerCase().includes(q))
      : nodes
    const sorted = [...base].sort((a, b) => {
      const aValue = a[sortKey]
      const bValue = b[sortKey]
      if (typeof aValue === 'string' && typeof bValue === 'string') {
        return aValue.localeCompare(bValue, 'vi') * (sortDesc ? -1 : 1)
      }
      return ((aValue as number) - (bValue as number)) * (sortDesc ? -1 : 1)
    })
    return sorted
  }, [nodes, query, sortKey, sortDesc])

  const pageCount = Math.max(1, Math.ceil(filtered.length / pageSize))
  const safePage = Math.min(page, pageCount - 1)
  const rows = filtered.slice(safePage * pageSize, safePage * pageSize + pageSize)

  const sortBy = (key: SortKey) => {
    if (sortKey === key) {
      setSortDesc((value) => !value)
    } else {
      setSortKey(key)
      setSortDesc(key !== 'name')
    }
    setPage(0)
  }

  return (
    <div className="overflow-hidden rounded-lg border border-slate-200 bg-[var(--surface)] shadow-sm dark:border-slate-800">
      <div className="flex flex-wrap items-center gap-2 border-b border-slate-100 px-4 py-3 dark:border-slate-800">
        <h3 className="text-sm font-semibold text-slate-700 dark:text-slate-200">
          Chỉ số node ({filtered.length.toLocaleString('vi-VN')})
        </h3>
        <div className="ml-auto flex items-center gap-1.5">
          <Search className="h-4 w-4 text-slate-400 dark:text-slate-500" />
          <input
            value={query}
            onChange={(event) => {
              setQuery(event.target.value)
              setPage(0)
            }}
            placeholder="Lọc theo tên hoặc ID…"
            className="rounded-md border border-slate-300 bg-white px-2 py-1 text-sm text-slate-900 outline-none focus:border-slate-500 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100 dark:placeholder:text-slate-500"
          />
        </div>
      </div>
      <div className="thin-scrollbar overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-slate-50 text-left text-xs uppercase tracking-wide text-slate-400 dark:bg-slate-800/60 dark:text-slate-500">
              <SortableTh label="Hạng" sortKey="rank" active={sortKey} desc={sortDesc} onSort={sortBy} />
              <SortableTh label="Tên" sortKey="name" active={sortKey} desc={sortDesc} onSort={sortBy} />
              <Th>Loại</Th>
              <SortableTh
                label="PageRank"
                sortKey="pagerank"
                active={sortKey}
                desc={sortDesc}
                onSort={sortBy}
                right
              />
              <SortableTh label="Bậc" sortKey="degree" active={sortKey} desc={sortDesc} onSort={sortBy} right />
              <SortableTh
                label="Community"
                sortKey="community"
                active={sortKey}
                desc={sortDesc}
                onSort={sortBy}
                right
              />
              <SortableTh label="Core" sortKey="core_number" active={sortKey} desc={sortDesc} onSort={sortBy} right />
            </tr>
          </thead>
          <tbody>
            {rows.map((node) => (
              <tr key={node.id} className="border-t border-slate-100 dark:border-slate-800">
                <Td>{node.rank}</Td>
                <Td>
                  <span className="font-medium text-slate-700 dark:text-slate-200">{node.name}</span>
                  <span className="ml-1.5 font-mono text-[11px] text-slate-400 dark:text-slate-500">{node.id}</span>
                </Td>
                <Td>
                  <span
                    className={`rounded px-1.5 py-0.5 text-[11px] font-medium ${
                      node.type === 'Person'
                        ? 'bg-blue-50 text-blue-700 dark:bg-blue-900/40 dark:text-blue-300'
                        : 'bg-amber-50 text-amber-700 dark:bg-amber-900/40 dark:text-amber-300'
                    }`}
                  >
                    {node.type}
                  </span>
                </Td>
                <Td right>{formatPagerank(node.pagerank)}</Td>
                <Td right>{node.degree}</Td>
                <Td right>{node.community}</Td>
                <Td right>{node.core_number}</Td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="flex items-center justify-between border-t border-slate-100 px-4 py-2 text-sm dark:border-slate-800">
        <span className="text-xs text-slate-400 dark:text-slate-500">
          Trang {safePage + 1} / {pageCount}
        </span>
        <div className="flex gap-1">
          <button
            type="button"
            disabled={safePage === 0}
            onClick={() => setPage((p) => Math.max(0, p - 1))}
            className="rounded border border-slate-300 px-2 py-1 text-xs text-slate-600 disabled:opacity-40 dark:border-slate-700 dark:text-slate-300"
          >
            Trước
          </button>
          <button
            type="button"
            disabled={safePage >= pageCount - 1}
            onClick={() => setPage((p) => Math.min(pageCount - 1, p + 1))}
            className="rounded border border-slate-300 px-2 py-1 text-xs text-slate-600 disabled:opacity-40 dark:border-slate-700 dark:text-slate-300"
          >
            Sau
          </button>
        </div>
      </div>
    </div>
  )
}

function Th({ children, right, className }: { children: React.ReactNode; right?: boolean; className?: string }) {
  return <th className={`px-3 py-2 ${right ? 'text-right' : ''} ${className ?? ''}`}>{children}</th>
}

function Td({ children, right }: { children: React.ReactNode; right?: boolean }) {
  return <td className={`px-3 py-2 ${right ? 'text-right' : ''}`}>{children}</td>
}

function SortableTh({
  label,
  sortKey,
  active,
  desc,
  onSort,
  right,
}: {
  label: string
  sortKey: SortKey
  active: SortKey
  desc: boolean
  onSort: (key: SortKey) => void
  right?: boolean
}) {
  const isActive = active === sortKey
  return (
    <th className={`px-3 py-2 ${right ? 'text-right' : ''}`}>
      <button
        type="button"
        onClick={() => onSort(sortKey)}
        className="inline-flex items-center gap-1 uppercase tracking-wide hover:text-slate-600 dark:hover:text-slate-300"
      >
        {label}
        {isActive ? (
          desc ? (
            <ArrowDown className="h-3 w-3" />
          ) : (
            <ArrowUp className="h-3 w-3" />
          )
        ) : null}
      </button>
    </th>
  )
}
