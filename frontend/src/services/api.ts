/**
 * API client for Academic Paper Manager backend
 */
import axios, { AxiosInstance, AxiosResponse, AxiosError } from 'axios';
import {
  PaperResponse,
  PaperSearchRequest,
  PaperSearchResponse,
  PaperDownloadRequest,
  PaperDownloadResponse,
  PaperTranslationRequest,
  PaperTranslationResponse,
  TranslationStatsResponse,
  DownloadStatsResponse,
  QARequest,
  QAResponse,
  QAHistoryListResponse,
  QAHistoryUpdate,
  QATestRequest,
  QATestResponse,

  ConfigUpdateRequest,
  ConfigResponse,
  LLMTestResponse,
  StatusResponse,
  ErrorResponse,
  ApiResponse,
} from './types';

class ApiClient {
  private client: AxiosInstance;

  constructor(baseURL: string = '/api') {
    console.log('API Client initialized with baseURL:', baseURL);
    this.client = axios.create({
      baseURL,
      timeout: 30000,
      headers: {
        'Content-Type': 'application/json',
      },
    });

    // Request interceptor
    this.client.interceptors.request.use(
      (config) => {
        const fullUrl = `${config.baseURL || ''}${config.url}`;
        console.log(`API Request: ${config.method?.toUpperCase()} ${fullUrl}`);
        console.log('Request Config:', {
          method: config.method,
          url: config.url,
          baseURL: config.baseURL,
          fullUrl: fullUrl,
          headers: config.headers,
          data: config.data
        });
        return config;
      },
      (error) => {
        console.error('API Request Error:', error);
        console.error('Request Config:', error.config);
        return Promise.reject(error);
      }
    );

    // Response interceptor
    this.client.interceptors.response.use(
      (response) => {
        console.log(`API Response: ${response.status} ${response.config.url}`);
        return response;
      },
      (error: AxiosError) => {
        console.error('API Response Error:', error);
        return Promise.reject(this.handleError(error));
      }
    );
  }

  private handleError(error: AxiosError): ErrorResponse {
    if (error.response?.data) {
      // Server returned an error response
      return error.response.data as ErrorResponse;
    } else if (error.request) {
      // Network error
      return {
        error: true,
        message: 'ネットワークエラーが発生しました。接続を確認してください。',
        code: 'NETWORK_ERROR',
        timestamp: new Date().toISOString(),
      };
    } else {
      // Other error
      return {
        error: true,
        message: error.message || '予期しないエラーが発生しました。',
        code: 'UNKNOWN_ERROR',
        timestamp: new Date().toISOString(),
      };
    }
  }

  private async request<T>(
    method: 'GET' | 'POST' | 'PUT' | 'DELETE',
    url: string,
    data?: any
  ): Promise<ApiResponse<T>> {
    try {
      const response: AxiosResponse<T> = await this.client.request({
        method,
        url,
        data,
      });
      return response.data;
    } catch (error) {
      throw error; // Error is already handled by interceptor
    }
  }

  // Paper API methods
  async searchPapers(searchParams: PaperSearchRequest): Promise<ApiResponse<PaperSearchResponse>> {
    return this.request<PaperSearchResponse>('POST', '/search/', searchParams);
  }

  async getPapers(): Promise<ApiResponse<PaperResponse[]>> {
    return this.request<PaperResponse[]>('GET', '/papers');
  }

  async getPaper(id: number): Promise<ApiResponse<PaperResponse>> {
    return this.request<PaperResponse>('GET', `/papers/${id}`);
  }

  async addPaper(paperData: Omit<PaperResponse, 'id' | 'is_downloaded'>): Promise<ApiResponse<PaperResponse>> {
    return this.request<PaperResponse>('POST', '/papers/', paperData);
  }

  async downloadPapers(downloadRequest: PaperDownloadRequest): Promise<ApiResponse<PaperDownloadResponse>> {
    return this.request<PaperDownloadResponse>('POST', '/papers/download', downloadRequest);
  }

  async deletePaper(id: number): Promise<ApiResponse<{ message: string }>> {
    return this.request<{ message: string }>('DELETE', `/papers/${id}`);
  }

  async deletePapers(paperIds: number[]): Promise<ApiResponse<{ message: string; deleted_count: number }>> {
    return this.request<{ message: string; deleted_count: number }>('POST', '/papers/delete-multiple', {
      paper_ids: paperIds,
    });
  }

  async getPaperContent(id: number): Promise<ApiResponse<{ content: string; title: string }>> {
    return this.request<{ content: string; title: string }>('GET', `/papers/${id}/content`);
  }

