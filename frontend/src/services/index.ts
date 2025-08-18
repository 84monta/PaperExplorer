/**
 * Services module exports
 */

// API client
export { apiClient, ApiClient, isErrorResponse, getErrorMessage } from './api';

// Type definitions
export * from './types';

// Error handling
export {
  ApiError,
  createAppError,
  getErrorMessage as getErrorMessageFromError,
  shouldRetry,
  getRetryDelay,
  getLocalizedErrorMessage,
  withRetry,
  DEFAULT_RETRY_CONFIG,
} from './errorHandler';

export type { AppError, RetryConfig } from './errorHandler';