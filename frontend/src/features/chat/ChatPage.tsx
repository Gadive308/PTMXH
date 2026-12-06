import { useEffect, useRef, useState } from 'react'
import type { CSSProperties, PointerEvent } from 'react'
import type { ChatResponse } from '../../api/client'
import { ArrowUp, LoaderCircle, Network } from 'lucide-react'

import { BrandMark } from '../../components/ui/BrandMark'
import { safeWikipediaUrl } from '../../utils/safeWikipediaUrl'
import { WelcomeScreen } from './WelcomeScreen'
import { GraphPanel } from './GraphPanel'
import type { Conversation } from './useChat'

function normalizeNote(value: string) {
  return value
    .normalize('NFC')
    .replace(/\s+/g, ' ')
    .trim()
    .toLocaleLowerCase('vi')
}

function AnswerNotes({ response }: { response: ChatResponse }) {
  const answer = normalizeNote(response.answer.text)
  const seen = new Set<string>()

  const notes = [
    ...(response.answer.qualifications ?? []),
    ...(response.answer.limitations ?? []),
  ].filter((note) => {
    const normalized = normalizeNote(note)

    if (
      !normalized ||
      answer.includes(normalized) ||
      seen.has(normalized)
    ) {
      return false
    }

    seen.add(normalized)
    return true
  })

  if (!notes.length) return null

  return (
    <div className="answer-notes">
      {notes.map((note, index) => (
        <p key={index}>{note}</p>
      ))}
    </div>
  )
}

const PANEL_STORAGE_KEY = 'vnbizgraph.graph-panel-width'

function clampPanelWidth(value: number) {
  return Math.max(32, Math.min(60, value))
}

function readPanelWidth() {
  try {
    const saved = localStorage.getItem(PANEL_STORAGE_KEY)

    if (saved !== null && Number.isFinite(Number(saved))) {
      return clampPanelWidth(Number(saved))
    }
  } catch {
    // Storage may be unavailable.
  }

  return 42
}

type Props = {
  conversation: Conversation
  pending: boolean
  theme: 'light' | 'dark'
  onSend: (question: string) => Promise<void>
  onSelectTurn: (id: string) => void
}

