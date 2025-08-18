import { useState, useCallback } from 'react';
import { QAResponse, PaperResponse } from '../services/types';

/**
 * Q&A機能を管理するカスタムフック
 */
export const useQA = () => {
  const [selectedPaper, setSelectedPaper] = useState<PaperResponse | null>(null);
  const [historyRefreshTrigger, setHistoryRefreshTrigger] = useState(0);

  // 論文選択
  const selectPaper = useCallback((paper: PaperResponse | null) => {
    setSelectedPaper(paper);
  }, []);

  // Q&A完了時の処理
  const handleQAComplete = useCallback((_qaResponse: QAResponse) => {
    // 履歴を更新するためのトリガーを発火
    setHistoryRefreshTrigger(prev => prev + 1);
  }, []);

  // 履歴選択時の処理（QAPanel内で処理されるため、ここでは空の実装）
  const handleHistorySelect = useCallback((historyQuestion: string, historyAnswer: string) => {
    // この処理はQAPanelコンポーネント内で直接処理される
    console.log('History selected:', { historyQuestion, historyAnswer });
  }, []);

  return {
    // State
    selectedPaper,
    historyRefreshTrigger,
    
    // Actions
    selectPaper,
    handleQAComplete,
    handleHistorySelect,
  };
};