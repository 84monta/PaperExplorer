import React from 'react';
import { getPaperUniqueId } from '../../utils/formatters';
import { FileText } from 'lucide-react';
import { PaperResponse } from '../../services/types';
import { SortableHeader, SortConfig } from './SortableHeader';

interface PaperListTableProps {
  filteredPapers: PaperResponse[];
  selectedPapers: string[];
  sortConfig: SortConfig;
  showSelectionMode: boolean;
  selectedPaperId?: number;
  isAllSelected: boolean;
  isPartiallySelected: boolean;
  onSort: (key: keyof PaperResponse) => void;
  onSelectAll: () => void;
  onSelectPaper: (paper: PaperResponse) => void;
  onPaperClick: (paper: PaperResponse) => void;
  showFilters: boolean;
  filters: { [key: string]: string };
  onFilterChange: (key: string, value: string) => void;
  maxResults?: number;
}

export const PaperListTable: React.FC<PaperListTableProps> = ({
  filteredPapers,
  selectedPapers,
  sortConfig,
  showSelectionMode,
  selectedPaperId,
  isAllSelected,
  isPartiallySelected,
  onSort,
  onSelectAll,
  onSelectPaper,
  onPaperClick,
  maxResults,
}) => {
  if (filteredPapers.length === 0) {
    return (
      <div className="p-8 text-center text-gray-500">
        <FileText className="w-12 h-12 mx-auto mb-4 text-gray-300" />
        <p>論文が見つかりませんでした</p>
      </div>
    );
  }

  // 表示する論文をmax_resultsに基づいて制限
  const effectiveMaxResults = maxResults || 50; // デフォルト値を設定
  const displayPapers = filteredPapers.slice(0, effectiveMaxResults);
  const hasMorePapers = filteredPapers.length > effectiveMaxResults;

  return (
    <div className="overflow-x-auto">
      <div className="max-h-96 overflow-y-auto"> {/* 高さを制限してスクロール可能に */}
        <table className="min-w-full divide-y divide-gray-200 table-fixed">
          <thead className="bg-gray-50">
            <tr>
              {!showSelectionMode ? (
                <th className="px-4 py-3 text-left border-b border-gray-200 w-[5%]">
                  <input
                    type="checkbox"
                    className="h-4 w-4 rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                    checked={isAllSelected}
                    ref={el => el && (el.indeterminate = isPartiallySelected && !isAllSelected)}
                    onChange={onSelectAll}
                  />
                </th>
              ) : (
                <th className="px-4 py-3 text-left border-b border-gray-200 w-[5%]">
                  <span className="text-xs font-medium text-gray-500 uppercase tracking-wider">選択</span>
                </th>
              )}
            
            <SortableHeader label="No" sortKey="id" sortConfig={sortConfig} onSort={onSort} className="w-[5%]" />
            <SortableHeader label="DL" sortKey="is_downloaded" sortConfig={sortConfig} onSort={onSort} className="w-[5%]" />
            <SortableHeader label="出版日" sortKey="published_date" sortConfig={sortConfig} onSort={onSort} className="w-[10%]" />
            <SortableHeader label="掲載ジャーナル" sortKey="journal" sortConfig={sortConfig} onSort={onSort} className="w-[15%]" />
            <SortableHeader label="著者" sortKey="authors" sortConfig={sortConfig} onSort={onSort} className="w-[15%]" />
            <SortableHeader label="タイトル" sortKey="title" sortConfig={sortConfig} onSort={onSort} className="w-[25%]" />
            <SortableHeader label="概要(日本語)" sortKey="abstract_ja" sortConfig={sortConfig} onSort={onSort} className="w-[20%]" />
          </tr>
        </thead>
        <tbody className="bg-white divide-y divide-gray-200">
          {displayPapers.map((paper, index) => {
              const uniqueKey = getPaperUniqueId(paper);
              return (
                <tr 
                  key={uniqueKey}
                  className={`hover:bg-gray-50 transition-all duration-200 ${
                    showSelectionMode 
                      ? (selectedPaperId === paper.id ? 'bg-blue-100 border-l-4 border-blue-500' : 'cursor-pointer')
                      : (selectedPapers.includes(uniqueKey) ? 'bg-blue-50' : '')
                  }`}
                  onClick={() => onPaperClick(paper)}
                >
                  {!showSelectionMode && (
                    <td className="px-4 py-3">
                      <input
                        type="checkbox"
                        className="h-4 w-4 rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                        checked={selectedPapers.includes(uniqueKey)}
                        onChange={() => onSelectPaper(paper)}
                        onClick={(e) => e.stopPropagation()}
                      />
                    </td>
                  )}
                  {showSelectionMode && (
                    <td className="px-4 py-3">
                      <div className="flex items-center justify-center w-5 h-5">
                        {selectedPaperId === paper.id ? (
                          <div className="w-3 h-3 bg-blue-600 rounded-full" />
                        ) : (
                          <div className="w-3 h-3 border-2 border-gray-300 rounded-full" />
                        )}
                      </div>
                    </td>
                  )}
                  <td className="px-4 py-3 text-sm text-gray-900">{index + 1}</td>
                  <td className="px-4 py-3 text-center">
                    {paper.is_downloaded ? <FileText className="w-5 h-5 text-green-600 mx-auto" /> : <div className="w-5 h-5 mx-auto" />}
                  </td>
                  <td className="px-4 py-3 text-sm text-gray-900 whitespace-nowrap">
                    {paper.published_date ? new Date(paper.published_date).toLocaleDateString('ja-JP') : '-'}
                  </td>
                  <td className="px-4 py-3 text-sm text-gray-900 w-[15%]">
                    <div className="line-clamp-3 break-words" title={paper.journal || ''}>{paper.journal || '-'}</div>
                  </td>
                  <td className="px-4 py-3 text-sm text-gray-900 w-[15%]">
                    <div className="line-clamp-3 break-words" title={paper.authors}>{paper.authors}</div>
                  </td>
                  <td className="px-4 py-3 text-sm text-gray-900 w-[25%]">
                    <div className="line-clamp-3 break-words hover:text-blue-600 cursor-pointer transition-colors" title={paper.title}>
                      {paper.title}
                    </div>
                  </td>
                  <td className="px-4 py-3 text-sm text-gray-900 w-[20%]">
                    <div className="line-clamp-3 break-words" title={paper.abstract_ja || paper.abstract}>{paper.abstract_ja || paper.abstract || '-'}</div>
                  </td>
                </tr>
              )})}
            </tbody>
        </table>
        
        {hasMorePapers && (
          <div className="bg-yellow-50 border-t border-yellow-200 p-4 text-center">
            <p className="text-sm text-yellow-700">
              検索結果が{effectiveMaxResults}件を超えています。上位{effectiveMaxResults}件のみ表示しています。
            </p>
          </div>
        )}
      </div>
    </div>
  );
};
