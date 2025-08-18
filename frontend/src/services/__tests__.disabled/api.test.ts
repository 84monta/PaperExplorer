import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { http, HttpResponse } from 'msw'
import { server } from '../../test/setup'
import * as api from '../api'
import { createMockPaper, createMockQAHistory, createMockSettings } from '../../test/utils'

describe('API Client', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    server.resetHandlers()
  })

  describe('Papers API', () => {
    it('fetches papers successfully', async () => {
      const mockPapers = [createMockPaper(), createMockPaper({ id: 2, title: 'Paper 2' })]
      
      server.use(
        http.get('/api/papers', () => {
          return HttpResponse.json(mockPapers)
        })
      )

      const result = await api.fetchPapers()
      expect(result).toEqual(mockPapers)
    })

    it('handles papers fetch error', async () => {
      server.use(
        rest.get('/api/papers', (req, res, ctx) => {
          return res(ctx.status(500), ctx.json({ detail: 'Server error' }))
        })
      )

      await expect(api.fetchPapers()).rejects.toThrow()
    })

    it('searches papers with correct parameters', async () => {
      const mockSearchResult = {
        papers: [createMockPaper()],
        total_count: 1,
        search_time: 1.5,
        sources_searched: ['arxiv'],
        failed_sources: [],
        query: 'machine learning',
        date_range: { start_date: null, end_date: null }
      }

      server.use(
        rest.post('/api/search/', (req, res, ctx) => {
          return res(ctx.json(mockSearchResult))
        })
      )

      const searchParams = {
        keywords: 'machine learning',
        sources: ['arxiv'],
        max_results: 50
      }

      const result = await api.searchPapers(searchParams)
      expect(result).toEqual(mockSearchResult)
    })

    it('downloads papers successfully', async () => {
      const mockDownloadResult = {
        success_count: 2,
        failed_count: 0,
        downloaded_papers: [1, 2],
        failed_papers: [],
        message: 'Downloaded 2 papers successfully'
      }

      server.use(
        rest.post('/api/papers/download', (req, res, ctx) => {
          return res(ctx.json(mockDownloadResult))
        })
      )

      const result = await api.downloadPapers([1, 2])
      expect(result).toEqual(mockDownloadResult)
    })

    it('deletes papers successfully', async () => {
      server.use(
        rest.delete('/api/papers/batch', (req, res, ctx) => {
          return res(ctx.json({ message: 'Deleted 2 papers' }))
        })
      )

      const result = await api.deletePapers([1, 2])
      expect(result).toEqual({ message: 'Deleted 2 papers' })
    })

    it('fetches paper content successfully', async () => {
      const mockContent = {
        paper_id: 1,
        content: 'This is the paper content...',
        page_count: 10,
        file_path: '/path/to/paper.pdf'
      }

      server.use(
        rest.get('/api/papers/1/content', (req, res, ctx) => {
          return res(ctx.json(mockContent))
        })
      )

      const result = await api.fetchPaperContent(1)
      expect(result).toEqual(mockContent)
    })
  })

  describe('QA API', () => {
    it('asks question successfully', async () => {
      const mockQAResponse = createMockQAHistory()

      server.use(
        rest.post('/api/qa/ask', (req, res, ctx) => {
          return res(ctx.json(mockQAResponse))
        })
      )

      const questionData = {
        paper_id: 1,
        question: 'What is this paper about?'
      }

      const result = await api.askQuestion(questionData)
      expect(result).toEqual(mockQAResponse)
    })

    it('fetches QA history successfully', async () => {
      const mockHistory = [createMockQAHistory(), createMockQAHistory({ id: 2 })]

      server.use(
        rest.get('/api/qa/history', (req, res, ctx) => {
          return res(ctx.json(mockHistory))
        })
      )

      const result = await api.fetchQAHistory()
      expect(result).toEqual(mockHistory)
    })

    it('updates QA history successfully', async () => {
      const updatedQA = createMockQAHistory({ answer: 'Updated answer' })

      server.use(
        rest.put('/api/qa/history/1', (req, res, ctx) => {
          return res(ctx.json(updatedQA))
        })
      )

      const result = await api.updateQAHistory(1, { answer: 'Updated answer' })
      expect(result).toEqual(updatedQA)
    })

    it('deletes QA history successfully', async () => {
      server.use(
        rest.delete('/api/qa/history/1', (req, res, ctx) => {
          return res(ctx.json({ message: 'QA history deleted' }))
        })
      )

      const result = await api.deleteQAHistory(1)
      expect(result).toEqual({ message: 'QA history deleted' })
    })

    it('tests LLM connection successfully', async () => {
      const mockTestResult = {
        status: 'success',
        message: 'Connection successful',
        response_time: 0.5
      }

      server.use(
        rest.post('/api/qa/test-llm', (req, res, ctx) => {
          return res(ctx.json(mockTestResult))
        })
      )

      const result = await api.testLLMConnection()
      expect(result).toEqual(mockTestResult)
    })
  })

  describe('Settings API', () => {
    it('fetches settings successfully', async () => {
      const mockSettings = createMockSettings()

      server.use(
        rest.get('/api/settings', (req, res, ctx) => {
          return res(ctx.json(mockSettings))
        })
      )

      const result = await api.fetchSettings()
      expect(result).toEqual(mockSettings)
    })

    it('updates settings successfully', async () => {
      const updatedSettings = createMockSettings({
        auto_download: { enabled: false, categories: [], journals: [], days_back: 7 }
      })

      server.use(
        rest.put('/api/settings', (req, res, ctx) => {
          return res(ctx.json(updatedSettings))
        })
      )

      const result = await api.updateSettings(updatedSettings)
      expect(result).toEqual(updatedSettings)
    })

    it('tests settings connection successfully', async () => {
      const mockTestResult = {
        status: 'success',
        message: 'All connections successful'
      }

      server.use(
        rest.post('/api/settings/test-llm', (req, res, ctx) => {
          return res(ctx.json(mockTestResult))
        })
      )

      const result = await api.testSettingsConnection()
      expect(result).toEqual(mockTestResult)
    })
  })

  describe('Error Handling', () => {
    it('handles network errors', async () => {
      server.use(
        rest.get('/api/papers', (req, res, ctx) => {
          return res.networkError('Network error')
        })
      )

      await expect(api.fetchPapers()).rejects.toThrow()
    })

    it('handles 404 errors', async () => {
      server.use(
        rest.get('/api/papers/999', (req, res, ctx) => {
          return res(ctx.status(404), ctx.json({ detail: 'Paper not found' }))
        })
      )

      await expect(api.fetchPaperContent(999)).rejects.toThrow()
    })

    it('handles validation errors', async () => {
      server.use(
        rest.post('/api/search/', (req, res, ctx) => {
          return res(
            ctx.status(422),
            ctx.json({
              detail: [
                {
                  loc: ['body', 'keywords'],
                  msg: 'field required',
                  type: 'value_error.missing'
                }
              ]
            })
          )
        })
      )

      await expect(api.searchPapers({ keywords: '', sources: ['arxiv'] })).rejects.toThrow()
    })

    it('handles server errors with retry', async () => {
      let callCount = 0
      server.use(
        rest.get('/api/papers', (req, res, ctx) => {
          callCount++
          if (callCount < 3) {
            return res(ctx.status(500), ctx.json({ detail: 'Server error' }))
          }
          return res(ctx.json([]))
        })
      )

      // Assuming the API client has retry logic
      const result = await api.fetchPapers()
      expect(result).toEqual([])
      expect(callCount).toBe(3)
    })
  })

  describe('Request Interceptors', () => {
    it('includes correct headers', async () => {
      let requestHeaders: Record<string, string> = {}
      
      server.use(
        rest.get('/api/papers', (req, res, ctx) => {
          requestHeaders = Object.fromEntries(req.headers.entries())
          return res(ctx.json([]))
        })
      )

      await api.fetchPapers()
      
      expect(requestHeaders['content-type']).toBe('application/json')
      expect(requestHeaders['accept']).toBe('application/json')
    })

    it('handles timeout correctly', async () => {
      server.use(
        rest.get('/api/papers', (req, res, ctx) => {
          return res(ctx.delay(10000)) // 10 second delay
        })
      )

      // Assuming the API client has a timeout of 5 seconds
      await expect(api.fetchPapers()).rejects.toThrow(/timeout/i)
    })
  })

  describe('Response Interceptors', () => {
    it('transforms response data correctly', async () => {
      const mockPaper = createMockPaper()
      
      server.use(
        rest.get('/api/papers/1', (req, res, ctx) => {
          return res(ctx.json(mockPaper))
        })
      )

      const result = await api.fetchPaperContent(1)
      
      // Assuming the API client transforms dates
      expect(typeof result.created_at).toBe('string')
    })

    it('handles empty responses', async () => {
      server.use(
        rest.get('/api/papers', (req, res, ctx) => {
          return res(ctx.json([]))
        })
      )

      const result = await api.fetchPapers()
      expect(result).toEqual([])
    })
  })
})