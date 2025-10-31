import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './lib/auth-context';
import { ThemeProvider } from './lib/theme-context';
import { ProtectedRoute } from './components/ProtectedRoute';
import { AppLayout } from './components/layout/AppLayout';

// Public pages
import { LandingPage } from './pages/LandingPage';
import { LoginPage } from './pages/LoginPage';
import { RegisterPage } from './pages/RegisterPage';
import { ForgotPasswordPage } from './pages/ForgotPasswordPage';

// Protected pages
import { DashboardPage } from './pages/DashboardPage';
import { CreateTicketPage } from './pages/CreateTicketPage';
import { MyTicketsPage } from './pages/MyTicketsPage';
import { UnassignedTicketsPage } from './pages/UnassignedTicketsPage';
import { MyAssignedTicketsPage } from './pages/MyAssignedTicketsPage';
import { AnalyticsPage } from './pages/AnalyticsPage';
import { UnauthorizedPage } from './pages/UnauthorizedPage';
import { NotFoundPage } from './pages/NotFoundPage';

function App() {
  return (
    <BrowserRouter>
      <ThemeProvider>
        <AuthProvider>
          <Routes>
            {/* Public Routes */}
            <Route path="/" element={<LandingPage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/forgot-password" element={<ForgotPasswordPage />} />
            <Route path="/unauthorized" element={<UnauthorizedPage />} />

            {/* Protected Routes */}
            <Route
              path="/dashboard"
              element={
                <ProtectedRoute>
                  <AppLayout>
                    <DashboardPage />
                  </AppLayout>
                </ProtectedRoute>
              }
            />

            {/* Ticket Management */}
            <Route
              path="/tickets/create"
              element={
                <ProtectedRoute allowedRoles={['customer', 'agent']}>
                  <AppLayout>
                    <CreateTicketPage />
                  </AppLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/tickets/my"
              element={
                <ProtectedRoute allowedRoles={['customer']}>
                  <AppLayout>
                    <MyTicketsPage />
                  </AppLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/tickets/unassigned"
              element={
                <ProtectedRoute allowedRoles={['agent', 'manager']}>
                  <AppLayout>
                    <UnassignedTicketsPage />
                  </AppLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/tickets/my-assigned"
              element={
                <ProtectedRoute allowedRoles={['engineer']}>
                  <AppLayout>
                    <MyAssignedTicketsPage />
                  </AppLayout>
                </ProtectedRoute>
              }
            />

            {/* Analytics - Manager only */}
            <Route
              path="/analytics"
              element={
                <ProtectedRoute allowedRoles={['manager']}>
                  <AppLayout>
                    <AnalyticsPage />
                  </AppLayout>
                </ProtectedRoute>
              }
            />

            {/* Catch-all */}
            <Route path="*" element={<NotFoundPage />} />
          </Routes>
        </AuthProvider>
      </ThemeProvider>
    </BrowserRouter>
  );
}

export default App;
