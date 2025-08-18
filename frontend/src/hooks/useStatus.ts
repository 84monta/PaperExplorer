import { useState, useCallback } from 'react';
import { StatusInfo } from '../components/Layout/Header';

export const useStatus = (initialStatus: StatusInfo = { type: 'idle', message: '準備完了' }) => {
  const [status, setStatus] = useState<StatusInfo>(initialStatus);

  const updateStatus = useCallback((newStatus: Partial<StatusInfo>) => {
    setStatus(prev => ({ ...prev, ...newStatus }));
  }, []);

  const setIdle = useCallback((message: string = '準備完了') => {
    setStatus({ type: 'idle', message });
  }, []);

  const setProcessing = useCallback((message: string, progress?: number) => {
    setStatus({ type: 'processing', message, progress });
  }, []);

  const setSuccess = useCallback((message: string) => {
    setStatus({ type: 'success', message });
  }, []);

  const setError = useCallback((message: string) => {
    setStatus({ type: 'error', message });
  }, []);

  const resetToIdle = useCallback(() => {
    setTimeout(() => {
      setIdle();
    }, 3000);
  }, [setIdle]);

  return {
    status,
    updateStatus,
    setIdle,
    setProcessing,
    setSuccess,
    setError,
    resetToIdle
  };
};

export default useStatus;