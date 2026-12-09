import { createContext, useContext } from 'react'

import { useExplorer } from '@/features/explorer/useExplorer'

type ExplorerState = ReturnType<typeof useExplorer>

const ExplorerContext = createContext<ExplorerState | null>(null)

export function ExplorerProvider({ children }: { children: React.ReactNode }) {
  const value = useExplorer()
  return <ExplorerContext.Provider value={value}>{children}</ExplorerContext.Provider>
}

export function useExplorerState(): ExplorerState {
  const context = useContext(ExplorerContext)
  if (!context) throw new Error('useExplorerState must be used within an ExplorerProvider')
  return context
}
