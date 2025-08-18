import React from 'react';
import { ChevronUp, ChevronDown } from 'lucide-react';
import { PaperResponse } from '../../services/types';

export interface SortConfig {
  key: keyof PaperResponse | null;
  direction: 'asc' | 'desc';
}

interface SortableHeaderProps {
  label: string;
  sortKey: keyof PaperResponse;
  sortConfig: SortConfig;
  onSort: (key: keyof PaperResponse) => void;
  className?: string;
  filterable?: boolean;
  showFilters?: boolean;
  filterValue?: string;
  onFilterChange?: (key: string, value: string) => void;
}

export const SortableHeader: React.FC<SortableHeaderProps> = ({
  label,
  sortKey,
  sortConfig,
  onSort,
  className = '',
  filterable = false,
  showFilters = false,
  filterValue = '',
  onFilterChange = () => {},
}) => {
  const isSorted = sortConfig.key === sortKey;

  return (
    <th className={`px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider border-b border-gray-200 ${className}`}>
      <div className="flex flex-col space-y-2">
        <button
          onClick={() => onSort(sortKey)}
          className="flex items-center space-x-1 hover:text-gray-700 transition-colors"
        >
          <span>{label}</span>
          {isSorted && (
            sortConfig.direction === 'asc' 
              ? <ChevronUp className="w-4 h-4" />
              : <ChevronDown className="w-4 h-4" />
          )}
        </button>
        
        {filterable && showFilters && (
          <input
            type="text"
            placeholder={`${label}で絞り込み...`}
            value={filterValue}
            onChange={(e) => onFilterChange(sortKey, e.target.value)}
            className="px-2 py-1 text-xs border border-gray-300 rounded focus:outline-none focus:ring-1 focus:ring-blue-500"
            onClick={(e) => e.stopPropagation()}
          />
        )}
      </div>
    </th>
  );
};