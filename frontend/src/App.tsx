import { lazy, Suspense } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'

import { AppShell } from '@/app/AppShell'
import { ChatProvider } from '@/app/ChatContext'
import { ExplorerProvider } from '@/app/ExplorerContext'
import { HealthProvider } from '@/app/HealthContext'
import { ThemeProvider } from '@/app/ThemeContext'

const ChatPage = lazy(() => import('@/features/chat/ChatPage').then((m) => ({ default: m.ChatPage })))
const AnalyticsPage = lazy(() =>
  import('@/features/analytics/AnalyticsPage').then((m) => ({ default: m.AnalyticsPage })),
)
const ExplorerPage = lazy(() =>
  import('@/features/explorer/ExplorerPage').then((m) => ({ default: m.ExplorerPage })),
)

function PageFallback() {
  return (
    <div className="flex h-full items-center justify-center text-sm text-slate-400 dark:text-slate-500">
      Đang tải…
    </div>
  )
}

export default function App() {
  return (
    <ThemeProvider>
      <HealthProvider>
        <ChatProvider>
          <ExplorerProvider>
            <BrowserRouter>
              <Routes>
                <Route element={<AppShell />}>
                  <Route index element={<Navigate to="/chat" replace />} />
                  <Route
                    path="/chat"
                    element={
                      <Suspense fallback={<PageFallback />}>
                        <ChatPage />
                      </Suspense>
                    }
                  />
                  <Route
                    path="/analytics"
                    element={
                      <Suspense fallback={<PageFallback />}>
                        <AnalyticsPage />
                      </Suspense>
                    }
                  />
                  <Route
                    path="/explorer"
                    element={
                      <Suspense fallback={<PageFallback />}>
                        <ExplorerPage />
                      </Suspense>
                    }
                  />
                  <Route path="*" element={<Navigate to="/chat" replace />} />
                </Route>
              </Routes>
            </BrowserRouter>
          </ExplorerProvider>
        </ChatProvider>
      </HealthProvider>
    </ThemeProvider>
  )
}
