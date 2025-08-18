import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '../../test/utils'
import QAPanel from '../QAPanel'
import { createMockPaper } from '../../test/utils'

// Mock the API
vi.mock('../../services/api', () => ({
  askQuestion: vi.fn(),
  testLLMConnection: vi.fn(),
}))

describe('QAPanel', () => {
  const mockPaper = createMockPaper()
  const mockOnQAComplete = vi.fn()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('renders QA form elements', () => {
    render(<QAPanel selectedPaper={mockPaper} onQAComplete={mockOnQAComplete} />)
    
    expect(screen.getByPlaceholderText(/enter your question/i)).toBeInTheDocument()
    expect(screen.getByPlaceholderText(/answer will appear here/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /ask/i })).toBeInTheDocument()
  })

  it('shows paper title when paper is selected', () => {
    render(<QAPanel selectedPaper={mockPaper} onQAComplete={mockOnQAComplete} />)
    
    expect(screen.getByText(mockPaper.title)).toBeInTheDocument()
  })

  it('shows message when no paper is selected', () => {
    render(<QAPanel selectedPaper={null} onQAComplete={mockOnQAComplete} />)
    
    expect(screen.getByText(/select a paper to ask questions/i)).toBeInTheDocument()
  })

  it('enables ask button when question is entered and paper is selected', async () => {
    render(<QAPanel selectedPaper={mockPaper} onQAComplete={mockOnQAComplete} />)
    
    const askButton = screen.getByRole('button', { name: /ask/i })
    const questionInput = screen.getByPlaceholderText(/enter your question/i)
    
    expect(askButton).toBeDisabled()
    
    fireEvent.change(questionInput, { target: { value: 'What is this paper about?' } })
    
    await waitFor(() => {
      expect(askButton).not.toBeDisabled()
    })
  })

  it('performs QA when ask button is clicked', async () => {
    const { askQuestion } = await import('../../services/api')
    const mockResponse = {
      id: 1,
      question: 'What is this paper about?',
      answer: 'This paper is about machine learning.',
      paper_id: mockPaper.id,
    }
    
    vi.mocked(askQuestion).mockResolvedValue(mockResponse)
    
    render(<QAPanel selectedPaper={mockPaper} onQAComplete={mockOnQAComplete} />)
    
    const questionInput = screen.getByPlaceholderText(/enter your question/i)
    const askButton = screen.getByRole('button', { name: /ask/i })
    
    fireEvent.change(questionInput, { target: { value: 'What is this paper about?' } })
    fireEvent.click(askButton)
    
    await waitFor(() => {
      expect(askQuestion).toHaveBeenCalledWith({
        paper_id: mockPaper.id,
        question: 'What is this paper about?',
      })
    })
    
    await waitFor(() => {
      expect(screen.getByDisplayValue('This paper is about machine learning.')).toBeInTheDocument()
    })
    
    expect(mockOnQAComplete).toHaveBeenCalledWith(mockResponse)
  })

  it('shows loading state during QA', async () => {
    const { askQuestion } = await import('../../services/api')
    vi.mocked(askQuestion).mockImplementation(
      () => new Promise(resolve => setTimeout(() => resolve({
        id: 1,
        question: 'test',
        answer: 'test answer',
        paper_id: 1,
      }), 100))
    )
    
    render(<QAPanel selectedPaper={mockPaper} onQAComplete={mockOnQAComplete} />)
    
    const questionInput = screen.getByPlaceholderText(/enter your question/i)
    const askButton = screen.getByRole('button', { name: /ask/i })
    
    fireEvent.change(questionInput, { target: { value: 'test question' } })
    fireEvent.click(askButton)
    
    expect(screen.getByText(/asking/i)).toBeInTheDocument()
    expect(askButton).toBeDisabled()
    
    await waitFor(() => {
      expect(screen.queryByText(/asking/i)).not.toBeInTheDocument()
    })
  })

  it('handles QA errors gracefully', async () => {
    const { askQuestion } = await import('../../services/api')
    vi.mocked(askQuestion).mockRejectedValue(new Error('LLM connection failed'))
    
    render(<QAPanel selectedPaper={mockPaper} onQAComplete={mockOnQAComplete} />)
    
    const questionInput = screen.getByPlaceholderText(/enter your question/i)
    const askButton = screen.getByRole('button', { name: /ask/i })
    
    fireEvent.change(questionInput, { target: { value: 'test question' } })
    fireEvent.click(askButton)
    
    await waitFor(() => {
      expect(screen.getByText(/failed to get answer/i)).toBeInTheDocument()
    })
  })

  it('allows editing answer', async () => {
    render(<QAPanel selectedPaper={mockPaper} onQAComplete={mockOnQAComplete} />)
    
    const answerTextarea = screen.getByPlaceholderText(/answer will appear here/i)
    
    fireEvent.change(answerTextarea, { target: { value: 'Edited answer' } })
    
    expect(screen.getByDisplayValue('Edited answer')).toBeInTheDocument()
  })

  it('clears form when clear button is clicked', () => {
    render(<QAPanel selectedPaper={mockPaper} onQAComplete={mockOnQAComplete} />)
    
    const questionInput = screen.getByPlaceholderText(/enter your question/i)
    const answerTextarea = screen.getByPlaceholderText(/answer will appear here/i)
    const clearButton = screen.getByRole('button', { name: /clear/i })
    
    fireEvent.change(questionInput, { target: { value: 'test question' } })
    fireEvent.change(answerTextarea, { target: { value: 'test answer' } })
    
    fireEvent.click(clearButton)
    
    expect(questionInput).toHaveValue('')
    expect(answerTextarea).toHaveValue('')
  })

  it('loads QA data when provided', () => {
    const qaData = {
      id: 1,
      question: 'Loaded question',
      answer: 'Loaded answer',
      paper_id: mockPaper.id,
    }
    
    render(
      <QAPanel 
        selectedPaper={mockPaper} 
        onQAComplete={mockOnQAComplete}
        initialQA={qaData}
      />
    )
    
    expect(screen.getByDisplayValue('Loaded question')).toBeInTheDocument()
    expect(screen.getByDisplayValue('Loaded answer')).toBeInTheDocument()
  })

  it('shows connection test button', () => {
    render(<QAPanel selectedPaper={mockPaper} onQAComplete={mockOnQAComplete} />)
    
    expect(screen.getByRole('button', { name: /test connection/i })).toBeInTheDocument()
  })

  it('tests LLM connection when test button is clicked', async () => {
    const { testLLMConnection } = await import('../../services/api')
    vi.mocked(testLLMConnection).mockResolvedValue({
      status: 'success',
      message: 'Connection successful',
    })
    
    render(<QAPanel selectedPaper={mockPaper} onQAComplete={mockOnQAComplete} />)
    
    const testButton = screen.getByRole('button', { name: /test connection/i })
    fireEvent.click(testButton)
    
    await waitFor(() => {
      expect(testLLMConnection).toHaveBeenCalled()
    })
    
    await waitFor(() => {
      expect(screen.getByText(/connection successful/i)).toBeInTheDocument()
    })
  })
})