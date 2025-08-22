import React, { useState, useMemo, useCallback, useEffect } from 'react';
import { getPaperUniqueId } from '../../utils/formatters';
import { FileText } from 'lucide-react';
import { PaperResponse } from '../../services/types';
import { apiClient, isErrorResponse } from '../../services/api';
import { useNotificationHelpers } from '../../hooks/useNotification';
import { LoadingSpinner } from '../UI/LoadingSpinner';
import { FadeIn } from '../UI/AnimatedTransitions';
import { PaperListToolbar } from './PaperListToolbar';
import { PaperListTable } from './PaperListTable';
import { SortConfig } from './SortableHeader';

interface PaperListProps {
  papers?: PaperResponse[];
  selectedPapers?: string[];
  onSelectionChange?: (selectedIds: string[]) => void;
  onDownload?: (paperIds: number[]) => void;
  onDelete?: (paperIds: number[]) => void;
  onTranslate?: (paperIds: number[]) => void;
  onPaperClick?: (paper: PaperResponse) => void;
  onPaperSelect?: (paper: PaperResponse) => void;
  selectedPaperId?: number;
  showSelectionMode?: boolean;
  loading?: boolean;
  autoLoad?: boolean;
  maxResults?: number;
}

interface FilterConfig {
  [key: string]: string;
}

