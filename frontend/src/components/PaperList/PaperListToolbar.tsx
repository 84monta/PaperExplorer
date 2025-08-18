import React from 'react';
import { Download, Trash2, Filter, RefreshCw, Languages } from 'lucide-react';
import { LoadingButton } from '../UI/LoadingSpinner';

interface PaperListToolbarProps {
  filteredPapersCount: number;
  selectedPapersCount: number;
  selectedPaperId?: number;
  showSelectionMode: boolean;
  autoLoad: boolean;
  loading: boolean;
  actionLoading: { [key: string]: boolean };
  showFilters: boolean;
  onLoadPapers: () => void;
  onShowFiltersToggle: () => void;
  onDownload: () => void;
  onTranslate: () => void;
  onDelete: () => void;
}

export const PaperListToolbar: React.FC<PaperListToolbarProps> = ({
  filteredPapersCount,
  selectedPapersCount,
  selectedPaperId,
  showSelectionMode,
  autoLoad,
  loading,
  actionLoading,
  showFilters,
  onLoadPapers,
  onShowFiltersToggle,
  onDownload,
  onTranslate,
  onDelete,
}) => {
  return (
    <div className="px-4 py-3 border-b border-gray-200 bg-gray-50">
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-4">
          <span className="text-sm text-gray-700">
            {filteredPapersCount}件の論文
            {showSelectionMode && selectedPaperId && (
              <span className="text-blue-600 ml-2">(ID: {selectedPaperId} 選択中)</span>
            )}
            {!showSelectionMode && selectedPapersCount > 0 && (
              <span className="text-blue-600 ml-2">({selectedPapersCount}件選択中)</span>
            )}
          </span>
        </div>
        
        <div className="flex items-center space-x-2">
          {autoLoad && (
            <button
              onClick={onLoadPapers}
              disabled={loading}
              className="p-2 text-gray-500 hover:text-gray-700 hover:bg-gray-100 rounded-md transition-colors"
              title="論文を更新"
            >
              <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            </button>
          )}
          
          <button
            onClick={onShowFiltersToggle}
            className={`inline-flex items-center px-3 py-1 text-sm border rounded-md transition-colors ${
              showFilters 
                ? 'bg-blue-50 border-blue-200 text-blue-700' 
                : 'bg-white border-gray-300 text-gray-700 hover:bg-gray-50'
            }`}
          >
            <Filter className="w-4 h-4 mr-1" />
            フィルター
          </button>
          
          {!showSelectionMode && selectedPapersCount > 0 && (
            <>
              <LoadingButton
                isLoading={actionLoading.download}
                onClick={onDownload}
                className="bg-blue-600 hover:bg-blue-700 text-white text-sm px-3 py-1 rounded flex items-center"
              >
                <Download className="w-4 h-4 mr-1" />
                ダウンロード
              </LoadingButton>
              <LoadingButton
                isLoading={actionLoading.translate}
                onClick={onTranslate}
                className="bg-green-600 hover:bg-green-700 text-white text-sm px-3 py-1 rounded flex items-center"
              >
                <Languages className="w-4 h-4 mr-1" />
                翻訳
              </LoadingButton>
              <LoadingButton
                isLoading={actionLoading.delete}
                onClick={onDelete}
                className="bg-red-600 hover:bg-red-700 text-white text-sm px-3 py-1 rounded flex items-center"
              >
                <Trash2 className="w-4 h-4 mr-1" />
                削除
              </LoadingButton>
            </>
          )}
        </div>
      </div>
    </div>
  );
};