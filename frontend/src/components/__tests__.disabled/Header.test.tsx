import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '../../test/utils'
import Header from '../Layout/Header'

// Mock the hooks
vi.mock('../../hooks/usePapers', () => ({
  default: () => ({
    isLoading: false,
    cancelOperation: vi.fn(),
  }),
}))

vi.mock('../../hooks/useSettings', () => ({
  default: () => ({
    openSettings: vi.fn(),
  }),
}))

describe('Header', () => {
  it('renders app title', () => {
    render(<Header />)
    expect(screen.getByText('Academic Paper Manager')).toBeInTheDocument()
  })

  it('renders status indicator', () => {
    render(<Header />)
    expect(screen.getByTestId('status-indicator')).toBeInTheDocument()
  })

  it('renders cancel button when loading', () => {
    vi.doMock('../../hooks/usePapers', () => ({
      default: () => ({
        isLoading: true,
        cancelOperation: vi.fn(),
      }),
    }))

    render(<Header />)
    expect(screen.getByRole('button', { name: /cancel/i })).toBeInTheDocument()
  })

  it('renders settings button', () => {
    render(<Header />)
    expect(screen.getByRole('button', { name: /settings/i })).toBeInTheDocument()
  })

  it('calls openSettings when settings button is clicked', () => {
    const mockOpenSettings = vi.fn()
    vi.doMock('../../hooks/useSettings', () => ({
      default: () => ({
        openSettings: mockOpenSettings,
      }),
    }))

    render(<Header />)
    fireEvent.click(screen.getByRole('button', { name: /settings/i }))
    expect(mockOpenSettings).toHaveBeenCalled()
  })

  it('calls cancelOperation when cancel button is clicked', () => {
    const mockCancelOperation = vi.fn()
    vi.doMock('../../hooks/usePapers', () => ({
      default: () => ({
        isLoading: true,
        cancelOperation: mockCancelOperation,
      }),
    }))

    render(<Header />)
    fireEvent.click(screen.getByRole('button', { name: /cancel/i }))
    expect(mockCancelOperation).toHaveBeenCalled()
  })

  it('displays loading status when operation is in progress', () => {
    vi.doMock('../../hooks/usePapers', () => ({
      default: () => ({
        isLoading: true,
        currentOperation: 'Downloading papers...',
        cancelOperation: vi.fn(),
      }),
    }))

    render(<Header />)
    expect(screen.getByText('Downloading papers...')).toBeInTheDocument()
  })

  it('displays ready status when not loading', () => {
    render(<Header />)
    expect(screen.getByText('Ready')).toBeInTheDocument()
  })
})