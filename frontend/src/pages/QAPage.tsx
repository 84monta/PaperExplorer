import React, { useState, useCallback, useRef } from 'react';
import SearchPanel from '../components/SearchPanel';
import PaperList from '../components/PaperList';
import QAPanel, { QAPanelRef } from '../components/QAPanel';
import HistoryPanel from '../components/HistoryPanel';
import { useQA } from '../hooks/useQA';
import { apiClient, isErrorResponse } from '../services/api';
import { PaperResponse, PaperSearchRequest } from '../services/types';

const QAPage: React.FC = () => {
  const {
    selectedPaper,
    historyRefreshTrigger,
    selectPaper,
    handleQAComplete,
    handleHistorySelect,
  } = useQA();

  const [searchResults, setSearchResults] = useState<PaperResponse[]>([]);
  const [searchLoading, setSearchLoading] = useState(false);
  const [searchError, setSearchError] = useState<string | null>(null);
  const [resultCount, setResultCount] = useState<number>(0);
  
  // QAPanelの状態を管理するためのref
  const qaPanelRef = useRef<QAPanelRef>(null);

  // 検索実行
  const handleSearch = useCallback(async (params: PaperSearchRequest) => {
    setSearchLoading(true);
    setSearchError(null);

    try {
      const response = await apiClient.searchPapers(params);

      if (isErrorResponse(response)) {
        setSearchError(response.message);
        setSearchResults([]);
        setResultCount(0);
      } else {
        setSearchResults(response.papers);
        setResultCount(response.total_count);
        setSearchError(null);
      }
    } catch (error) {
      console.error('Search failed:', error);
      setSearchError('検索中にエラーが発生しました。');
      setSearchResults([]);
      setResultCount(0);
    } finally {
      setSearchLoading(false);
    }
  }, []);

  // 検索結果クリア
  const handleClearSearch = useCallback(() => {
    setSearchResults([]);
    setResultCount(0);
    setSearchError(null);
  }, []);

  return (
    <div className="max-w-7xl mx-auto space-y-6">
      {/* ページタイトル */}
      <div className="text-center">
        <h2 className="text-2xl font-bold text-gray-900 mb-2">
          論文Q&A機能
        </h2>
        <p className="text-gray-600">
          論文を検索・選択して、LLMを使った質問応答を行えます
        </p>
      </div>

      {/* 検索パネル */}
      <SearchPanel 
        onSearch={handleSearch}
        loading={searchLoading}
        error={searchError}
        resultCount={resultCount}
        onClear={handleClearSearch}
      />

      {/* メインコンテンツエリア */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* 左側: 論文一覧 */}
        <div className="space-y-6">
          <PaperList 
            papers={searchResults.length > 0 ? searchResults : undefined}
            onPaperSelect={selectPaper}
            selectedPaperId={selectedPaper?.id}
            showSelectionMode={true}
            loading={searchLoading}
            autoLoad={searchResults.length === 0}
          />
        </div>

        {/* 右側: Q&Aパネルと履歴 */}
        <div className="space-y-6">
          <QAPanel 
            ref={qaPanelRef}
            selectedPaper={selectedPaper}
            onQAComplete={handleQAComplete}
          />
          
          <HistoryPanel 
            selectedPaperId={selectedPaper?.id}
            onHistorySelect={handleHistorySelect}
            refreshTrigger={historyRefreshTrigger}
            qaPanel={qaPanelRef.current || undefined}
          />
        </div>
      </div>
    </div>
  );
};

export default QAPage;
