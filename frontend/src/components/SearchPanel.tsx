import React, { useState, useCallback } from 'react';
import { Search, Calendar, Loader2, RefreshCw, AlertCircle } from 'lucide-react';
import { LoadingButton } from './UI/LoadingSpinner';
import { SlideIn } from './UI/AnimatedTransitions';
import { useNotificationHelpers } from '../hooks/useNotification';
import { PaperSearchRequest } from '../services/types';

interface SearchPanelProps {
  onSearch: (params: PaperSearchRequest) => void;
  loading?: boolean;
  error?: string | null;
  resultCount?: number;
  onClear?: () => void;
}

const SearchPanel: React.FC<SearchPanelProps> = ({
  onSearch,
  loading = false,
  error = null,
  resultCount,
  onClear
}) => {
  const [searchParams, setSearchParams] = useState<PaperSearchRequest>({
    keywords: '',
    start_date: undefined,
    end_date: undefined,
    sources: ['arxiv', 'pubmed'],
    max_results: 50,
  });

  const [isExpanded, setIsExpanded] = useState(false);
  const { showWarning } = useNotificationHelpers();

  const getDefaultDates = useCallback(() => {
    const endDate = new Date();
    const startDate = new Date();
    startDate.setDate(startDate.getDate() - 30);
    
    return {
      start_date: startDate.toISOString().split('T')[0],
      end_date: endDate.toISOString().split('T')[0]
    };
  }, []);

  const handleSearch = useCallback(() => {
    if (!searchParams.keywords || !searchParams.keywords.trim()) {
      showWarning('キーワードを入力してください');
      return;
    }

    if (!searchParams.sources || searchParams.sources.length === 0) {
      showWarning('検索対象を選択してください');
      return;
    }

    const { start_date: defaultStart, end_date: defaultEnd } = getDefaultDates();
    const finalParams: PaperSearchRequest = {
      ...searchParams,
      start_date: searchParams.start_date || defaultStart,
      end_date: searchParams.end_date || defaultEnd,
      keywords: searchParams.keywords?.trim(),
    };

    onSearch(finalParams);
  }, [searchParams, onSearch, getDefaultDates, showWarning]);

  const handleKeyPress = useCallback((e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !loading) {
      handleSearch();
    }
  }, [handleSearch, loading]);

  const updateSearchParams = useCallback((updates: Partial<PaperSearchRequest>) => {
    setSearchParams(prev => ({ ...prev, ...updates }));
  }, []);

  const toggleSource = useCallback((source: 'arxiv' | 'pubmed') => {
    const currentSources = searchParams.sources || [];
    setSearchParams(prev => ({
      ...prev,
      sources: currentSources.includes(source)
        ? currentSources.filter(s => s !== source)
        : [...currentSources, source]
    }));
  }, [searchParams.sources]);

  const handleClear = useCallback(() => {
    setSearchParams({
      keywords: '',
      start_date: undefined,
      end_date: undefined,
      sources: ['arxiv', 'pubmed'],
      max_results: 50,
    });
    onClear?.();
  }, [onClear]);

  const today = new Date().toISOString().split('T')[0];
  const maxResultsOptions = [10, 20, 50, 100, 200];

  return (
    <div className="bg-white rounded-lg shadow-sm border border-gray-200 overflow-hidden">
      <div className="p-4">
        <div className="flex items-center space-x-3">
          <div className="flex-1 relative">
            <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
              <Search className="h-5 w-5 text-gray-400" />
            </div>
            <input
              type="text"
              placeholder="キーワードを入力してください（例：machine learning, neural network）"
              value={searchParams.keywords}
              onChange={(e) => updateSearchParams({ keywords: e.target.value })}
              onKeyPress={handleKeyPress}
              disabled={loading}
              className="block w-full pl-10 pr-3 py-2 border border-gray-300 rounded-md leading-5 bg-white placeholder-gray-500 focus:outline-none focus:placeholder-gray-400 focus:ring-1 focus:ring-blue-500 focus:border-blue-500 disabled:bg-gray-50 disabled:text-gray-500"
            />
          </div>

          <LoadingButton
            isLoading={loading}
            onClick={handleSearch}
            disabled={!searchParams.keywords || !searchParams.keywords.trim()}
            className="bg-blue-600 hover:bg-blue-700"
          >
            <Search className="w-4 h-4 mr-2" />
            検索
          </LoadingButton>

          <button
            onClick={() => setIsExpanded(!isExpanded)}
            className="inline-flex items-center px-3 py-2 border border-gray-300 text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 transition-colors"
          >
            <Calendar className="w-4 h-4" />
            <span className="ml-1">詳細</span>
          </button>
        </div>

        {error && (
          <div className="mt-3 p-3 bg-red-50 border border-red-200 rounded-md">
            <div className="flex items-center">
              <AlertCircle className="w-5 h-5 text-red-400 mr-2" />
              <span className="text-sm text-red-700">{error}</span>
            </div>
          </div>
        )}

        {resultCount !== undefined && (
          <div className="mt-3 flex items-center justify-between">
            <span className="text-sm text-gray-600">
              {resultCount}件の論文が見つかりました
            </span>
            {resultCount > 0 && (
              <button
                onClick={handleClear}
                className="inline-flex items-center text-sm text-gray-500 hover:text-gray-700 transition-colors"
              >
                <RefreshCw className="w-4 h-4 mr-1" />
                クリア
              </button>
            )}
          </div>
        )}
      </div>

      {isExpanded && (
        <SlideIn direction="down" duration={300}>
          <div className="border-t border-gray-200 bg-gray-50 p-4">
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                開始日
              </label>
              <input
                type="date"
                value={searchParams.start_date || ''}
                onChange={(e) => updateSearchParams({ start_date: e.target.value })}
                max={searchParams.end_date || today}
                disabled={loading}
                className="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-1 focus:ring-blue-500 focus:border-blue-500 disabled:bg-gray-50 disabled:text-gray-500"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                終了日
              </label>
              <input
                type="date"
                value={searchParams.end_date || ''}
                onChange={(e) => updateSearchParams({ end_date: e.target.value })}
                min={searchParams.start_date}
                max={today}
                disabled={loading}
                className="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-1 focus:ring-blue-500 focus:border-blue-500 disabled:bg-gray-50 disabled:text-gray-500"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                最大表示件数
              </label>
              <select
                value={searchParams.max_results}
                onChange={(e) => updateSearchParams({ max_results: parseInt(e.target.value) })}
                disabled={loading}
                className="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-1 focus:ring-blue-500 focus:border-blue-500 disabled:bg-gray-50 disabled:text-gray-500"
              >
                {maxResultsOptions.map(option => (
                  <option key={option} value={option}>{option}件</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                検索対象
              </label>
              <div className="space-y-2">
                <label className="inline-flex items-center">
                  <input
                    type="checkbox"
                    checked={searchParams.sources?.includes('arxiv')}
                    onChange={() => toggleSource('arxiv')}
                    disabled={loading}
                    className="rounded border-gray-300 text-blue-600 shadow-sm focus:border-blue-300 focus:ring focus:ring-blue-200 focus:ring-opacity-50 disabled:bg-gray-50"
                  />
                  <span className="ml-2 text-sm text-gray-700">arXiv</span>
                </label>
                <label className="inline-flex items-center">
                  <input
                    type="checkbox"
                    checked={searchParams.sources?.includes('pubmed')}
                    onChange={() => toggleSource('pubmed')}
                    disabled={loading}
                    className="rounded border-gray-300 text-blue-600 shadow-sm focus:border-blue-300 focus:ring focus:ring-blue-200 focus:ring-opacity-50 disabled:bg-gray-50"
                  />
                  <span className="ml-2 text-sm text-gray-700">PubMed</span>
                </label>
              </div>
            </div>
          </div>

          <div className="mt-4 p-3 bg-blue-50 border border-blue-200 rounded-md">
            <h4 className="text-sm font-medium text-blue-800 mb-1">検索のヒント</h4>
            <ul className="text-xs text-blue-700 space-y-1">
              <li>• 複数のキーワードはスペースで区切ってください</li>
              <li>• 英語のキーワードを使用することを推奨します</li>
              <li>• 日付を指定しない場合は過去30日間が対象になります</li>
              <li>• より具体的なキーワードを使用すると精度が向上します</li>
            </ul>
          </div>
          </div>
        </SlideIn>
      )}

      {loading && (
        <div className="border-t border-gray-200 bg-gray-50 p-4">
          <div className="flex items-center justify-center space-x-2">
            <Loader2 className="w-5 h-5 animate-spin text-blue-500" />
            <span className="text-sm text-gray-600">論文を検索中...</span>
          </div>
        </div>
      )}
    </div>
  );
};

export default SearchPanel;
