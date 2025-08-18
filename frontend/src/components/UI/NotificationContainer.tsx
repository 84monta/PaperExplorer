import React from 'react';
import { useNotification } from '../../hooks/useNotification';
import { StatusToast } from './StatusIndicator';

export const NotificationContainer: React.FC = () => {
  const { notifications, removeNotification } = useNotification();

  return (
    <div className="fixed top-4 right-4 z-50 space-y-2">
      {notifications.map((notification) => (
        <StatusToast
          key={notification.id}
          type={notification.type}
          message={notification.message}
          details={notification.details}
          isVisible={true}
          onClose={() => removeNotification(notification.id)}
          position="top-right"
        />
      ))}
    </div>
  );
};