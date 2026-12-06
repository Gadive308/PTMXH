import { useState } from 'react'
import {
  NavLink,
  Route,
  Routes,
  Navigate,
  useLocation,
  useNavigate,
} from 'react-router-dom'

import {
  MessageCircle,
  Network,
  ChartNoAxesCombined,
  Plus,
  PanelLeftClose,
  PanelLeftOpen,
} from 'lucide-react'

import { BrandMark } from '../ui/BrandMark'
import { useTheme } from '../../hooks/useTheme'
import type { ThemePreference } from '../../hooks/useTheme'
import { useHealth } from '../../hooks/useHealth'
import { ChatPage } from '../../features/chat/ChatPage'
import { useChat } from '../../features/chat/useChat'

const navigation = [
  {
    path: '/',
    label: 'Chatbot',
    icon: MessageCircle,
  },
  {
    path: '/explorer',
    label: 'Khám phá đồ thị',
    icon: Network,
  },
  {
    path: '/analytics',
    label: 'Phân tích mạng',
    icon: ChartNoAxesCombined,
  },
]

const healthLabels = {
  checking: 'Đang kết nối',
  ready: 'Backend sẵn sàng',
  degraded: 'Dịch vụ chưa đầy đủ',
  offline: 'Mất kết nối backend',
}

function PendingPage({
  title,
  description,
}: {
  title: string
  description: string
}) {
  return (
    <section className="pending-page">
      <Network size={40} strokeWidth={1.3} />
      <h1>{title}</h1>
      <p>{description}</p>
      <span>Đang trong giai đoạn triển khai</span>
    </section>
  )
}

export function AppShell() {
  const [collapsed, setCollapsed] = useState(false)
  const chat = useChat()

  const theme = useTheme()
  const health = useHealth()

  const location = useLocation()
  const navigate = useNavigate()

  const activePage =
    navigation.find((item) => item.path === location.pathname)
    ?? navigation[0]

  function newConversation() {
    chat.newConversation()
    navigate('/')
  }

  return (
    <div className={`app-shell ${collapsed ? 'collapsed' : ''}`}>
      <aside className="sidebar">
        <div className="sidebar-brand">
          <BrandMark size={26} />
          <span className="sidebar-label">VN BizGraph</span>
        </div>

        <button
          className="new-chat"
          type="button"
          onClick={newConversation}
          title="Hội thoại mới"
          aria-label="Hội thoại mới"
        >
          <Plus size={17} />
          <span className="sidebar-label">Hội thoại mới</span>
        </button>

        <div className="sidebar-section sidebar-label">
          WORKSPACE
        </div>

        <nav className="navigation" aria-label="Điều hướng chính">
          {navigation.map((item) => (
            <NavLink
              end={item.path === '/'}
              key={item.path}
              to={item.path}
              className={({ isActive }) =>
                `nav-link ${isActive ? 'active' : ''}`
              }
              aria-label={item.label}
              title={item.label}
            >
              <item.icon size={18} />
              <span className="sidebar-label">{item.label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="conversation-history sidebar-label">
          <div className="sidebar-section">HỘI THOẠI</div>

          {chat.conversations
            .filter((item) => item.turns.length > 0)
            .map((item) => (
              <button
                key={item.id}
                type="button"
                title={item.title}
                className={`history-item ${
                  chat.conversation.id === item.id ? 'active' : ''
                }`}
                onClick={() => {
                  chat.selectConversation(item.id)
                  navigate('/')
                }}
              >
                {item.title}
              </button>
            ))}
        </div>

        <div className="sidebar-bottom">
          <div className="sidebar-project sidebar-label">
            Knowledge Graph
            <span>VN BizGraph · v1.0</span>
          </div>
        </div>
      </aside>

      <div className="workspace">
        <header className="topbar">
          <button
            className="icon-button"
            type="button"
            onClick={() => setCollapsed((value) => !value)}
            aria-label={collapsed ? 'Mở sidebar' : 'Thu gọn sidebar'}
            title={collapsed ? 'Mở sidebar' : 'Thu gọn sidebar'}
            aria-expanded={!collapsed}
          >
            {collapsed
              ? <PanelLeftOpen size={18} />
              : <PanelLeftClose size={18} />}
          </button>

          <span className="topbar-title">
            {activePage.label}
          </span>

          <div className="topbar-spacer" />

          <select
            className="theme-select"
            aria-label="Giao diện"
            value={theme.preference}
            onChange={(event) =>
              theme.setPreference(
                event.target.value as ThemePreference,
              )
            }
          >
            <option value="light">Porcelain</option>
            <option value="dark">Graphite</option>
            <option value="system">Hệ thống</option>
          </select>
        </header>

        <main className="workspace-main">
          <Routes>
            <Route
              path="/"
              element={
                <ChatPage
                  key={chat.conversation.id}
                  conversation={chat.conversation}
                  pending={chat.pending}
                  theme={theme.resolvedTheme}
                  onSend={chat.send}
                  onSelectTurn={chat.selectTurn}
                />
              }
            />

            <Route
              path="/explorer"
              element={
                <PendingPage
                  title="Khám phá đồ thị"
                  description="Tìm kiếm thực thể, mở rộng quan hệ và xem chứng cứ."
                />
              }
            />

            <Route
              path="/analytics"
              element={
                <PendingPage
                  title="Phân tích mạng lưới"
                  description="PageRank, cộng đồng, k-core và small-world."
                />
              }
            />

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>

        <footer className="statusbar">
          <div className="health-status" role="status">
            <span
              className={`status-dot ${health.status}`}
              aria-hidden="true"
            />
            {healthLabels[health.status]}
          </div>

          <span className="status-model">
            {health.model ?? 'VN BizGraph'}
          </span>
        </footer>
      </div>
    </div>
  )
}