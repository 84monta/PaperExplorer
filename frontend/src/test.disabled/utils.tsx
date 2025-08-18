import React, { ReactElement } from 'react'
import { render, RenderOptions } from '@testing-library/react'
import { BrowserRouter } from 'react-router-dom'

// Custom render function that includes providers
const AllTheProviders = ({ children }: { children: React.ReactNode }) => {
  return (
    <BrowserRouter>
      {children}
    </BrowserRouter>
  )
}

const customRender = (
  ui: ReactElement,
  options?: Omit<RenderOptions, 'wrapper'>
) => render(ui, { wrapper: AllTheProviders, ...options })

export * from '@testing-library/react'
export { customRender as render }

// Mock data factories
export const createMockPaper = (overrides = {}) => ({
  id: 1,
  title: 'Test Paper',
  authors: 'Test Author',
  journal: 'Test Journal',
  published_date: '2024-01-01',
  abstract: 'Test abstract',
  abstract_ja: 'テスト要約',
  arxiv_id: '2401.00001',
  pubmed_id: null,
  pdf_path: '/path/to/test.pdf',
  downloaded_at: '2024-01-01T12:00:00Z',
  created_at: '2024-01-01T10:00:00Z',
  updated_at: '2024-01-01T10:00:00Z',
  is_downloaded: true,
  source: 'arxiv',
  ...overrides,
})

export const createMockQAHistory = (overrides = {}) => ({
  id: 1,
  paper_id: 1,
  question: 'What is the main contribution?',
  answer: 'The main contribution is...',
  created_at: '2024-01-01T10:00:00Z',
  updated_at: '2024-01-01T10:00:00Z',
  ...overrides,
})

export const createMockSettings = (overrides = {}) => ({
  auto_download: {
    enabled: true,
    categories: ['cs.AI', 'cs.LG'],
    journals: ['Nature', 'Science'],
    days_back: 3,
  },
  llm: {
    provider: 'lm_studio',
    base_url: 'http://localhost:1234',
    model: 'test-model',
    api_key: null,
  },
  translation: {
    enabled: true,
    provider: 'google',
    api_key: 'test-key',
  },
  ...overrides,
})