export function ChatPage({
  conversation,
  pending,
  theme,
  onSend,
  onSelectTurn,
}: Props) {
  const [draft, setDraft] = useState('')
  const [panelWidth, setPanelWidth] = useState(readPanelWidth)

  useEffect(() => {
    try {
      localStorage.setItem(
        PANEL_STORAGE_KEY,
        String(panelWidth),
      )
    } catch {
      // Resizing works without persistent storage.
    }
  }, [panelWidth])

  function resizePanel(event: PointerEvent<HTMLDivElement>) {
    const handle = event.currentTarget

    if (!handle.hasPointerCapture(event.pointerId)) return

    const bounds = handle.parentElement?.getBoundingClientRect()

    if (!bounds || bounds.width <= 0) return

    const width =
      ((bounds.right - event.clientX) / bounds.width) * 100

    setPanelWidth(clampPanelWidth(width))
  }
  const end = useRef<HTMLDivElement>(null)

  const activeTurn = conversation.turns.find(
    (turn) => turn.id === conversation.activeTurnId,
  )

  const hasTurns = conversation.turns.length > 0
  const latestTurn = conversation.turns.at(-1)
  const failed = Boolean(latestTurn?.error)

  const disabled = pending || failed || !draft.trim()

  useEffect(() => {
    end.current?.scrollIntoView({ block: 'end' })
  }, [conversation.turns])

  async function submit() {
    if (disabled) return

    const question = draft.trim()
    setDraft('')
    await onSend(question)
  }

  return (
    <div
      className={hasTurns ? 'chat-layout' : 'chat-welcome'}
      style={{
        '--graph-panel-width': `${panelWidth}%`,
      } as CSSProperties}
    >
      <div className={hasTurns ? 'conversation-column' : 'welcome-column'}>
        {!hasTurns ? (
          <WelcomeScreen onSuggestion={setDraft} />
        ) : (
          <div className="message-list">
            {conversation.turns.map((turn) => (
              <article key={turn.id} className="chat-turn">
                <div className="user-message">
                  {turn.question}
                </div>

                <div className="assistant-message">
                  <div className="assistant-heading">
                    <BrandMark size={22} />
                    <strong>VN BizGraph</strong>
                  </div>

                  {turn.error ? (
                    <div className="error-box" role="alert">
                      {turn.error}
                      <p>
                        Không xác định được yêu cầu đã được xử lý hay chưa.
                        Hãy tạo hội thoại mới trước khi thử lại.
                      </p>
                    </div>
                  ) : turn.response ? (
                    <>
                      {turn.response.resolved_question !== turn.question && (
                        <p className="muted small-text">
                          Câu hỏi sau khi giải ngữ cảnh:
                          {' '}
                          {turn.response.resolved_question}
                        </p>
                      )}

                      {turn.response.answer.status !== 'success' && (
                        <p className="warning-text small-text">
                          Trạng thái: {turn.response.answer.status}
                        </p>
                      )}

                      <div className="answer-text">
                        {turn.response.answer.text}
                      </div>

                      <div className="citation-links">
                        {(turn.response.answer.citations ?? []).map(
                          (citation) => {
                            const source = citation.reference.provenance

                            const url = safeWikipediaUrl(
                              source?.revision_url || source?.url,
                            )

                            return url ? (
                              <a
                                key={citation.marker}
                                href={url}
                                target="_blank"
                                rel="noopener noreferrer"
                              >
                                [{citation.marker}] {source?.title || 'Wikipedia'}
                              </a>
                            ) : (
                              <span key={citation.marker}>
                                [{citation.marker}] Nguồn chưa đầy đủ
                              </span>
                            )
                          },
                        )}
                      </div>

                      <AnswerNotes response={turn.response} />

                      <button
                        type="button"
                        className={
                          `view-graph-button ${
                            activeTurn?.id === turn.id ? 'active' : ''
                          }`
                        }
                        onClick={() => onSelectTurn(turn.id)}
                      >
                        <Network size={15} />
                        Xem đồ thị và chứng cứ
                      </button>
                    </>
                  ) : (
                    <div className="thinking" role="status">
                      <LoaderCircle className="spin" size={16} />
                      Đang truy xuất đồ thị và phân tích câu hỏi...
                    </div>
                  )}
                </div>
              </article>
            ))}
            <div ref={end} />
          </div>
        )}

        <div className="composer-area">
          <form
            className="composer"
            onSubmit={(event) => {
              event.preventDefault()
              void submit()
            }}
          >
            <textarea
              aria-label="Câu hỏi của bạn"
              placeholder="Hỏi về doanh nhân, doanh nghiệp..."
              rows={3}
              maxLength={2000}
              value={draft}
              onChange={(event) => setDraft(event.target.value)}
              onKeyDown={(event) => {
                if (
                  event.key === 'Enter' &&
                  !event.shiftKey &&
                  !event.nativeEvent.isComposing
                ) {
                  event.preventDefault()
                  void submit()
                }
              }}
            />

            <div className="composer-footer">
              <span>
                {pending
                  ? 'Đang xử lý yêu cầu'
                  : `GraphRAG · ${draft.length}/2000`}
              </span>

              <button
                className="send-button"
                type="submit"
                disabled={disabled}
                aria-label="Gửi câu hỏi"
              >
                {pending
                  ? <LoaderCircle size={18} className="spin" />
                  : <ArrowUp size={18} />}
              </button>
            </div>
          </form>

          <p className="composer-note">
            Dữ liệu từ snapshot Wikipedia, có thể chưa đầy đủ.
          </p>
        </div>
      </div>

      {hasTurns && (
        <div
          className="panel-resizer"
          role="separator"
          aria-label="Thay đổi chiều rộng panel đồ thị"
          aria-orientation="vertical"
          aria-valuemin={32}
          aria-valuemax={60}
          aria-valuenow={Math.round(panelWidth)}
          tabIndex={0}
          onPointerDown={(event) => {
            if (event.button !== 0) return

            event.currentTarget.setPointerCapture(event.pointerId)
            resizePanel(event)
          }}
          onPointerMove={resizePanel}
          onKeyDown={(event) => {
            if (
              event.key === 'ArrowLeft' ||
              event.key === 'ArrowRight'
            ) {
              event.preventDefault()

              setPanelWidth((value) =>
                clampPanelWidth(
                  value + (event.key === 'ArrowLeft' ? 2 : -2),
                ),
              )
            }
          }}
          onDoubleClick={() => setPanelWidth(42)}
          title="Kéo để thay đổi chiều rộng. Nhấn đúp để đặt lại."
        />
      )}

      {hasTurns && (
        activeTurn?.response ? (
          <GraphPanel
            key={activeTurn.id}
            response={activeTurn.response}
            theme={theme}
          />
        ) : (
          <aside className="chat-graph-panel">
            <div className="graph-empty">
              Đồ thị sẽ xuất hiện khi có kết quả truy xuất.
            </div>
          </aside>
        )
      )}
    </div>
  )
}