import React, { useState, useEffect, useCallback } from 'react';
import { History, Trash2, RefreshCw, AlertCircle, Clock } from 'lucide-react';
import { apiClient, isErrorResponse } from '../services/api';
import { QAHistoryResponse } from '../services/types';

interface HistoryPanelProps {
  selectedPaperId?: number;
  onHistorySelect?: (question: string, answer: string) => void;
  refreshTrigger?: number; // 外部からの更新トリガー
  qaPanel?: {
    setQuestion: (question: string) => void;
    setAnswer: (answer: string) => void;
  };
}

const HistoryPanel: React.FC<HistoryPanelProps> = ({ 
  selectedPaperId, 
  onHistorySelect,
  refreshTrigger,
  qaPanel
}) => {
  const [histories, setHistories] = useState<QAHistoryResponse[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [hoveredHistory, setHoveredHistory] = useState<QAHistoryResponse | null>(null);
  const [tooltipPosition, setTooltipPosition] = useState({ x: 0, y: 0 });

  const loadHistories = useCallback(async () => {
    setIsLoading(true);
    setError(null);

    try {
      const response = await apiClient.getQAHistory(selectedPaperId);
      console.log('API response for getQAHistory:', response);

      if (isErrorResponse(response)) {
        setError(response.message);
        setHistories([]);
      } else {
        setHistories(response.histories);
      }
    } catch (error) {
      console.error('Failed to load Q&A histories:', error);
      setError('履歴の読み込み中にエラーが発生しました。');
      setHistories([]);
    } finally {
      setIsLoading(false);
    }
  }, [selectedPaperId]);

  // 初回読み込みと選択論文変更時の読み込み
  useEffect(() => {
    loadHistories();
  }, [loadHistories]);

  // 外部からの更新トリガー
  useEffect(() => {
    if (refreshTrigger) {
      loadHistories();
    }
  }, [refreshTrigger, loadHistories]);

  const handleHistoryClick = useCallback((history: QAHistoryResponse) => {
    if (qaPanel) {
      qaPanel.setQuestion(history.question);
      qaPanel.setAnswer(history.answer);
    } else if (onHistorySelect) {
      onHistorySelect(history.question, history.answer);
    }
  }, [qaPanel, onHistorySelect]);

  const handleDeleteHistory = useCallback(async (historyId: number, event: React.MouseEvent) => {
    event.stopPropagation(); // 親要素のクリックイベントを防ぐ

    if (!confirm('この履歴を削除しますか？')) {
      return;
    }

    try {
      const response = await apiClient.deleteQAHistory(historyId);

      if (isErrorResponse(response)) {
        setError(response.message);
      } else {
        // 履歴を再読み込み
        await loadHistories();
      }
    } catch (error) {
      console.error('Failed to delete Q&A history:', error);
      setError('履歴の削除中にエラーが発生しました。');
    }
  }, [loadHistories]);

  const handleMouseEnter = useCallback((history: QAHistoryResponse, event: React.MouseEvent) => {
    setHoveredHistory(history);
    setTooltipPosition({ x: event.clientX, y: event.clientY });
  }, []);

  const handleMouseLeave = useCallback(() => {
    setHoveredHistory(null);
  }, []);

  const handleMouseMove = useCallback((event: React.MouseEvent) => {
    if (hoveredHistory) {
      setTooltipPosition({ x: event.clientX, y: event.clientY });
    }
  }, [hoveredHistory]);

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    return date.toLocaleString('ja-JP', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  return (
    <div className="bg-white rounded-lg shadow-md p-6">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <History className="w-5 h-5 text-orange-600" />
          <h3 className="text-lg font-semibold text-gray-900">Q&A履歴</h3>
          {selectedPaperId && (
            <span className="text-sm text-gray-500">
              (論文ID: {selectedPaperId})
            </span>
          )}
        </div>
        
        <button
          onClick={loadHistories}
          disabled={isLoading}
          className="p-2 text-gray-500 hover:text-gray-700 hover:bg-gray-100 rounded-md transition-colors"
          title="履歴を更新"
        >
          <RefreshCw className={`w-4 h-4 ${isLoading ? 'animate-spin' : ''}`} />
        </button>
      </div>

      {/* エラーメッセージ */}
      {error && (
        <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-md flex items-center gap-2">
          <AlertCircle className="w-4 h-4 text-red-600 flex-shrink-0" />
          <p className="text-sm text-red-800">{error}</p>
        </div>
      )}

      {/* ローディング状態 */}
      {isLoading && (
        <div className="flex items-center justify-center py-8">
          <RefreshCw className="w-6 h-6 animate-spin text-gray-400" />
          <span className="ml-2 text-gray-600">読み込み中...</span>
        </div>
      )}

      {/* 履歴一覧 */}
      {!isLoading && (
        <div className="space-y-2 max-h-96 overflow-y-auto">
          {histories.length === 0 ? (
            <div className="text-center py-8 text-gray-500">
              <History className="w-12 h-12 mx-auto mb-2 text-gray-300" />
              <p>Q&A履歴がありません</p>
              {selectedPaperId && (
                <p className="text-sm mt-1">この論文に対する質問をしてみてください</p>
              )}
            </div>
          ) : (
            histories.map((history) => (
              <div
                key={history.id}
                className="p-3 border border-gray-200 rounded-md hover:bg-gray-50 cursor-pointer transition-colors group"
                onClick={() => handleHistoryClick(history)}
                onMouseEnter={(e) => handleMouseEnter(history, e)}
                onMouseLeave={handleMouseLeave}
                onMouseMove={handleMouseMove}
              >
                <div className="flex items-start justify-between">
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-gray-900 truncate">
                      {history.question_preview}
                    </p>
                    <div className="flex items-center gap-2 mt-1">
                      <Clock className="w-3 h-3 text-gray-400" />
                      <span className="text-xs text-gray-500">
                        {formatDate(history.created_at)}
                      </span>
                    </div>
                  </div>
                  
                  <button
                    onClick={(e) => handleDeleteHistory(history.id, e)}
                    className="opacity-0 group-hover:opacity-100 p-1 text-gray-400 hover:text-red-600 transition-all"
                    title="履歴を削除"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {/* ツールチップ */}
      {hoveredHistory && (
        <div
          className="fixed z-50 max-w-md p-3 bg-gray-900 text-white text-sm rounded-md shadow-lg pointer-events-none"
          style={{
            left: tooltipPosition.x + 10,
            top: tooltipPosition.y - 10,
            transform: 'translateY(-100%)',
          }}
        >
          <div className="mb-2">
            <strong className="text-blue-300">Question:</strong>
            <p className="mt-1 text-gray-200">{hoveredHistory.question}</p>
          </div>
          <div>
            <strong className="text-green-300">Answer:</strong>
            <p className="mt-1 text-gray-200 line-clamp-4">
              {hoveredHistory.answer}
            </p>
          </div>
        </div>
      )}
    </div>
  );
};

export default HistoryPanel;