  async translatePapers(translationRequest: PaperTranslationRequest): Promise<ApiResponse<PaperTranslationResponse>> {
    return this.request<PaperTranslationResponse>('POST', '/papers/translate', translationRequest);
  }

  async translatePaper(id: number): Promise<ApiResponse<{ message: string; translation: string }>> {
    return this.request<{ message: string; translation: string }>('POST', `/papers/translate/${id}`);
  }

  async getTranslationStats(): Promise<ApiResponse<TranslationStatsResponse>> {
    return this.request<TranslationStatsResponse>('GET', '/papers/translation-stats/');
  }

  async getUntranslatedPapers(skip: number = 0, limit: number = 100): Promise<ApiResponse<PaperResponse[]>> {
    return this.request<PaperResponse[]>('GET', `/papers/untranslated/list?skip=${skip}&limit=${limit}`);
  }

  async getDownloadStats(): Promise<ApiResponse<DownloadStatsResponse>> {
    return this.request<DownloadStatsResponse>('GET', '/papers/download-stats');
  }

  // Q&A API methods
  async askQuestion(qaRequest: QARequest): Promise<ApiResponse<QAResponse>> {
    return this.request<QAResponse>('POST', '/qa/ask', qaRequest);
  }

  async getQAHistory(paperId?: number): Promise<ApiResponse<QAHistoryListResponse>> {
    const url = paperId ? `/qa/history?paper_id=${paperId}` : '/qa/history';
    return this.request<QAHistoryListResponse>('GET', url);
  }

  async updateQAHistory(id: number, update: QAHistoryUpdate): Promise<ApiResponse<{ message: string }>> {
    return this.request<{ message: string }>('PUT', `/qa/history/${id}`, update);
  }

  async deleteQAHistory(id: number): Promise<ApiResponse<{ message: string }>> {
    return this.request<{ message: string }>('DELETE', `/qa/history/${id}`);
  }

  async testLLMConnection(testRequest?: QATestRequest): Promise<ApiResponse<QATestResponse>> {
    return this.request<QATestResponse>('POST', '/qa/test', testRequest || {});
  }

  // Settings API methods
  async getConfig(): Promise<ApiResponse<ConfigResponse>> {
    return this.request<ConfigResponse>('GET', '/settings/');
  }

  async updateConfig(configRequest: ConfigUpdateRequest): Promise<ApiResponse<ConfigResponse>> {
    return this.request<ConfigResponse>('PUT', '/settings/', configRequest);
  }

  async testLLMSettings(): Promise<ApiResponse<LLMTestResponse>> {
    return this.request<LLMTestResponse>('POST', '/settings/test-llm');
  }

  async testJournalAuth(journalId: string): Promise<ApiResponse<{
    success: boolean;
    message: string;
    response_time?: number;
    journal?: string;
    error_details?: string;
  }>> {
    return this.request<{
      success: boolean;
      message: string;
      response_time?: number;
      journal?: string;
      error_details?: string;
    }>('POST', `/settings/test-journal/${journalId}`);
  }

  // System API methods
  async getStatus(): Promise<ApiResponse<StatusResponse>> {
    return this.request<StatusResponse>('GET', '/status');
  }

  async healthCheck(): Promise<ApiResponse<{ status: string }>> {
    return this.request<{ status: string }>('GET', '/health');
  }
}

// Create and export a singleton instance
export const apiClient = new ApiClient();

// Export the class for testing purposes
export { ApiClient };

// Utility functions for error handling
export const isErrorResponse = (response: any): response is ErrorResponse => {
  return response && typeof response === 'object' && response.error === true;
};

export const getErrorMessage = (response: any): string => {
  if (isErrorResponse(response)) {
    return response.message;
  }
  return '予期しないエラーが発生しました。';
};

// Type guards for API responses
export const isPaperSearchResponse = (response: any): response is PaperSearchResponse => {
  return response && typeof response === 'object' && Array.isArray(response.papers);
};

export const isQAResponse = (response: any): response is QAResponse => {
  return response && typeof response === 'object' && 'question' in response && 'answer' in response;
};

export const isConfigResponse = (response: any): response is ConfigResponse => {
  return response && typeof response === 'object' && 'config' in response;
};

export const isPaperTranslationResponse = (response: any): response is PaperTranslationResponse => {
  return response && typeof response === 'object' && 'successful_translations' in response;
};

export const isTranslationStatsResponse = (response: any): response is TranslationStatsResponse => {
  return response && typeof response === 'object' && 'translation_percentage' in response;
};
