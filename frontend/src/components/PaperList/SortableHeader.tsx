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
}) => {
  const isSorted = sortConfig.key === sortKey;

  return (
    <th colSpan={1} className={`px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider border-b border-gray-200 ${className}`}>
      <button
        onClick={() => onSort(sortKey)}
        className="inline-flex items-center space-x-1 hover:text-gray-700 transition-colors"
      >
        <span>{label}</span>
        {isSorted && (
          sortConfig.direction === 'asc' 
            ? <ChevronUp className="w-4 h-4" />
            : <ChevronDown className="w-4 h-4" />
        )}
      </button>
    </th>
  );
};