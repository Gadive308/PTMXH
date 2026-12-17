import { useCallback } from 'react'

import { useExplorerState } from '@/app/ExplorerContext'
import { SearchPanel, useDebouncedSearch } from '@/features/explorer/SearchPanel'

export function ExplorerSidebar({ onNavigate }: { onNavigate?: () => void } = {}) {
  const explorer = useExplorerState()
  const { search } = explorer
  const onSearch = useCallback((value: string) => void search(value), [search])
  const [query, setQuery] = useDebouncedSearch(onSearch)

  return (
    <SearchPanel
      query={query}
      onQueryChange={setQuery}
      results={explorer.results}
      searching={explorer.searching}
      error={explorer.searchError}
      onSelect={(id) => {
        void explorer.openEntity(id).then(() => explorer.selectNode(id))
        onNavigate?.()
      }}
    />
  )
}
