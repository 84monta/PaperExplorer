/**
 * Utility functions for formatting data
 */

import { PaperResponse } from '../services/types';

// Paper Unique ID generator
export const getPaperUniqueId = (paper: PaperResponse): string => {
  if (paper.id) {
    return `db-${paper.id}`;
  }
  if (paper.arxiv_id) {
    return `arxiv-${paper.arxiv_id}`;
  }
  if (paper.pubmed_id) {
    return `pubmed-${paper.pubmed_id}`;
  }
  // Fallback for papers without any clear ID
  return `temp-${paper.title}-${paper.authors}`;
};

// Date formatting
export const formatDate = (dateString: string): string => {
  try {
    const date = new Date(dateString);
    return date.toLocaleDateString('ja-JP', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
    });
  } catch {
    return dateString;
  }
};

export const formatDateTime = (dateString: string): string => {
  try {
    const date = new Date(dateString);
    return date.toLocaleString('ja-JP', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
    });
  } catch {
    return dateString;
  }
};

export const formatRelativeTime = (dateString: string): string => {
  try {
    const date = new Date(dateString);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));
    const diffHours = Math.floor(diffMs / (1000 * 60 * 60));
    const diffMinutes = Math.floor(diffMs / (1000 * 60));

    if (diffDays > 0) {
      return `${diffDays}日前`;
    } else if (diffHours > 0) {
      return `${diffHours}時間前`;
    } else if (diffMinutes > 0) {
      return `${diffMinutes}分前`;
    } else {
      return 'たった今';
    }
  } catch {
    return dateString;
  }
};

// Text formatting
export const truncateText = (text: string, maxLength: number): string => {
  if (text.length <= maxLength) {
    return text;
  }
  return text.substring(0, maxLength) + '...';
};

export const formatAuthors = (authors: string): string => {
  // Split by common separators and format
  const authorList = authors
    .split(/[,;]/)
    .map(author => author.trim())
    .filter(author => author.length > 0);

  if (authorList.length <= 3) {
    return authorList.join(', ');
  }

  return `${authorList.slice(0, 3).join(', ')} 他${authorList.length - 3}名`;
};

export const formatJournalName = (journal?: string): string => {
  if (!journal) {
    return '未指定';
  }
  
  // Truncate very long journal names
  return truncateText(journal, 50);
};

// Number formatting
export const formatFileSize = (bytes: number): string => {
  const units = ['B', 'KB', 'MB', 'GB'];
  let size = bytes;
  let unitIndex = 0;

  while (size >= 1024 && unitIndex < units.length - 1) {
    size /= 1024;
    unitIndex++;
  }

  return `${size.toFixed(1)} ${units[unitIndex]}`;
};

export const formatDuration = (seconds: number): string => {
  if (seconds < 60) {
    return `${seconds.toFixed(1)}秒`;
  }
  
  const minutes = Math.floor(seconds / 60);
  const remainingSeconds = seconds % 60;
  
  if (minutes < 60) {
    return `${minutes}分${remainingSeconds.toFixed(0)}秒`;
  }
  
  const hours = Math.floor(minutes / 60);
  const remainingMinutes = minutes % 60;
  
  return `${hours}時間${remainingMinutes}分`;
};

// Status formatting
export const formatStatus = (status: string): { text: string; color: string } => {
  const statusMap: Record<string, { text: string; color: string }> = {
    ready: { text: '準備完了', color: 'green' },
    loading: { text: '読み込み中', color: 'blue' },
    processing: { text: '処理中', color: 'yellow' },
    error: { text: 'エラー', color: 'red' },
    success: { text: '成功', color: 'green' },
    warning: { text: '警告', color: 'yellow' },
    downloading: { text: 'ダウンロード中', color: 'blue' },
    completed: { text: '完了', color: 'green' },
    failed: { text: '失敗', color: 'red' },
  };

  return statusMap[status.toLowerCase()] || { text: status, color: 'gray' };
};

// Search highlighting
export const highlightSearchTerms = (text: string, searchTerms: string): string => {
  if (!searchTerms.trim()) {
    return text;
  }

  const terms = searchTerms
    .split(/\s+/)
    .filter(term => term.length > 0)
    .map(term => term.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')); // Escape regex chars

  if (terms.length === 0) {
    return text;
  }

  const regex = new RegExp(`(${terms.join('|')})`, 'gi');
  return text.replace(regex, '<mark>$1</mark>');
};

// URL formatting
export const formatExternalUrl = (url?: string): string => {
  if (!url) {
    return '#';
  }
  
  if (url.startsWith('http://') || url.startsWith('https://')) {
    return url;
  }
  
  return `https://${url}`;
};

// Paper source formatting
export const formatPaperSource = (source: string): { name: string; color: string } => {
  const sourceMap: Record<string, { name: string; color: string }> = {
    arxiv: { name: 'arXiv', color: 'blue' },
    pubmed: { name: 'PubMed', color: 'green' },
    nature: { name: 'Nature', color: 'red' },
    science: { name: 'Science', color: 'purple' },
  };

  return sourceMap[source.toLowerCase()] || { name: source, color: 'gray' };
};

// Validation helpers
export const isValidEmail = (email: string): boolean => {
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  return emailRegex.test(email);
};

export const isValidUrl = (url: string): boolean => {
  try {
    new URL(url);
    return true;
  } catch {
    return false;
  }
};

export const isValidDate = (dateString: string): boolean => {
  const date = new Date(dateString);
  return !isNaN(date.getTime());
};