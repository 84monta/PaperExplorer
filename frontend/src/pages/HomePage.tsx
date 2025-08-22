import React, { useState, useCallback, useEffect } from 'react';
import { DownloadCloud, FileText, Database, ChevronDown } from 'lucide-react';
import SearchPanel from '../components/SearchPanel';
import PaperList from '../components/PaperList';
import { PaperResponse, PaperSearchRequest, DownloadStatsResponse } from '../services/types';
import { apiClient, isErrorResponse } from '../services/api';
import { useNotificationHelpers } from '../hooks/useNotification';

const HomePage: React.FC = () => {
  const [allPapers, setAllPapers] = useState<PaperResponse[]>([]);
  const [selectedPapers, setSelectedPapers] = useState<string[]>([]);
  const [loading, setLoading] = useState(true); // Start with loading true for initial load
  const [error, setError] = useState<string | null>(null);
  const [searchParams, setSearchParams] = useState<PaperSearchRequest>({
    keywords: '',
    start_date: undefined,
    end_date: undefined,
    sources: ['arxiv', 'pubmed'],
    max_results: 50,
  });
  const { showSuccess, showError, showWarning } = useNotificationHelpers();

  // Initial load of local papers
  const loadLocalPapers = useCallback(async () => {
    setLoading(true);
    try {
      const response = await apiClient.getPapers();
      if (isErrorResponse(response)) {
        showError('保存済み論文の読み込みに失敗しました', response.message);
        return [];
      } else {
        return response;
      }
    } catch (e) {
      showError('保存済み論文の読み込み中にエラーが発生しました');
      return [];
    } finally {
      setLoading(false);
    }
  }, [showError]);

  useEffect(() => {
    loadLocalPapers().then(setAllPapers);
  }, [loadLocalPapers]);

  // Merge local and remote papers, prioritizing local ones
  const mergePapers = (
    localPapers: PaperResponse[], 
    remotePapers: PaperResponse[]
  ): PaperResponse[] => {
    const paperMap = new Map<string, PaperResponse>();

    // Add local papers first to prioritize them
    localPapers.forEach(p => {
      const key = p.arxiv_id || p.pubmed_id || p.title;
      paperMap.set(key, p);  // Keep the original is_downloaded value from backend
    });

    // Add remote papers if they don't already exist in the map
    remotePapers.forEach(p => {
      const key = p.arxiv_id || p.pubmed_id || p.title;
      if (!paperMap.has(key)) {
        paperMap.set(key, { ...p, is_downloaded: false });
      }
    });

    return Array.from(paperMap.values());
  };

  // Search handler
  const handleSearch = useCallback(async (searchParams: PaperSearchRequest) => {
    setLoading(true);
    setError(null);
    setSearchParams(searchParams); // 検索パラメータを保存
    try {
      console.log('Searching with params:', searchParams);
      const searchResponse = await apiClient.searchPapers(searchParams);
      if (isErrorResponse(searchResponse)) {
        showError('検索に失敗しました', searchResponse.message);
        setAllPapers(await loadLocalPapers()); // On failure, show local papers
      } else {
        const localPapersResponse = await apiClient.getPapers();
        const currentLocalPapers = isErrorResponse(localPapersResponse) || !Array.isArray(localPapersResponse) 
          ? [] 
          : localPapersResponse;

        const mergedPapers = mergePapers(currentLocalPapers, searchResponse.papers);
        setAllPapers(mergedPapers);

        // Show notifications based on search status
        if (searchResponse.failed_sources && searchResponse.failed_sources.length > 0) {
          searchResponse.failed_sources.forEach(failure => {
            showWarning(`${failure.source}の検索に失敗しました`, failure.error);
          });
        }

        if (searchResponse.status_message && searchResponse.status_message.includes('timeout')) {
          showWarning('検索がタイムアウトしました', '30秒以内に処理が完了しませんでした。条件を絞って再度お試しください。');
        } else if (searchResponse.truncated) {
          showWarning('検索結果が100件を超えました', '結果を100件に制限して表示しています。');
        } else if (searchResponse.papers.length > 0) {
          showSuccess(`${searchResponse.papers.length}件の論文が見つかりました`);
        } else if (!searchResponse.failed_sources || searchResponse.failed_sources.length === 0) {
          // Show nothing if no papers found and no errors
        }
      }
    } catch (err) {
      console.error('Caught error in handleSearch:', err);
      showError('検索中に予期しないエラーが発生しました');
      setAllPapers(await loadLocalPapers()); // On failure, show local papers
    } finally {
      setLoading(false);
    }
  }, [loadLocalPapers, showError, showSuccess, showWarning]);

  // Generic handler to refresh the paper list after an action
  const refreshPaperList = async () => {
    try {
      const papers = await loadLocalPapers();
      // 論文リストが空でない場合のみ更新する
      if (papers && papers.length > 0) {
        setAllPapers(papers);
      }
      setSelectedPapers([]);
    } catch (error) {
      // エラー時は現在の論文リストを維持する
      console.error('Failed to refresh paper list:', error);
      setSelectedPapers([]);
    }
  };

  // Download handler
  const handleDownload = useCallback(async (paperIds: number[]) => {
    try {
      const response = await apiClient.downloadPapers({ paper_ids: paperIds });
      if (isErrorResponse(response)) {
        showError('ダウンロードに失敗しました', response.message);
      } else {
        // すべての論文が既にダウンロード済みの場合、特別なメッセージを表示
        if (response.all_already_downloaded) {
          showSuccess(response.message || '選択した論文はすべてダウンロード済みです');
        } else {
          showSuccess(`${response.successful_downloads.length}件の論文をダウンロードしました`);
        }
        await refreshPaperList();
      }
    } catch (e) {
      showError('ダウンロード中にエラーが発生しました');
    }
  }, [showError, showSuccess]);

  // Translate handler
  const handleTranslate = useCallback(async (paperIds: number[]) => {
    try {
      const response = await apiClient.translatePapers({ paper_ids: paperIds });
      if (isErrorResponse(response)) {
        showError('翻訳に失敗しました', response.message);
      } else {
        showSuccess(`${response.successful_translations.length}件の論文の翻訳を開始しました`);
        // Note: Translation is async, so we might not see immediate results.
        // A small delay before refresh could be useful.
        setTimeout(() => refreshPaperList(), 1000);
      }
    } catch (e) {
      showError('翻訳中にエラーが発生しました');
    }
  }, [showError, showSuccess]);

  // Delete handler
  const handleDelete = useCallback(async (paperIds: number[]) => {
    try {
      const response = await apiClient.deletePapers(paperIds);
      if (isErrorResponse(response)) {
        showError('削除に失敗しました', response.message);
      } else {
        showSuccess(response.message);
        // Optimistically remove from state for faster UI update
        setAllPapers(prev => prev.filter(p => p.id !== undefined && !paperIds.includes(p.id)));
        setSelectedPapers([]);
      }
    } catch (e) {
      showError('削除中にエラーが発生しました');
    }
  }, [showError, showSuccess]);

  return (
    <div className="max-w-7xl mx-auto space-y-6">
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-md p-4">
          <p className="text-sm text-red-700">{error}</p>
        </div>
      )}

      <SearchPanel onSearch={handleSearch} loading={loading} />

      <DownloadStats />

      <div>
        <h3 className="text-lg font-semibold text-gray-900 mb-4">論文一覧</h3>
        <PaperList
          papers={allPapers}
          selectedPapers={selectedPapers}
          onSelectionChange={setSelectedPapers}
          onDownload={handleDownload}
          onTranslate={handleTranslate}
          onDelete={handleDelete}
          loading={loading}
          autoLoad={false} // We now control loading from this page
          maxResults={searchParams.max_results}
        />
      </div>
    </div>
  );
};

