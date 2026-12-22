import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import AppShell from "./components/AppShell";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { ThemeProvider } from "./context/ThemeContext";
import { ToastProvider } from "./context/ToastContext";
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
import StudioPage from "./pages/StudioPage";
import TasksPage from "./pages/TasksPage";
import TicketsPage from "./pages/TicketsPage";
import WorkspaceSettingsPage from "./pages/WorkspaceSettingsPage";

function ProtectedRoutes() {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen bg-[var(--bg-app)] flex items-center justify-center text-xs text-[var(--text-muted)]">
        Loading Nexora AI...
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;

  return (
    <AppShell>
      <Routes>
        <Route path="/dashboard" element={<OverviewPage />} />
        <Route path="/ai-brain" element={<AIBrainPage />} />
        <Route path="/studio" element={<StudioPage />} />
        <Route path="/calendar" element={<CalendarPage />} />
        <Route path="/marketing/media" element={<MediaLibraryPage />} />
        <Route path="/marketing/inbox" element={<InboxPage />} />
        <Route path="/marketing/campaigns" element={<CampaignsPage />} />
        <Route path="/crm/pipeline" element={<PipelinePage />} />
        <Route path="/crm/contacts" element={<ContactsPage />} />
        <Route path="/crm/companies" element={<CompaniesPage />} />
        <Route path="/operations/tasks" element={<TasksPage />} />
        <Route path="/operations/tickets" element={<TicketsPage />} />
        <Route path="/operations/email" element={<EmailCenterPage />} />
        <Route path="/operations/forms" element={<FormsPage />} />
        <Route path="/operations/automation" element={<AutomationPage />} />
        <Route path="/analytics" element={<AnalyticsPage />} />
        <Route path="/settings/integrations" element={<IntegrationsPage />} />
        <Route path="/settings/workspace" element={<WorkspaceSettingsPage />} />
        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Routes>
    </AppShell>
  );
}

export default function App() {
  return (
    <ThemeProvider>
      <ToastProvider>
        <AuthProvider>
          <BrowserRouter>
            <Routes>
              <Route path="/login" element={<LoginPage />} />
              <Route path="/*" element={<ProtectedRoutes />} />
            </Routes>
          </BrowserRouter>
        </AuthProvider>
      </ToastProvider>
    </ThemeProvider>
  );
}
