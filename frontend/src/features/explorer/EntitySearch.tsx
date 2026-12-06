import { useState } from 'react'
import { Search } from 'lucide-react'
import { api } from '../../api/client'
import type { EntitySearchResponse, NodeRecord } from '../../api/client'
import { entityKind } from './graph'
import { useExplorerRequest } from './useExplorerRequest'

export function EntitySearch({ onSelect }: { onSelect: (node: NodeRecord) => void }) {
  const [query, setQuery] = useState('')
  const [result, setResult] = useState<EntitySearchResponse | null>(null)
  const request = useExplorerRequest()

  return (
    <section className="entity-search">
      <form role="search" onSubmit={event => {
        event.preventDefault()
        if (!query.trim()) return
        setResult(null)
        void request.run(signal => api.search(query.trim(), 20, signal), setResult)
      }}>
        <label htmlFor="entity-query">Tìm người hoặc tổ chức</label>
        <div className="entity-search-row">
          <input id="entity-query" type="search" maxLength={100} value={query}
            placeholder="Nhập tên hoặc bí danh…" onChange={event => {
              request.clear()
              setResult(null)
              setQuery(event.target.value)
            }} />
          <button className="explorer-primary" disabled={!query.trim() || request.pending}>
            <Search size={16} /> Tìm kiếm
          </button>
        </div>
      </form>
      {request.pending && <p role="status">Đang tìm thực thể…</p>}
      {request.error && <p role="alert">Tìm kiếm thất bại · {request.error}</p>}
      {result && (
        <div className="entity-results">
          <p role="status">{result.items.length
            ? result.has_more
              ? `Hiển thị ${result.items.length}/${result.total} kết quả. Hãy nhập tên cụ thể hơn.`
              : `${result.items.length} kết quả`
            : 'Không tìm thấy thực thể phù hợp.'}</p>
          <ul>{result.items.map(node => (
            <li key={node.id}><button type="button" onClick={() => {
              onSelect(node)
              setResult(null)
              setQuery(node.name)
            }}>
              <strong>{node.name}</strong><span>{entityKind(node)}</span>
            </button></li>
          ))}</ul>
        </div>
      )}
    </section>
  )
}

