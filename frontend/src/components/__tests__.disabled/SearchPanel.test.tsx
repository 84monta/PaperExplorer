import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '../../test/utils'
import SearchPanel from '../SearchPanel'

// Mock the API
vi.mock('../../services/api', () => ({
  searchPapers: vi.fn(),
}))

describe('SearchPanel', () => {
  const mockOnSearchResults = vi.fn()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('renders search form elements', () => {
    render(<SearchPanel onSearchResults={mockOnSearchResults} />)
    
    expect(screen.getByPlaceholderText(/enter keywords/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/start date/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/end date/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /search/i })).toBeInTheDocument()
  })

  it('enables search button when keywords are entered', async () => {
    render(<SearchPanel onSearchResults={mockOnSearchResults} />)
    
    const searchButton = screen.getByRole('button', { name: /search/i })
    const keywordsInput = screen.getByPlaceholderText(/enter keywords/i)
    
    expect(searchButton).toBeDisabled()
    
    fireEvent.change(keywordsInput, { target: { value: 'machine learning' } })
    
    await waitFor(() => {
      expect(searchButton).not.toBeDisabled()
    })
  })

  it('performs search when form is submitted', async () => {
    const { searchPapers } = await import('../../services/api')
    const mockSearchResults = {
      papers: [
        {
          id: 1,
          title: 'Test Paper',
          authors: 'Test Author',
          abstract: 'Test abstract',
        },
      ],
      total_count: 1,
    }
    
    vi.mocked(searchPapers).mockResolvedValue(mockSearchResults)
    
    render(<SearchPanel onSearchResults={mockOnSearchResults} />)
    
    const keywordsInput = screen.getByPlaceholderText(/enter keywords/i)
    const searchButton = screen.getByRole('button', { name: /search/i })
    
    fireEvent.change(keywordsInput, { target: { value: 'machine learning' } })
    fireEvent.click(searchButton)
    
    await waitFor(() => {
      expect(searchPapers).toHaveBeenCalledWith({
        keywords: 'machine learning',
        sources: ['arxiv', 'pubmed'],
        max_results: 100,
      })
    })
    
    await waitFor(() => {
      expect(mockOnSearchResults).toHaveBeenCalledWith(mockSearchResults.papers)
    })
  })

  it('includes date range in search when provided', async () => {
    const { searchPapers } = await import('../../services/api')
    vi.mocked(searchPapers).mockResolvedValue({ papers: [], total_count: 0 })
    
    render(<SearchPanel onSearchResults={mockOnSearchResults} />)
    
    const keywordsInput = screen.getByPlaceholderText(/enter keywords/i)
    const startDateInput = screen.getByLabelText(/start date/i)
    const endDateInput = screen.getByLabelText(/end date/i)
    const searchButton = screen.getByRole('button', { name: /search/i })
    
    fireEvent.change(keywordsInput, { target: { value: 'test' } })
    fireEvent.change(startDateInput, { target: { value: '2024-01-01' } })
    fireEvent.change(endDateInput, { target: { value: '2024-01-31' } })
    fireEvent.click(searchButton)
    
    await waitFor(() => {
      expect(searchPapers).toHaveBeenCalledWith({
        keywords: 'test',
        start_date: '2024-01-01',
        end_date: '2024-01-31',
        sources: ['arxiv', 'pubmed'],
        max_results: 100,
      })
    })
  })

  it('shows loading state during search', async () => {
    const { searchPapers } = await import('../../services/api')
    vi.mocked(searchPapers).mockImplementation(
      () => new Promise(resolve => setTimeout(() => resolve({ papers: [], total_count: 0 }), 100))
    )
    
    render(<SearchPanel onSearchResults={mockOnSearchResults} />)
    
    const keywordsInput = screen.getByPlaceholderText(/enter keywords/i)
    const searchButton = screen.getByRole('button', { name: /search/i })
    
    fireEvent.change(keywordsInput, { target: { value: 'test' } })
    fireEvent.click(searchButton)
    
    expect(screen.getByText(/searching/i)).toBeInTheDocument()
    expect(searchButton).toBeDisabled()
    
    await waitFor(() => {
      expect(screen.queryByText(/searching/i)).not.toBeInTheDocument()
    })
  })

  it('handles search errors gracefully', async () => {
    const { searchPapers } = await import('../../services/api')
    vi.mocked(searchPapers).mockRejectedValue(new Error('Search failed'))
    
    render(<SearchPanel onSearchResults={mockOnSearchResults} />)
    
    const keywordsInput = screen.getByPlaceholderText(/enter keywords/i)
    const searchButton = screen.getByRole('button', { name: /search/i })
    
    fireEvent.change(keywordsInput, { target: { value: 'test' } })
    fireEvent.click(searchButton)
    
    await waitFor(() => {
      expect(screen.getByText(/search failed/i)).toBeInTheDocument()
    })
  })

  it('validates date range', async () => {
    render(<SearchPanel onSearchResults={mockOnSearchResults} />)
    
    const keywordsInput = screen.getByPlaceholderText(/enter keywords/i)
    const startDateInput = screen.getByLabelText(/start date/i)
    const endDateInput = screen.getByLabelText(/end date/i)
    const searchButton = screen.getByRole('button', { name: /search/i })
    
    fireEvent.change(keywordsInput, { target: { value: 'test' } })
    fireEvent.change(startDateInput, { target: { value: '2024-01-31' } })
    fireEvent.change(endDateInput, { target: { value: '2024-01-01' } })
    fireEvent.click(searchButton)
    
    await waitFor(() => {
      expect(screen.getByText(/end date must be after start date/i)).toBeInTheDocument()
    })
  })

  it('allows source selection', () => {
    render(<SearchPanel onSearchResults={mockOnSearchResults} />)
    
    const arxivCheckbox = screen.getByLabelText(/arxiv/i)
    const pubmedCheckbox = screen.getByLabelText(/pubmed/i)
    
    expect(arxivCheckbox).toBeChecked()
    expect(pubmedCheckbox).toBeChecked()
    
    fireEvent.click(arxivCheckbox)
    expect(arxivCheckbox).not.toBeChecked()
  })

  it('prevents search with no sources selected', async () => {
    render(<SearchPanel onSearchResults={mockOnSearchResults} />)
    
    const keywordsInput = screen.getByPlaceholderText(/enter keywords/i)
    const arxivCheckbox = screen.getByLabelText(/arxiv/i)
    const pubmedCheckbox = screen.getByLabelText(/pubmed/i)
    const searchButton = screen.getByRole('button', { name: /search/i })
    
    fireEvent.change(keywordsInput, { target: { value: 'test' } })
    fireEvent.click(arxivCheckbox)
    fireEvent.click(pubmedCheckbox)
    
    expect(searchButton).toBeDisabled()
  })
})