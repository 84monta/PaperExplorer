import React from 'react';
import { StatusType } from '../components/UI/StatusIndicator';

interface Notification {
  id: string;
  type: StatusType;
  message: string;
  details?: string;
  autoClose?: boolean;
  autoCloseDelay?: number;
}

interface NotificationContextType {
  notifications: Notification[];
  addNotification: (notification: Omit<Notification, 'id'>) => void;
  removeNotification: (id: string) => void;
  clearAllNotifications: () => void;
}

const NotificationContext = React.createContext<NotificationContextType | undefined>(undefined);

export const NotificationProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [notifications, setNotifications] = React.useState<Notification[]>([]);

  const addNotification = React.useCallback((notification: Omit<Notification, 'id'>) => {
    const id = Math.random().toString(36).substr(2, 9);
    const newNotification: Notification = {
      ...notification,
      id,
      autoClose: notification.autoClose ?? true,
      autoCloseDelay: notification.autoCloseDelay ?? 5000,
    };

    setNotifications(prev => [...prev, newNotification]);

    // Auto-remove notification
    if (newNotification.autoClose) {
      setTimeout(() => {
        removeNotification(id);
      }, newNotification.autoCloseDelay);
    }
  }, []);

  const removeNotification = React.useCallback((id: string) => {
    setNotifications(prev => prev.filter(notification => notification.id !== id));
  }, []);

  const clearAllNotifications = React.useCallback(() => {
    setNotifications([]);
  }, []);

  return (
    <NotificationContext.Provider
      value={{
        notifications,
        addNotification,
        removeNotification,
        clearAllNotifications,
      }}
    >
      {children}
    </NotificationContext.Provider>
  );
};

export const useNotification = () => {
  const context = React.useContext(NotificationContext);
  if (context === undefined) {
    throw new Error('useNotification must be used within a NotificationProvider');
  }
  return context;
};

// Convenience hooks for different notification types
export const useNotificationHelpers = () => {
  const { addNotification } = useNotification();

  const showSuccess = React.useCallback((message: string, details?: string) => {
    addNotification({
      type: 'success',
      message,
      details,
    });
  }, [addNotification]);

  const showError = React.useCallback((message: string, details?: string) => {
    addNotification({
      type: 'error',
      message,
      details,
      autoClose: false, // Errors should be manually dismissed
    });
  }, [addNotification]);

  const showWarning = React.useCallback((message: string, details?: string) => {
    addNotification({
      type: 'warning',
      message,
      details,
    });
  }, [addNotification]);

  const showInfo = React.useCallback((message: string, details?: string) => {
    addNotification({
      type: 'info',
      message,
      details,
    });
  }, [addNotification]);

  return {
    showSuccess,
    showError,
    showWarning,
    showInfo,
  };
};