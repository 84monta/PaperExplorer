import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import { Settings, X, Loader2, CheckCircle, AlertCircle, Home, MessageSquare } from 'lucide-react';

export interface StatusInfo {
  type: 'idle' | 'processing' | 'success' | 'error';
  message: string;
  progress?: number;
}

interface HeaderProps {
  onSettingsClick?: () => void;
  onCancelClick?: () => void;
  status: StatusInfo;
  canCancel?: boolean;
}

const Header: React.FC<HeaderProps> = ({ 
  onSettingsClick, 
  onCancelClick, 
  status,
  canCancel = false
}) => {
  const location = useLocation();
  const getStatusIcon = () => {
    switch (status.type) {
      case 'processing':
        return <Loader2 className="w-4 h-4 animate-spin text-blue-500" />;
      case 'success':
        return <CheckCircle className="w-4 h-4 text-green-500" />;
      case 'error':
        return <AlertCircle className="w-4 h-4 text-red-500" />;
      default:
        return <div className="w-2 h-2 rounded-full bg-green-500" />;
    }
  };

  const getStatusColor = () => {
    switch (status.type) {
      case 'processing':
        return 'text-blue-600';
      case 'success':
        return 'text-green-600';
      case 'error':
        return 'text-red-600';
      default:
        return 'text-gray-600';
    }
  };

  return (
    <header className="bg-white shadow-sm border-b border-gray-200 sticky top-0 z-50">
      <div className="container mx-auto px-4 py-3">
        <div className="flex items-center justify-between">
          {/* アプリ名、ナビゲーション、ステータス表示エリア */}
          <div className="flex items-center space-x-6">
            <Link to="/" className="text-xl font-bold text-gray-900 hover:text-blue-600 transition-colors select-none">
              Academic Paper Manager
            </Link>
            
            {/* ナビゲーション */}
            <nav className="flex items-center space-x-4">
              <Link
                to="/"
                className={`flex items-center space-x-1 px-3 py-2 text-sm font-medium rounded-md transition-colors ${
                  location.pathname === '/'
                    ? 'bg-blue-100 text-blue-700'
                    : 'text-gray-600 hover:text-gray-900 hover:bg-gray-100'
                }`}
              >
                <Home className="w-4 h-4" />
                <span>ホーム</span>
              </Link>
              
              <Link
                to="/qa"
                className={`flex items-center space-x-1 px-3 py-2 text-sm font-medium rounded-md transition-colors ${
                  location.pathname === '/qa'
                    ? 'bg-blue-100 text-blue-700'
                    : 'text-gray-600 hover:text-gray-900 hover:bg-gray-100'
                }`}
              >
                <MessageSquare className="w-4 h-4" />
                <span>Q&A</span>
              </Link>
            </nav>
            
            <div className="flex items-center space-x-3">
              {getStatusIcon()}
              <div className="flex flex-col">
                <span className={`text-sm font-medium ${getStatusColor()}`}>
                  {status.message}
                </span>
                {status.progress !== undefined && (
                  <div className="w-32 h-1 bg-gray-200 rounded-full mt-1">
                    <div 
                      className="h-1 bg-blue-500 rounded-full transition-all duration-300"
                      style={{ width: `${Math.max(0, Math.min(100, status.progress))}%` }}
                    />
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* 操作ボタン */}
          <div className="flex items-center space-x-2">
            {canCancel && status.type === 'processing' && (
              <button
                onClick={onCancelClick}
                className="inline-flex items-center px-3 py-2 text-sm font-medium text-red-700 bg-red-50 border border-red-200 rounded-md hover:bg-red-100 hover:border-red-300 focus:outline-none focus:ring-2 focus:ring-red-500 focus:ring-offset-2 transition-colors duration-200"
                title="処理をキャンセル"
              >
                <X className="w-4 h-4 mr-1" />
                キャンセル
              </button>
            )}
            
            <button
              onClick={onSettingsClick}
              className="inline-flex items-center px-3 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 hover:border-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2 transition-colors duration-200"
              title="設定"
            >
              <Settings className="w-4 h-4 mr-1" />
              設定
            </button>
          </div>
        </div>
      </div>
    </header>
  );
};

export default Header;