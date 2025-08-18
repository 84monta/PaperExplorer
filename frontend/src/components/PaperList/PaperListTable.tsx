import React from 'react';
import { FileText, CheckSquare, Square } from 'lucide-react';
import { PaperResponse } from '../../services/types';
import { StaggeredList } from '../UI/AnimatedTransitions';
import { SortableHeader, SortConfig } from './SortableHeader';

interface PaperListTableProps {
  filteredPapers: PaperResponse[];
  selectedPapers: number[];
  sortConfig: SortConfig;
  showSelectionMode: boolean;
  selectedPaperId?: number;
  isAllSelected: boolean;
  isPartiallySelected: boolean;
  onSort: (key: keyof PaperResponse) => void;
  onSelectAll: () => void;
  onSelectPaper: (id: number) => void;
  onPaperClick: (paper: PaperResponse) => void;
  showFilters: boolean;
  filters: { [key: string]: string };
  onFilterChange: (key: string, value: string) => void;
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
  showFilters,
  filters,
  onFilterChange,
}) => {
  if (filteredPapers.length === 0) {
    return (
      <div className="p-8 text-center text-gray-500">
        <FileText className="w-12 h-12 mx-auto mb-4 text-gray-300" />
        <p>論文が見つかりませんでした</p>
      </div>
    );
  }

  return (
    <div className="overflow-x-auto">
      <table className="min-w-full divide-y divide-gray-200 table-fixed">
        <thead className="bg-gray-50">
          <tr>
            {!showSelectionMode ? (
              <th className="px-4 py-3 text-left border-b border-gray-200 w-[5%]">
                <button
                  onClick={onSelectAll}
                  className="flex items-center justify-center w-5 h-5 text-blue-600 hover:text-blue-800 transition-colors"
                >
                  {isAllSelected ? (
                    <CheckSquare className="w-5 h-5" />
                  ) : isPartiallySelected ? (
                    <div className="w-3 h-3 bg-blue-600 rounded-sm" />
                  ) : (
                    <Square className="w-5 h-5" />
                  )}
                </button>
              </th>
            ) : (
              <th className="px-4 py-3 text-left border-b border-gray-200 w-[5%]">
                <span className="text-xs font-medium text-gray-500 uppercase tracking-wider">選択</span>
              </th>
            )}
            
            <SortableHeader label="No" sortKey="id" sortConfig={sortConfig} onSort={onSort} className="w-[5%]" />
            <SortableHeader label="DL" sortKey="is_downloaded" sortConfig={sortConfig} onSort={onSort} className="w-[5%]" />
            <SortableHeader label="出版日" sortKey="published_date" sortConfig={sortConfig} onSort={onSort} filterable showFilters={showFilters} filterValue={filters.published_date} onFilterChange={onFilterChange} className="w-[10%]" />
            <SortableHeader label="掲載ジャーナル" sortKey="journal" sortConfig={sortConfig} onSort={onSort} filterable showFilters={showFilters} filterValue={filters.journal} onFilterChange={onFilterChange} className="w-[15%]" />
            <SortableHeader label="著者" sortKey="authors" sortConfig={sortConfig} onSort={onSort} filterable showFilters={showFilters} filterValue={filters.authors} onFilterChange={onFilterChange} className="w-[15%]" />
            <SortableHeader label="タイトル" sortKey="title" sortConfig={sortConfig} onSort={onSort} filterable showFilters={showFilters} filterValue={filters.title} onFilterChange={onFilterChange} className="w-[25%]" />
            <SortableHeader label="概要(日本語)" sortKey="abstract_ja" sortConfig={sortConfig} onSort={onSort} filterable showFilters={showFilters} filterValue={filters.abstract_ja} onFilterChange={onFilterChange} className="w-[20%]" />
          </tr>
        </thead>
        <tbody className="bg-white divide-y divide-gray-200">
          <StaggeredList staggerDelay={50} itemDuration={200}>
            {filteredPapers.map((paper, index) => {
              const uniqueKey = paper.id || paper.arxiv_id || paper.pubmed_id || paper.title;
              return (
                <tr 
                  key={uniqueKey}
                  className={`hover:bg-gray-50 transition-all duration-200 ${
                    showSelectionMode 
                      ? (selectedPaperId === paper.id ? 'bg-blue-100 border-l-4 border-blue-500' : 'cursor-pointer')
                      : (selectedPapers.includes(paper.id!) ? 'bg-blue-50' : '')
                  }`}
                  onClick={() => onPaperClick(paper)}
                >
                  {!showSelectionMode && (
                    <td className="px-4 py-3">
                      <button
                        onClick={(e) => { e.stopPropagation(); onSelectPaper(paper.id!); }}
                        className="flex items-center justify-center w-5 h-5 text-blue-600 hover:text-blue-800 transition-colors"
                      >
                        {selectedPapers.includes(paper.id!) ? (
                          <CheckSquare className="w-5 h-5" />
                        ) : (
                          <Square className="w-5 h-5" />
                        )}
                      </button>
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
                  <td className="px-4 py-3 text-sm text-gray-900">
                    <div className="truncate" title={paper.journal || ''}>{paper.journal || '-'}</div>
                  </td>
                  <td className="px-4 py-3 text-sm text-gray-900">
                    <div className="truncate" title={paper.authors}>{paper.authors}</div>
                  </td>
                  <td className="px-4 py-3 text-sm text-gray-900">
                    <div className="truncate hover:text-blue-600 cursor-pointer transition-colors" title={paper.title}>
                      {paper.title}
                    </div>
                  </td>
                  <td className="px-4 py-3 text-sm text-gray-900">
                    <div className="truncate" title={paper.abstract_ja || paper.abstract}>{paper.abstract_ja || paper.abstract || '-'}</div>
                  </td>
                </tr>
              )})
            }
          </StaggeredList>
        </tbody>
      </table>
    </div>
  );
};