/**
 * Custom hook for API operations with loading and error states
 */
import { useState, useCallback } from 'react';
import { isErrorResponse, AppError, createAppError } from '../services';

export interface UseApiState<T> {
  data: T | null;
  loading: boolean;
  error: AppError | null;
}

export interface UseApiActions<T> {
  execute: (...args: any[]) => Promise<T | null>;
  reset: () => void;
  setData: (data: T | null) => void;
  setError: (error: AppError | null) => void;
}

export type UseApiReturn<T> = UseApiState<T> & UseApiActions<T>;

export function useApi<T>(
  apiFunction: (...args: any[]) => Promise<any>,
  initialData: T | null = null
): UseApiReturn<T> {
  const [data, setData] = useState<T | null>(initialData);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<AppError | null>(null);

  const execute = useCallback(
    async (...args: any[]): Promise<T | null> => {
      try {
        setLoading(true);
        setError(null);

        const response = await apiFunction(...args);

        if (isErrorResponse(response)) {
          const appError = createAppError(response);
          setError(appError);
          return null;
        }

        setData(response);
        return response;
      } catch (err) {
        const appError = createAppError(err);
        setError(appError);
        return null;
      } finally {
        setLoading(false);
      }
    },
    [apiFunction]
  );

  const reset = useCallback(() => {
    setData(initialData);
    setError(null);
    setLoading(false);
  }, [initialData]);

  const setDataCallback = useCallback((newData: T | null) => {
    setData(newData);
  }, []);

  const setErrorCallback = useCallback((newError: AppError | null) => {
    setError(newError);
  }, []);

  return {
    data,
    loading,
    error,
    execute,
    reset,
    setData: setDataCallback,
    setError: setErrorCallback,
  };
}

// Specialized hooks for common operations
export function useAsyncOperation<T>() {
  return useApi<T>(() => Promise.resolve(null));
}

export function useMutation<TData, TVariables = void>(
  mutationFn: (variables: TVariables) => Promise<TData>
) {
  const { execute, ...rest } = useApi(mutationFn);

  const mutate = useCallback(
    (variables: TVariables) => execute(variables),
    [execute]
  );

  return {
    mutate,
    ...rest,
  };
}