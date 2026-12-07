import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import { MessageList } from './MessageList'
import { chatBhd } from '@/test/fixtures'
import type { AssistantMessage, UserMessage } from '@/lib/session'

describe('MessageList', () => {
  it('renders a clean answer bubble with model/method, actions and no metadata footer', () => {
    const user: UserMessage = {
      id: 'u1',
      role: 'user',
      question: 'Những ai là nhà sáng lập của BHD?',
      sentAt: 0,
    }
    const assistant: AssistantMessage = {
      id: 'a1',
      role: 'assistant',
      question: chatBhd.question,
      resolvedQuestion: chatBhd.resolved_question,
      answer: chatBhd.answer,
      graph: chatBhd.graph,
      latencyMs: 500,
      receivedAt: 1,
    }
    const onInspect = vi.fn()
    const onRegenerate = vi.fn()

    render(
      <MessageList
        messages={[user, assistant]}
        onRetry={() => {}}
        onInspect={onInspect}
        onRegenerate={onRegenerate}
        model="qwen3:4b-instruct"
      />,
    )

    expect(screen.getByText('Những ai là nhà sáng lập của BHD?')).toBeInTheDocument()
    expect(screen.getByText(/Ngô Thị Bích Hạnh sáng lập BHD/)).toBeInTheDocument()
    expect(screen.getByText('qwen3:4b-instruct - hybrid')).toBeInTheDocument()
    expect(screen.queryByText(/Đường truy xuất:/)).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Pop out/ })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Trả lời lại/ })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Copy/ })).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: /Pop out/ }))
    expect(onInspect).toHaveBeenCalledWith(assistant)

    fireEvent.click(screen.getByRole('button', { name: /Trả lời lại/ }))
    expect(onRegenerate).toHaveBeenCalledWith('a1')
  })

  it('renders an error message with a retry action', () => {
    const onRetry = vi.fn()
    render(
      <MessageList
        messages={[
          { id: 'e1', role: 'error', question: 'Câu hỏi lỗi', message: 'Backend gặp lỗi.', sentAt: 0 },
        ]}
        onRetry={onRetry}
      />,
    )
    expect(screen.getByText(/Không nhận được câu trả lời/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Thử lại/ })).toBeInTheDocument()
  })
})
