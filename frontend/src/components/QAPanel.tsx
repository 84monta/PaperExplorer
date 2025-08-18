import { useState, useCallback, useImperativeHandle, forwardRef } from 'react';
import { MessageSquare, Send, AlertCircle, CheckCircle } from 'lucide-react';
import { apiClient, isErrorResponse } from '../services/api';
import { QARequest, QAResponse, PaperResponse } from '../services/types';
import { LoadingButton } from './UI/LoadingSpinner';
import { FadeIn, ScaleIn } from './UI/AnimatedTransitions';
import { useNotificationHelpers } from '../hooks/useNotification';

interface QAPanelProps {
  selectedPaper: PaperResponse | null;
  onQAComplete?: (qaResponse: QAResponse) => void;
  initialQuestion?: string;
  initialAnswer?: string;
}

export interface QAPanelRef {
  setQuestion: (question: string) => void;
  setAnswer: (answer: string) => void;
}

const QAPanel = forwardRef<QAPanelRef, QAPanelProps>(({ 
  selectedPaper, 
  onQAComplete,
  initialQuestion = '',
  initialAnswer = ''
}, ref) => {
  const [question, setQuestion] = useState(initialQuestion);
  const [answer, setAnswer] = useState(initialAnswer);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [isAnswerEdited, setIsAnswerEdited] = useState(false);
  
  const { showSuccess, showError } = useNotificationHelpers();

  const handleAskQuestion = useCallback(async () => {
    if (!selectedPaper || !question.trim()) {
      showError('論文を選択し、質問を入力してください。');
      return;
    }

    setIsLoading(true);
    setError(null);
    setSuccess(null);

    try {
      const qaRequest: QARequest = {
        paper_id: selectedPaper.id,
        question: question.trim(),
      };

      const response = await apiClient.askQuestion(qaRequest);

      if (isErrorResponse(response)) {
        setError(response.message);
        showError('質問の処理に失敗しました', response.message);
      } else {
        setAnswer(response.answer);
        setIsAnswerEdited(false);
        setSuccess('回答を取得しました。');
        showSuccess('回答を取得しました');
        
        // 親コンポーネントに通知
        if (onQAComplete) {
          onQAComplete(response);
        }
      }
    } catch (error) {
      console.error('Q&A request failed:', error);
      const errorMessage = '質問の処理中にエラーが発生しました。';
      setError(errorMessage);
      showError(errorMessage);
    } finally {
      setIsLoading(false);
    }
  }, [selectedPaper, question, onQAComplete, showError, showSuccess]);

  const handleAnswerChange = useCallback((value: string) => {
    setAnswer(value);
    setIsAnswerEdited(true);
    setSuccess(null);
  }, []);

  const handleClear = useCallback(() => {
    setQuestion('');
    setAnswer('');
    setError(null);
    setSuccess(null);
    setIsAnswerEdited(false);
  }, []);

  // 外部から状態を制御するためのref
  useImperativeHandle(ref, () => ({
    setQuestion: (newQuestion: string) => {
      setQuestion(newQuestion);
      setError(null);
      setSuccess(null);
    },
    setAnswer: (newAnswer: string) => {
      setAnswer(newAnswer);
      setIsAnswerEdited(false);
      setError(null);
      setSuccess(null);
    }
  }), []);

  // const isAskDisabled = !selectedPaper || !question.trim() || isLoading;

  return (
    <FadeIn>
      <div className="bg-white rounded-lg shadow-md p-6">
        <div className="flex items-center gap-2 mb-4">
          <MessageSquare className="w-5 h-5 text-purple-600" />
          <h3 className="text-lg font-semibold text-gray-900">Q&A機能</h3>
        </div>

        {/* 選択された論文の表示 */}
        {selectedPaper ? (
          <ScaleIn>
            <div className="mb-4 p-3 bg-blue-50 rounded-md border border-blue-200">
              <p className="text-sm font-medium text-blue-900 mb-1">選択中の論文:</p>
              <p className="text-sm text-blue-800 line-clamp-2">{selectedPaper.title}</p>
              <p className="text-xs text-blue-600 mt-1">著者: {selectedPaper.authors}</p>
            </div>
          </ScaleIn>
        ) : (
          <div className="mb-4 p-3 bg-gray-50 rounded-md border border-gray-200">
            <p className="text-sm text-gray-600">論文を選択してください</p>
          </div>
        )}

      {/* エラー・成功メッセージ */}
      {error && (
        <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-md flex items-center gap-2">
          <AlertCircle className="w-4 h-4 text-red-600 flex-shrink-0" />
          <p className="text-sm text-red-800">{error}</p>
        </div>
      )}

      {success && (
        <div className="mb-4 p-3 bg-green-50 border border-green-200 rounded-md flex items-center gap-2">
          <CheckCircle className="w-4 h-4 text-green-600 flex-shrink-0" />
          <p className="text-sm text-green-800">{success}</p>
        </div>
      )}

      {/* 質問入力エリア */}
      <div className="mb-4">
        <label htmlFor="question" className="block text-sm font-medium text-gray-700 mb-2">
          Question
        </label>
        <textarea
          id="question"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="論文について質問を入力してください..."
          className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-purple-500 focus:border-transparent resize-none"
          rows={3}
          disabled={isLoading}
        />
      </div>

      {/* ASKボタン */}
      <div className="mb-4 flex gap-2">
        <LoadingButton
          isLoading={isLoading}
          onClick={handleAskQuestion}
          disabled={!selectedPaper || !question.trim()}
          className="bg-purple-600 hover:bg-purple-700"
        >
          <Send className="w-4 h-4 mr-2" />
          ASK
        </LoadingButton>

        <button
          onClick={handleClear}
          disabled={isLoading}
          className="px-4 py-2 border border-gray-300 text-gray-700 rounded-md hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-gray-500 focus:ring-offset-2 transition-colors"
        >
          クリア
        </button>
      </div>

      {/* 回答表示エリア */}
      <div>
        <div className="flex items-center justify-between mb-2">
          <label htmlFor="answer" className="block text-sm font-medium text-gray-700">
            Answer
          </label>
          {isAnswerEdited && (
            <span className="text-xs text-orange-600 bg-orange-100 px-2 py-1 rounded">
              編集済み
            </span>
          )}
        </div>
        <textarea
          id="answer"
          value={answer}
          onChange={(e) => handleAnswerChange(e.target.value)}
          placeholder="回答がここに表示されます..."
          className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-purple-500 focus:border-transparent resize-none"
          rows={6}
          disabled={isLoading}
        />
        <p className="text-xs text-gray-500 mt-1">
          回答は編集可能です。編集した内容は自動的に保存されます。
        </p>
        </div>
      </div>
    </FadeIn>
  );
});

QAPanel.displayName = 'QAPanel';

export default QAPanel;