const PaperList: React.FC<PaperListProps> = ({
  papers: propPapers,
  selectedPapers = [],
  onSelectionChange,
  onDownload,
  onDelete,
  onTranslate,
  onPaperClick,
  onPaperSelect,
  selectedPaperId,
  showSelectionMode = false,
  loading: propLoading = false,
  autoLoad = true,
  maxResults = 50
}) => {
  const [papers, setPapers] = useState<PaperResponse[]>(propPapers || []);
  const [loading, setLoading] = useState(propLoading);
  const [error, setError] = useState<string | null>(null);
  const [sortConfig, setSortConfig] = useState<SortConfig>({ key: null, direction: 'asc' });
  const [filters, setFilters] = useState<FilterConfig>({});
  const [showFilters, setShowFilters] = useState(false);
  const [actionLoading, setActionLoading] = useState<{ [key: string]: boolean }>({});
  
  const { showError, showWarning } = useNotificationHelpers();

  const loadPapers = useCallback(async () => {
    if (!autoLoad || propPapers) return;
    setLoading(true);
    setError(null);
    try {
      const response = await apiClient.getPapers();
      if (isErrorResponse(response)) {
        setError(response.message);
        showError('論文の読み込みに失敗しました', response.message);
        setPapers([]);
      } else {
        setPapers(response);
        if (response.length === 0) {
          showWarning('論文が見つかりませんでした', '検索を実行して論文を追加してください');
        }
      }
    } catch (error) {
      const errorMessage = '論文の読み込み中にエラーが発生しました。';
      setError(errorMessage);
      showError(errorMessage);
      setPapers([]);
    } finally {
      setLoading(false);
    }
  }, [autoLoad, propPapers, showError, showWarning]);

  useEffect(() => {
    if(autoLoad) {
      loadPapers();
    }
  }, [autoLoad, loadPapers]);

  useEffect(() => {
    if (propPapers) {
      setPapers(propPapers);
      setLoading(propLoading);
    }
  }, [propPapers, propLoading]);

  const sortedPapers = useMemo(() => {
    if (!sortConfig.key) return papers;
    return [...papers].sort((a, b) => {
      const aValue = a[sortConfig.key!];
      const bValue = b[sortConfig.key!];
      if (aValue === null || aValue === undefined) return 1;
      if (bValue === null || bValue === undefined) return -1;
      if (typeof aValue === 'string' && typeof bValue === 'string') {
        return sortConfig.direction === 'asc' ? aValue.localeCompare(bValue) : bValue.localeCompare(aValue);
      }
      if (aValue < bValue) return sortConfig.direction === 'asc' ? -1 : 1;
      if (aValue > bValue) return sortConfig.direction === 'asc' ? 1 : -1;
      return 0;
    });
  }, [papers, sortConfig]);

  const filteredPapers = useMemo(() => {
    if (!Array.isArray(sortedPapers)) return [];
    return sortedPapers.filter(paper => 
      Object.entries(filters).every(([key, value]) => {
        if (!value) return true;
        const paperValue = paper[key as keyof PaperResponse];
        if (paperValue === null || paperValue === undefined) return false;
        return String(paperValue).toLowerCase().includes(value.toLowerCase());
      })
    );
  }, [sortedPapers, filters]);

  const handleSort = useCallback((key: keyof PaperResponse) => {
    setSortConfig(prev => ({ key, direction: prev.key === key && prev.direction === 'asc' ? 'desc' : 'asc' }));
  }, []);

  const handleFilterChange = useCallback((key: string, value: string) => {
    setFilters(prev => ({ ...prev, [key]: value }));
  }, []);

  const handleSelectPaper = useCallback((paper: PaperResponse) => {
    const uniqueId = getPaperUniqueId(paper);
    if (!onSelectionChange) {
      return;
    }
    const isSelected = selectedPapers.includes(uniqueId);
    let newSelection: string[];
    if (isSelected) {
      newSelection = selectedPapers.filter(id => id !== uniqueId);
    } else {
      newSelection = [...selectedPapers, uniqueId];
    }
    onSelectionChange(newSelection);
  }, [selectedPapers, onSelectionChange]);

  const handleSelectAll = useCallback(() => {
    if (!onSelectionChange) return;
    const allVisibleIds = filteredPapers.map(p => getPaperUniqueId(p));
    const allVisibleSelected = allVisibleIds.length > 0 && allVisibleIds.every(id => selectedPapers.includes(id));

    if (allVisibleSelected) {
      // Deselect all visible papers
      const newSelection = selectedPapers.filter(id => !allVisibleIds.includes(id));
      onSelectionChange(newSelection);
    } else {
      // Select all visible papers
      const newSelection = [...new Set([...selectedPapers, ...allVisibleIds])];
      onSelectionChange(newSelection);
    }
  }, [filteredPapers, selectedPapers, onSelectionChange]);

  const handlePaperClick = useCallback((paper: PaperResponse) => {
    if (showSelectionMode && onPaperSelect) {
      onPaperSelect(paper);
    } else if (onPaperClick) {
      onPaperClick(paper);
    }
  }, [showSelectionMode, onPaperSelect, onPaperClick]);

  const createActionHandler = (action: string, handler?: (ids: number[]) => void) => useCallback(async () => {
    if (!handler || selectedPapers.length === 0) return;

    setActionLoading(prev => ({ ...prev, [action]: true }));
    try {
      const dbPaperIds: number[] = [];
      for (const uniqueId of selectedPapers) {
        if (uniqueId.startsWith('db-')) {
          dbPaperIds.push(parseInt(uniqueId.replace('db-', ''), 10));
        } else {
          // This is a paper that is not yet in the database
          const paperToAdd = papers.find(p => getPaperUniqueId(p) === uniqueId);
          if (paperToAdd) {
            const response = await apiClient.addPaper(paperToAdd);
            if (!isErrorResponse(response) && response.id) {
              dbPaperIds.push(response.id);
            } else {
              showError(`論文「${paperToAdd.title}」の保存に失敗しました。`);
            }
          }
        }
      }

      if (dbPaperIds.length > 0) {
        await handler(dbPaperIds);
      }
    } finally {
      setActionLoading(prev => ({ ...prev, [action]: false }));
    }
  }, [handler, selectedPapers, papers, showError]);

  const handleDownload = createActionHandler('download', onDownload);
  const handleDelete = createActionHandler('delete', onDelete);
  const handleTranslate = createActionHandler('translate', onTranslate);

  if (loading) {
    return (
      <FadeIn>
        <div className="bg-white rounded-lg shadow overflow-hidden">
          <div className="p-8 text-center">
            <LoadingSpinner size="lg" className="mx-auto mb-4" />
            <p className="text-gray-500">論文を読み込み中...</p>
          </div>
        </div>
      </FadeIn>
    );
  }

  if (error) {
    return (
      <FadeIn>
        <div className="bg-white rounded-lg shadow overflow-hidden">
          <div className="p-8 text-center text-red-500">
            <FileText className="w-12 h-12 mx-auto mb-2" />
            <p>{error}</p>
            <button onClick={loadPapers} className="mt-4 px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700">
              再試行
            </button>
          </div>
        </div>
      </FadeIn>
    );
  }

  return (
    <div className="bg-white rounded-lg shadow overflow-hidden">
      <PaperListToolbar 
        filteredPapersCount={filteredPapers.length}
        selectedPapersCount={selectedPapers.length}
        selectedPaperId={selectedPaperId}
        showSelectionMode={showSelectionMode}
        autoLoad={autoLoad}
        loading={loading}
        actionLoading={actionLoading}
        showFilters={showFilters}
        onLoadPapers={loadPapers}
        onShowFiltersToggle={() => setShowFilters(prev => !prev)}
        onDownload={handleDownload}
        onTranslate={handleTranslate}
        onDelete={handleDelete}
      />
        <PaperListTable 
          filteredPapers={filteredPapers}
          selectedPapers={selectedPapers}
          sortConfig={sortConfig}
          showSelectionMode={showSelectionMode}
          selectedPaperId={selectedPaperId}
          isAllSelected={filteredPapers.length > 0 && filteredPapers.every(p => selectedPapers.includes(getPaperUniqueId(p)))}
          isPartiallySelected={selectedPapers.length > 0 && !filteredPapers.every(p => selectedPapers.includes(getPaperUniqueId(p)))}
          onSort={handleSort}
          onSelectAll={handleSelectAll}
          onSelectPaper={handleSelectPaper}
          onPaperClick={handlePaperClick}
          showFilters={showFilters}
          filters={filters}
          onFilterChange={handleFilterChange}
          maxResults={maxResults}
        />
    </div>
  );
};

export default PaperList;
