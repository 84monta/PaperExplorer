import React, { useState, useMemo, useCallback, useEffect } from 'react';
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
  selectedPapers?: number[];
  onSelectionChange?: (selectedIds: number[]) => void;
  onDownload?: (paperIds: number[]) => void;
  onDelete?: (paperIds: number[]) => void;
  onTranslate?: (paperIds: number[]) => void;
  onPaperClick?: (paper: PaperResponse) => void;
  onPaperSelect?: (paper: PaperResponse) => void;
  selectedPaperId?: number;
  showSelectionMode?: boolean;
  loading?: boolean;
  autoLoad?: boolean;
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
  autoLoad = true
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

  const handleSelectAll = useCallback(() => {
    if (!onSelectionChange) return;
    const allIds = filteredPapers.map(p => p.id).filter((id): id is number => id !== undefined);
    const isAllSelected = allIds.length > 0 && allIds.every(id => selectedPapers.includes(id));
    if (isAllSelected) {
      onSelectionChange(selectedPapers.filter(id => !allIds.includes(id)));
    } else {
      onSelectionChange([...new Set([...selectedPapers, ...allIds])]);
    }
  }, [filteredPapers, selectedPapers, onSelectionChange]);

  const handleSelectPaper = useCallback((paperId: number) => {
    if (!onSelectionChange) return;
    if (selectedPapers.includes(paperId)) {
      onSelectionChange(selectedPapers.filter(id => id !== paperId));
    } else {
      onSelectionChange([...selectedPapers, paperId]);
    }
  }, [selectedPapers, onSelectionChange]);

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
      await handler(selectedPapers);
    } finally {
      setActionLoading(prev => ({ ...prev, [action]: false }));
    }
  }, [handler, selectedPapers]);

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
        isAllSelected={filteredPapers.length > 0 && filteredPapers.every(p => p.id && selectedPapers.includes(p.id))}
        isPartiallySelected={selectedPapers.length > 0 && !filteredPapers.every(p => p.id && selectedPapers.includes(p.id))}
        onSort={handleSort}
        onSelectAll={handleSelectAll}
        onSelectPaper={handleSelectPaper}
        onPaperClick={handlePaperClick}
        showFilters={showFilters}
        filters={filters}
        onFilterChange={handleFilterChange}
      />
    </div>
  );
};

export default PaperList;
