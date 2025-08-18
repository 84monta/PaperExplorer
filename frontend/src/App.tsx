import { FC } from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { MainLayout } from './components/Layout';
import { HomePage, QAPage } from './pages';
import { NotificationProvider } from './hooks/useNotification';
import { NotificationContainer } from './components/UI/NotificationContainer';

const App: FC = () => {
  return (
    <NotificationProvider>
      <Router>
        <Routes>
          <Route path="/" element={<MainLayout />}>
            <Route index element={<HomePage />} />
            <Route path="qa" element={<QAPage />} />
          </Route>
        </Routes>
        <NotificationContainer />
      </Router>
    </NotificationProvider>
  );
};

export default App;