// DownloadStats component
const DownloadStats: React.FC = () => {
  const [stats, setStats] = useState<DownloadStatsResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [isJournalBreakdownOpen, setJournalBreakdownOpen] = useState(false);

  const loadStats = useCallback(async () => {
    setLoading(true);
    try {
      const response = await apiClient.getDownloadStats();
      if (!isErrorResponse(response)) {
        setStats(response);
      }
    } catch (error) {
      console.error('Failed to load download stats:', error);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadStats();
  }, [loadStats]);

  if (loading || !stats) {
    return (
      <div className="bg-white rounded-lg shadow-md p-6">
        <div className="animate-pulse">
          <div className="h-4 bg-gray-200 rounded w-1/4 mb-4"></div>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            {[...Array(4)].map((_, i) => (
              <div key={i} className="h-16 bg-gray-200 rounded"></div>
            ))}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-lg shadow-md p-6">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold text-gray-900 flex items-center">
          <DownloadCloud className="w-5 h-5 mr-2" />
          ダウンロード済み論文(分析対象)統計
        </h3>
        <button
          onClick={loadStats}
          className="text-sm text-blue-600 hover:text-blue-800 transition-colors"
        >
          更新
        </button>
      </div>
      
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <StatCard
          label="ダウンロード済み論文数"
          value={stats.downloaded_papers_count}
          color="blue"
        />
        <StatCard
          label="合計ファイルサイズ"
          value={`${stats.total_file_size_mb} MB`}
          color="green"
        />
      </div>
      
      {stats && stats.journal_breakdown && Object.keys(stats.journal_breakdown).length > 0 && (
        <div className="mt-4">
          <button 
            onClick={() => setJournalBreakdownOpen(!isJournalBreakdownOpen)}
            className="w-full flex justify-between items-center text-md font-semibold text-gray-800 mb-2 focus:outline-none"
          >
            <h4>ジャーナル別内訳</h4>
            <ChevronDown
              className={`w-5 h-5 transition-transform ${
                isJournalBreakdownOpen ? 'transform rotate-180' : ''
              }`}
            />
          </button>
          {isJournalBreakdownOpen && (
            <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-2">
              {Object.entries(stats.journal_breakdown).map(([journal, count]) => (
                <div key={journal} className="bg-gray-50 p-2 rounded-md text-sm">
                  <span className="font-medium text-gray-700">{journal}:</span>
                  <span className="text-gray-600 ml-2">{count}件</span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};

interface StatCardProps {
  label: string;
  value: string | number;
  color: 'blue' | 'green' | 'purple' | 'orange';
}

const StatCard: React.FC<StatCardProps> = ({ label, value, color }) => {
  const colorClasses = {
    blue: 'bg-blue-50 text-blue-700 border-blue-200',
    green: 'bg-green-50 text-green-700 border-green-200',
    purple: 'bg-purple-50 text-purple-700 border-purple-200',
    orange: 'bg-orange-50 text-orange-700 border-orange-200',
  };

  return (
    <div className={`p-4 rounded-lg border ${colorClasses[color]}`}>
      <div className="text-2xl font-bold">{value}</div>
      <div className="text-sm font-medium">{label}</div>
    </div>
  );
};

export default HomePage;
