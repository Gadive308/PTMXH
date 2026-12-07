import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { ThemeProvider } from './ThemeContext'
import { ThemeCycleButton } from './ThemeCycleButton'

function stubMatchMedia(matches: boolean) {
  window.matchMedia = vi.fn().mockImplementation((query: string) => ({
    matches,
    media: query,
    onchange: null,
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
    addListener: vi.fn(),
    removeListener: vi.fn(),
    dispatchEvent: vi.fn(),
  })) as unknown as typeof window.matchMedia
}

describe('theme mode', () => {
  beforeEach(() => {
    window.localStorage.clear()
    document.documentElement.classList.remove('dark')
    stubMatchMedia(false)
  })

  it('cycles auto -> light -> dark -> auto and persists the choice', async () => {
    const user = userEvent.setup()
    render(
      <ThemeProvider>
        <ThemeCycleButton />
      </ThemeProvider>,
    )

    const button = screen.getByRole('button', { name: /chế độ màu/i })
    expect(document.documentElement.classList.contains('dark')).toBe(false)

    await user.click(button)
    expect(window.localStorage.getItem('vnbizgraph.theme')).toBe('light')
    expect(document.documentElement.classList.contains('dark')).toBe(false)

    await user.click(button)
    expect(window.localStorage.getItem('vnbizgraph.theme')).toBe('dark')
    expect(document.documentElement.classList.contains('dark')).toBe(true)

    await user.click(button)
    expect(window.localStorage.getItem('vnbizgraph.theme')).toBe('auto')
    expect(document.documentElement.classList.contains('dark')).toBe(false)
  })

  it('follows the system preference in auto mode', () => {
    stubMatchMedia(true)
    window.localStorage.setItem('vnbizgraph.theme', 'auto')

    render(
      <ThemeProvider>
        <ThemeCycleButton />
      </ThemeProvider>,
    )

    expect(document.documentElement.classList.contains('dark')).toBe(true)
  })
})
