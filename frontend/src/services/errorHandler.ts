/**
 * Error handling utilities for API responses
 */
import { ErrorResponse } from './types';

export interface AppError {
  message: string;
  code: string;
  details?: Record<string, any>;
  retryAfter?: number;
  timestamp: string;
}

export class ApiError extends Error {
  public readonly code: string;
  public readonly details?: Record<string, any>;
  public readonly retryAfter?: number;
  public readonly timestamp: string;

  constructor(errorResponse: ErrorResponse) {
    super(errorResponse.message);
    this.name = 'ApiError';
    this.code = errorResponse.code;
    this.details = errorResponse.details;
    this.retryAfter = errorResponse.retry_after;
    this.timestamp = errorResponse.timestamp;
  }

  public isRetryable(): boolean {
    return this.retryAfter !== undefined && this.retryAfter > 0;
  }

  public isNetworkError(): boolean {
    return this.code === 'NETWORK_ERROR';
  }

  public isValidationError(): boolean {
    return this.code === 'VALIDATION_ERROR';
  }

  public isServerError(): boolean {
    return this.code.startsWith('SERVER_');
  }
}

export const createAppError = (error: any): AppError => {
  if (error instanceof ApiError) {
    return {
      message: error.message,
      code: error.code,
      details: error.details,
      retryAfter: error.retryAfter,
      timestamp: error.timestamp,
    };
  }

  if (error && typeof error === 'object' && error.error === true) {
    // ErrorResponse object
    return {
      message: error.message || '予期しないエラーが発生しました。',
      code: error.code || 'UNKNOWN_ERROR',
      details: error.details,
      retryAfter: error.retry_after,
      timestamp: error.timestamp || new Date().toISOString(),
    };
  }

  if (error instanceof Error) {
    return {
      message: error.message,
      code: 'CLIENT_ERROR',
      timestamp: new Date().toISOString(),
    };
  }

  return {
    message: '予期しないエラーが発生しました。',
    code: 'UNKNOWN_ERROR',
    timestamp: new Date().toISOString(),
  };
};

export const getErrorMessage = (error: any): string => {
  const appError = createAppError(error);
  return appError.message;
};

export const shouldRetry = (error: any): boolean => {
  const appError = createAppError(error);
  return appError.retryAfter !== undefined && appError.retryAfter > 0;
};

export const getRetryDelay = (error: any): number => {
  const appError = createAppError(error);
  return appError.retryAfter || 0;
};

// Error message translations
export const ERROR_MESSAGES: Record<string, string> = {
  NETWORK_ERROR: 'ネットワークエラーが発生しました。接続を確認してください。',
  VALIDATION_ERROR: '入力内容に問題があります。',
  SERVER_ERROR: 'サーバーエラーが発生しました。',
  NOT_FOUND: '要求されたリソースが見つかりません。',
  UNAUTHORIZED: '認証が必要です。',
  FORBIDDEN: 'アクセス権限がありません。',
  TIMEOUT: 'リクエストがタイムアウトしました。',
  RATE_LIMIT: 'リクエスト制限に達しました。しばらく待ってから再試行してください。',
  LLM_CONNECTION_ERROR: 'LLMサービスに接続できません。設定を確認してください。',
  PDF_DOWNLOAD_ERROR: 'PDFのダウンロードに失敗しました。',
  SEARCH_ERROR: '論文検索に失敗しました。',
  DATABASE_ERROR: 'データベースエラーが発生しました。',
  UNKNOWN_ERROR: '予期しないエラーが発生しました。',
};

export const getLocalizedErrorMessage = (code: string, fallback?: string): string => {
  return ERROR_MESSAGES[code] || fallback || ERROR_MESSAGES.UNKNOWN_ERROR;
};

// Retry configuration
export interface RetryConfig {
  maxRetries: number;
  baseDelay: number;
  maxDelay: number;
  backoffFactor: number;
}

export const DEFAULT_RETRY_CONFIG: RetryConfig = {
  maxRetries: 3,
  baseDelay: 1000, // 1 second
  maxDelay: 10000, // 10 seconds
  backoffFactor: 2,
};

export const calculateRetryDelay = (
  attempt: number,
  config: RetryConfig = DEFAULT_RETRY_CONFIG
): number => {
  const delay = config.baseDelay * Math.pow(config.backoffFactor, attempt - 1);
  return Math.min(delay, config.maxDelay);
};

export const withRetry = async <T>(
  operation: () => Promise<T>,
  config: RetryConfig = DEFAULT_RETRY_CONFIG
): Promise<T> => {
  let lastError: any;

  for (let attempt = 1; attempt <= config.maxRetries; attempt++) {
    try {
      return await operation();
    } catch (error) {
      lastError = error;
      
      if (attempt === config.maxRetries) {
        break;
      }

      const appError = createAppError(error);
      
      // Don't retry validation errors or client errors
      if (appError.code === 'VALIDATION_ERROR' || appError.code.startsWith('CLIENT_')) {
        break;
      }

      const delay = appError.retryAfter 
        ? appError.retryAfter * 1000 
        : calculateRetryDelay(attempt, config);
      
      console.log(`Retrying operation in ${delay}ms (attempt ${attempt}/${config.maxRetries})`);
      await new Promise(resolve => setTimeout(resolve, delay));
    }
  }

  throw lastError;
};