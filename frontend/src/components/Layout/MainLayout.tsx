import React, { useState } from 'react';
import { Outlet } from 'react-router-dom';
import Header, { StatusInfo } from './Header';
import SettingsModal from '../SettingsModal';
import { AppConfig } from '../../services/types';

const MainLayout: React.FC = () => {
  const [status] = useState<StatusInfo>({
    type: 'idle',
    message: '準備完了'
  });
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);

  const handleSettingsClick = () => {
    setIsSettingsOpen(true);
  };

  const handleCancelClick = () => {
    // TODO: 処理をキャンセル
    console.log('Cancel clicked');
  };

  const handleSettingsClose = () => {
    setIsSettingsOpen(false);
  };

  const handleSettingsSave = (config: AppConfig) => {
    console.log('Settings saved:', config);
    // TODO: 設定保存後の処理（必要に応じて状態更新など）
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <Header 
        status={status}
        onSettingsClick={handleSettingsClick}
        onCancelClick={handleCancelClick}
      />
      <main className="container mx-auto px-4 py-6">
        <Outlet />
      </main>
      
      <SettingsModal
        isOpen={isSettingsOpen}
        onClose={handleSettingsClose}
        onSave={handleSettingsSave}
      />
    </div>
  );
};

export default MainLayout;