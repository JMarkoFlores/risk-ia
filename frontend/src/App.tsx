import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AuthProvider, useAuth } from './context/AuthContext';
import { ThemeProvider } from './context/ThemeContext';
import { LanguageProvider, useLanguage } from './context/LanguageContext';

import { Layout } from './components/layout/Layout';
import { Login } from './pages/Login';
import { Dashboard } from './pages/Dashboard';
import { RisksList } from './pages/RisksList';
import { RiskNew } from './pages/RiskNew';
import { RiskDetail } from './pages/RiskDetail';
import { AiAssessments } from './pages/AiAssessments';
import { HumanValidation } from './pages/HumanValidation';
import { Treatments } from './pages/Treatments';
import { Assets } from './pages/Assets';
import { Catalogs } from './pages/Catalogs';
import { AnalyticsTables } from './pages/AnalyticsTables';
import { ReportsPage } from './pages/ReportsPage';
import { AuditLogs } from './pages/AuditLogs';
import { ExperimentsPage } from './pages/ExperimentsPage';
import { SettingsPage } from './pages/SettingsPage';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
      staleTime: 5000,
    },
  },
});

const ProtectedRoute: React.FC<{ children: React.ReactElement }> = ({ children }) => {
  const { user, isLoading } = useAuth();
  const { t } = useLanguage();

  if (isLoading) {
    return (
      <div className="min-h-screen bg-slate-950 flex items-center justify-center text-slate-400">
        {t('common.loadingSession')}
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  return children;
};

export const App: React.FC = () => {
  return (
    <QueryClientProvider client={queryClient}>
      <LanguageProvider>
        <ThemeProvider>
          <AuthProvider>
          <BrowserRouter>
            <Routes>
              <Route path="/login" element={<Login />} />

              <Route
                path="/"
                element={
                  <ProtectedRoute>
                    <Layout />
                  </ProtectedRoute>
                }
              >
                <Route index element={<Dashboard />} />
                <Route path="risks" element={<RisksList />} />
                <Route path="risks/new" element={<RiskNew />} />
                <Route path="risks/:id" element={<RiskDetail />} />
                <Route path="ai-assessments" element={<AiAssessments />} />
                <Route path="validations" element={<HumanValidation />} />
                <Route path="treatments" element={<Treatments />} />
                <Route path="assets" element={<Assets />} />
                <Route path="catalogs" element={<Catalogs />} />
                <Route path="analytics-tables" element={<AnalyticsTables />} />
                <Route path="reports" element={<ReportsPage />} />
                <Route path="audit-logs" element={<AuditLogs />} />
                <Route path="experiments" element={<ExperimentsPage />} />
                <Route path="settings" element={<SettingsPage />} />
              </Route>

              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </BrowserRouter>
        </AuthProvider>
      </ThemeProvider>
    </LanguageProvider>
  </QueryClientProvider>
  );
};

export default App;
