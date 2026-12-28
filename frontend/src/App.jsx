import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import AppShell from "./components/AppShell";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { ConfirmProvider } from "./context/ConfirmContext";
import { ThemeProvider } from "./context/ThemeContext";
import { ToastProvider } from "./context/ToastContext";
import AcceptInvitePage from "./pages/AcceptInvitePage";
import AIBrainPage from "./pages/AIBrainPage";
import AnalyticsPage from "./pages/AnalyticsPage";
import AutomationPage from "./pages/AutomationPage";
import CalendarPage from "./pages/CalendarPage";
import CampaignsPage from "./pages/CampaignsPage";
import CompaniesPage from "./pages/CompaniesPage";
import ContactsPage from "./pages/ContactsPage";
import EmailCenterPage from "./pages/EmailCenterPage";
import FormsPage from "./pages/FormsPage";
import InboxPage from "./pages/InboxPage";
import IntegrationsPage from "./pages/IntegrationsPage";
import LoginPage from "./pages/LoginPage";
import MediaLibraryPage from "./pages/MediaLibraryPage";
import OverviewPage from "./pages/OverviewPage";
import PipelinePage from "./pages/PipelinePage";
import ResetPasswordPage from "./pages/ResetPasswordPage";
import StudioPage from "./pages/StudioPage";
import TasksPage from "./pages/TasksPage";
import TicketsPage from "./pages/TicketsPage";
import WorkspaceSettingsPage from "./pages/WorkspaceSettingsPage";

function ProtectedRoutes() {
  const { user, loading, canOpen } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen bg-[var(--bg-app)] flex items-center justify-center text-xs text-[var(--text-muted)]">
        Loading Nexora AI...
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;

  // A page this role cannot use sends the user back to the dashboard, even by direct URL.
  const page = (path, element) => (
    <Route path={path} element={canOpen(path) ? element : <Navigate to="/dashboard" replace />} />
  );

  return (
    <AppShell>
      <Routes>
        {page("/dashboard", <OverviewPage />)}
        {page("/ai-brain", <AIBrainPage />)}
        {page("/studio", <StudioPage />)}
        {page("/calendar", <CalendarPage />)}
        {page("/marketing/media", <MediaLibraryPage />)}
        {page("/marketing/inbox", <InboxPage />)}
        {page("/marketing/campaigns", <CampaignsPage />)}
        {page("/crm/pipeline", <PipelinePage />)}
        {page("/crm/contacts", <ContactsPage />)}
        {page("/crm/companies", <CompaniesPage />)}
        {page("/operations/tasks", <TasksPage />)}
        {page("/operations/tickets", <TicketsPage />)}
        {page("/operations/email", <EmailCenterPage />)}
        {page("/operations/forms", <FormsPage />)}
        {page("/operations/automation", <AutomationPage />)}
        {page("/analytics", <AnalyticsPage />)}
        {page("/settings/integrations", <IntegrationsPage />)}
        {page("/settings/workspace", <WorkspaceSettingsPage />)}
        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Routes>
    </AppShell>
  );
}

export default function App() {
  return (
    <ThemeProvider>
      <ToastProvider>
        <ConfirmProvider>
          <AuthProvider>
            <BrowserRouter>
              <Routes>
                <Route path="/login" element={<LoginPage />} />
                <Route path="/reset-password" element={<ResetPasswordPage />} />
                <Route path="/accept-invite" element={<AcceptInvitePage />} />
                <Route path="/*" element={<ProtectedRoutes />} />
              </Routes>
            </BrowserRouter>
          </AuthProvider>
        </ConfirmProvider>
      </ToastProvider>
    </ThemeProvider>
  );
}
