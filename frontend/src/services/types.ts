/**
 * TypeScript type definitions for API schemas
 */

// Common types
export interface ErrorResponse {
  error: boolean;
  message: string;
  code: string;
  details?: Record<string, any>;
  retry_after?: number;
  timestamp: string;
}

export interface SuccessResponse {
  success: boolean;
  message: string;
  data?: Record<string, any>;
  timestamp: string;
}

export interface MessageResponse {
  message: string;
  success: boolean;
  timestamp: string;
}

// Paper types
export interface PaperBase {
  title: string;
  authors: string;
  journal?: string;
  published_date: string; // ISO date string
  abstract: string;
  abstract_ja?: string;
}

export interface PaperResponse extends PaperBase {
  id?: number;
  arxiv_id?: string;
  pubmed_id?: string;
  pdf_path?: string;
  downloaded_at?: string;
  created_at?: string;
  updated_at?: string;
  is_downloaded: boolean;
  source: string;
}

export interface PaperSearchRequest {
  keywords?: string;
  start_date?: string;
  end_date?: string;
  sources?: string[];
  max_results?: number;
}

export interface PaperSearchResponse {
  papers: PaperResponse[];
  total_count: number;
  search_time: number;
  sources_searched: string[];
  failed_sources: Array<{ source: string; error: string }>;
  query: string;
  truncated: boolean;
  status_message?: string;
}

export interface PaperDownloadRequest {
  paper_ids: number[];
}

export interface PaperDownloadResponse {
  successful_downloads: number[];
  failed_downloads: Array<{ id: number; error: string }>;
  total_requested: number;
  total_successful: number;
  total_failed: number;
  message?: string;
  all_already_downloaded?: boolean;
}

export interface PaperTranslationRequest {
  paper_ids: number[];
}

export interface PaperTranslationResponse {
  successful_translations: number[];
  failed_translations: Array<{ id: number; error: string }>;
  total_requested: number;
  total_successful: number;
  total_failed: number;
}

export interface TranslationStatsResponse {
  total_papers: number;
  papers_with_abstracts: number;
  translated_papers: number;
  untranslated_papers: number;
  translation_percentage: number;
  cache_stats: {
    cache_size: number;
    cache_file_exists: boolean;
    cache_file_path: string;
  };
}

export interface DownloadStatsResponse {
  downloaded_papers_count: number;
  journal_breakdown: Record<string, number>;
  total_file_size_bytes: number;
  total_file_size_mb: number;
}

// Other types remain the same...
export interface PaperCreate extends PaperBase {
  arxiv_id?: string;
  pubmed_id?: string;
}

export interface PaperUpdate {
  title?: string;
  authors?: string;
  journal?: string;
  published_date?: string;
  abstract?: string;
  abstract_ja?: string;
  pdf_path?: string;
  downloaded_at?: string;
}

export interface PaperSearchResult {
  title: string;
  authors: string;
  journal?: string;
  published_date?: string;
  abstract: string;
  source: string;
  external_id: string;
  pdf_url?: string;
  entry_url?: string;
  categories?: string[];
}

export interface QAHistoryBase {
  question: string;
  answer: string;
}

export interface QAHistoryCreate extends QAHistoryBase {
  paper_id: number;
}

export interface QAHistoryUpdate {
  question?: string;
  answer?: string;
}

export interface QAHistoryResponse extends QAHistoryBase {
  id: number;
  paper_id: number;
  created_at: string;
  updated_at: string;
  question_preview: string;
  answer_preview: string;
}

export interface QARequest {
  paper_id: number;
  question: string;
}

export interface QAResponse {
  question: string;
  answer: string;
  paper_id: number;
  paper_title: string;
  processing_time: number;
  qa_history_id: number;
}

export interface QAHistoryListResponse {
  histories: QAHistoryResponse[];
  total_count: number;
  paper_id?: number;
}

export interface QATestRequest {
  test_question?: string;
}

export interface QATestResponse {
  success: boolean;
  response_text?: string;
  error_message?: string;
  response_time: number;
  llm_model?: string;
}

export interface AutoDownloadConfig {
  enabled: boolean;
  categories: string[];
  journals: string[];
  days_back: number;
}

export interface LLMConfig {
  provider: string;
  base_url: string;
  model: string;
  api_key?: string;
  timeout: number;
  max_tokens: number;
}

export interface TranslationConfig {
  enabled: boolean;
  provider: string;
  api_key?: string;
  target_language: string;
}

export interface JournalConfig {
  name: string;
  api_key?: string;
  username?: string;
  token?: string;
  info_url: string;
  enabled: boolean;
}

export interface AppConfig {
  auto_download: AutoDownloadConfig;
  llm: LLMConfig;
  translation: TranslationConfig;
  journals: Record<string, JournalConfig>;
}

export interface ConfigUpdateRequest {
  config: AppConfig;
}

export interface ConfigResponse {
  config: AppConfig;
  updated_at: string;
}

export interface LLMTestResponse {
  success: boolean;
  message: string;
  response_time?: number;
  model_name?: string;
  error_details?: string;
}

export interface StatusResponse {
  status: string;
  version: string;
  database_connected: boolean;
  llm_connected: boolean;
  services: Record<string, boolean>;
  uptime: number;
  timestamp: string;
}

export type ApiResponse<T> = T | ErrorResponse;
