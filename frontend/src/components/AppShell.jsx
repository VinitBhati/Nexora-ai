import { useEffect, useState } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import {
  BarChart3,
  Bell,
  Bot,
  Building2,
  Calendar,
  CheckSquare,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  FileText,
  FolderOpen,
  Inbox,
  Kanban,
  LayoutDashboard,
  LifeBuoy,
  Link2,
  LogOut,
  Mail,
  Megaphone,
  Menu,
  Moon,
  PenSquare,
  Plus,
  Search,
  Settings,
  Sparkles,
  Sun,
  Users,
  Workflow,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import { apiRequest } from "../lib/api";
import { hasMinRole } from "../lib/roles";
import AIBrainDrawer from "./AIBrainDrawer";
import CommandPalette from "./CommandPalette";

const NAV_GROUPS = [
  {
    id: "command",
    label: "Command & AI",
    items: [
      { to: "/dashboard", label: "Command Center", icon: LayoutDashboard },
      { to: "/ai-brain", label: "Nexora AI Brain", icon: Bot },
    ],
  },
  {
    id: "marketing",
    label: "Marketing & Social",
    items: [
      { to: "/studio", label: "Content Studio", icon: PenSquare },
      { to: "/calendar", label: "Calendar", icon: Calendar },
      { to: "/marketing/media", label: "Media Library", icon: FolderOpen },
      { to: "/marketing/inbox", label: "Unified Inbox", icon: Inbox },
      { to: "/marketing/campaigns", label: "Campaigns", icon: Megaphone },
    ],
  },
  {
    id: "crm",
    label: "CRM & Sales",
    items: [
      { to: "/crm/contacts", label: "Contacts & 360", icon: Users },
      { to: "/crm/companies", label: "Companies", icon: Building2 },
      { to: "/crm/pipeline", label: "Sales Pipeline", icon: Kanban },
      { to: "/operations/tasks", label: "Tasks", icon: CheckSquare },
    ],
  },
  {
    id: "operations",
    label: "Operations & Support",
    items: [
      { to: "/operations/tickets", label: "Support Tickets", icon: LifeBuoy },
      { to: "/operations/email", label: "Email Center", icon: Mail },
      { to: "/operations/forms", label: "Lead Forms", icon: FileText },
      { to: "/operations/automation", label: "Automation", icon: Workflow, minRole: "admin" },
    ],
  },
  {
    id: "admin",
    label: "Intelligence & Admin",
    items: [
      { to: "/analytics", label: "Analytics", icon: BarChart3 },
      { to: "/settings/integrations", label: "Integrations", icon: Link2, minRole: "admin" },
      { to: "/settings/workspace", label: "Settings", icon: Settings },
    ],
  },
];

export default function AppShell({ children }) {
  const { user, workspaces, activeWorkspace, switchWorkspace, verifyEmailNow, logout } = useAuth();
  const { resolvedTheme, toggleTheme } = useTheme();
  const navigate = useNavigate();

  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [openGroups, setOpenGroups] = useState({
    command: true,
    marketing: true,
    crm: true,
    operations: true,
    admin: true,
  });
  const [cmdOpen, setCmdOpen] = useState(false);
  const [brainOpen, setBrainOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [quickOpen, setQuickOpen] = useState(false);
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);

  useEffect(() => {
    const onKeyDown = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setCmdOpen((prev) => !prev);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  useEffect(() => {
    if (!activeWorkspace) return;
    apiRequest("/notifications")
      .then((res) => {
        setNotifications(res.notifications || []);
        setUnreadCount(res.unread_count || 0);
      })
      .catch(() => {});
  }, [activeWorkspace?.id]);

  async function markAllRead() {
    try {
      await apiRequest("/notifications/read-all", { method: "POST" });
      setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
      setUnreadCount(0);
    } catch {}
  }

  function toggleGroup(id) {
    setOpenGroups((prev) => ({ ...prev, [id]: !prev[id] }));
  }

  const SidebarContent = (
    <div className="flex flex-col h-full justify-between">
      <nav className="space-y-3 overflow-y-auto pr-0.5">
        {NAV_GROUPS.map((group) => {
          const visibleItems = group.items.filter(
            (it) => !it.minRole || hasMinRole(activeWorkspace?.role, it.minRole)
          );
          if (visibleItems.length === 0) return null;
          const isOpen = openGroups[group.id];
          return (
            <div key={group.id}>
              {!collapsed && (
                <button
                  onClick={() => toggleGroup(group.id)}
                  className="w-full flex items-center justify-between px-2.5 py-1 text-[10px] font-semibold uppercase tracking-wider text-[var(--text-muted)] hover:text-[var(--text-primary)] cursor-pointer"
                >
                  <span>{group.label}</span>
                  <ChevronDown
                    className={`w-3 h-3 transition-transform ${isOpen ? "" : "-rotate-90"}`}
                  />
                </button>
              )}
              {(collapsed || isOpen) && (
                <div className="space-y-0.5 mt-1">
                  {visibleItems.map(({ to, label, icon: Icon }) => (
                    <NavLink
                      key={to}
                      to={to}
                      onClick={() => setMobileOpen(false)}
                      title={collapsed ? label : undefined}
                      className={({ isActive }) =>
                        `flex items-center gap-2.5 px-2.5 py-2 rounded-lg text-xs font-medium transition ${
                          collapsed ? "justify-center" : ""
                        } ${
                          isActive
                            ? "bg-[var(--accent-soft)] text-[var(--accent)] border border-[var(--accent)]/25"
                            : "text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-elevated)]"
                        }`
                      }
                    >
                      <Icon className="w-4 h-4 shrink-0" />
                      {!collapsed && <span className="truncate">{label}</span>}
                    </NavLink>
                  ))}
                </div>
              )}
            </div>
          );
        })}
      </nav>

      {!collapsed && (
        <div className="mt-4 p-3 rounded-lg nx-elevated text-[11px] text-[var(--text-secondary)]">
          <div className="flex items-center gap-1.5 text-[var(--accent)] font-medium mb-1">
            <Sparkles className="w-3.5 h-3.5" />
            Nexora Ecosystem
          </div>
          Marketing, CRM, Support &amp; AI Brain connected in one workspace.
        </div>
      )}
    </div>
  );

  return (
    <div className="min-h-screen bg-[var(--bg-app)] text-[var(--text-primary)] flex flex-col">
      {user && !user.email_verified && (
        <div className="bg-[var(--accent-soft)] border-b border-[var(--accent)]/30 px-6 py-1.5 text-xs flex items-center justify-between">
          <span>
            Your email <strong className="font-medium">{user.email}</strong> is not verified yet.
          </span>
          <button
            onClick={verifyEmailNow}
            className="text-[var(--accent)] hover:underline font-medium cursor-pointer"
          >
            Verify now (Dev)
          </button>
        </div>
      )}

      <header className="h-14 border-b border-[var(--border-subtle)] bg-[var(--bg-surface)] px-4 flex items-center justify-between shrink-0 sticky top-0 z-30">
        <div className="flex items-center gap-3">
          <button
            onClick={() => setMobileOpen((v) => !v)}
            className="lg:hidden p-1.5 rounded-md text-[var(--text-secondary)] hover:bg-[var(--bg-elevated)] cursor-pointer"
          >
            {mobileOpen ? <X className="w-4 h-4" /> : <Menu className="w-4 h-4" />}
          </button>

          <div
            onClick={() => navigate("/dashboard")}
            className="flex items-center gap-2 font-semibold tracking-tight text-sm cursor-pointer"
          >
            <span className="w-7 h-7 rounded-lg bg-[var(--accent)] flex items-center justify-center shadow-xs">
              <Sparkles className="w-3.5 h-3.5 text-white" />
            </span>
            <span className="hidden sm:inline">Nexora AI</span>
          </div>

          <span className="text-[var(--border-strong)] hidden sm:inline">/</span>

          {workspaces.length > 0 && (
            <select
              value={activeWorkspace?.id || ""}
              onChange={(e) => switchWorkspace(e.target.value)}
              className="nx-input py-1 px-2.5 max-w-[180px]"
            >
              {workspaces.map((ws) => (
                <option key={ws.id} value={ws.id}>
                  {ws.name} ({ws.role})
                </option>
              ))}
            </select>
          )}
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => setCmdOpen(true)}
            className="hidden md:flex items-center gap-2 px-3 py-1.5 rounded-lg nx-elevated text-xs text-[var(--text-muted)] hover:text-[var(--text-primary)] cursor-pointer"
          >
            <Search className="w-3.5 h-3.5" />
            <span>Search...</span>
            <kbd className="text-[10px] px-1.5 py-0.5 rounded bg-[var(--bg-surface)] border border-[var(--border-subtle)]">
              Ctrl K
            </kbd>
          </button>

          <button
            onClick={() => setBrainOpen(true)}
            className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-[var(--accent-soft)] text-[var(--accent)] text-xs font-medium hover:opacity-90 cursor-pointer"
            title="Open Nexora AI Brain"
          >
            <Bot className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">AI Brain</span>
          </button>

          <div className="relative">
            <button
              onClick={() => setQuickOpen((v) => !v)}
              className="nx-btn-primary inline-flex items-center gap-1 px-2.5 py-1.5"
            >
              <Plus className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">Create</span>
            </button>
            {quickOpen && (
              <div
                className="absolute right-0 mt-2 w-44 nx-card shadow-xl p-1.5 z-40 space-y-0.5"
                onMouseLeave={() => setQuickOpen(false)}
              >
                {[
                  { label: "New Post", to: "/studio" },
                  { label: "New Contact", to: "/crm/contacts" },
                  { label: "New Campaign", to: "/marketing/campaigns" },
                  { label: "New Task", to: "/operations/tasks" },
                  { label: "New Ticket", to: "/operations/tickets" },
                ].map((item) => (
                  <button
                    key={item.label}
                    onClick={() => {
                      setQuickOpen(false);
                      navigate(item.to);
                    }}
                    className="w-full text-left px-2.5 py-1.5 rounded-md text-xs hover:bg-[var(--bg-elevated)] cursor-pointer"
                  >
                    {item.label}
                  </button>
                ))}
              </div>
            )}
          </div>

          <div className="relative">
            <button
              onClick={() => setNotifOpen((v) => !v)}
              className="relative p-2 rounded-lg text-[var(--text-secondary)] hover:bg-[var(--bg-elevated)] cursor-pointer"
              title="Notifications"
            >
              <Bell className="w-4 h-4" />
              {unreadCount > 0 && (
                <span className="absolute top-1 right-1 w-2 h-2 rounded-full bg-rose-500" />
              )}
            </button>
            {notifOpen && (
              <div className="absolute right-0 mt-2 w-80 nx-card shadow-xl p-3 z-40">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-semibold">Notifications</span>
                  <button
                    onClick={markAllRead}
                    className="text-[11px] text-[var(--accent)] hover:underline cursor-pointer"
                  >
                    Mark all read
                  </button>
                </div>
                <div className="max-h-64 overflow-y-auto space-y-2">
                  {notifications.length === 0 && (
                    <div className="text-xs text-[var(--text-muted)] py-3 text-center">
                      No notifications yet.
                    </div>
                  )}
                  {notifications.map((n) => (
                    <div
                      key={n.id}
                      onClick={() => {
                        setNotifOpen(false);
                        if (n.link) navigate(n.link);
                      }}
                      className={`p-2 rounded-lg text-xs cursor-pointer ${
                        n.is_read ? "opacity-70" : "nx-elevated"
                      }`}
                    >
                      <div className="font-medium">{n.title}</div>
                      <div className="text-[11px] text-[var(--text-muted)] mt-0.5">{n.message}</div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          <button
            onClick={toggleTheme}
            title={`Switch to ${resolvedTheme === "dark" ? "light" : "dark"} mode`}
            className="p-2 rounded-lg text-[var(--text-secondary)] hover:bg-[var(--bg-elevated)] cursor-pointer"
          >
            {resolvedTheme === "dark" ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
          </button>

          <div className="flex items-center gap-2 pl-2 border-l border-[var(--border-subtle)]">
            <div className="text-right hidden xl:block">
              <div className="text-xs font-medium leading-none flex items-center justify-end gap-1.5">
                <span>{user?.name}</span>
                {activeWorkspace?.role && (
                  <span
                    className={`text-[9px] uppercase px-1.5 py-0.5 rounded font-semibold ${
                      hasMinRole(activeWorkspace.role, "admin")
                        ? "bg-[var(--accent-soft)] text-[var(--accent)]"
                        : "nx-elevated text-[var(--text-secondary)]"
                    }`}
                  >
                    {activeWorkspace.role}
                  </span>
                )}
              </div>
              <div className="text-[11px] text-[var(--text-muted)] mt-0.5">{user?.email}</div>
            </div>
            <button
              onClick={logout}
              title="Sign out"
              className="p-1.5 rounded-lg text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-elevated)] cursor-pointer"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </div>
      </header>

      <div className="flex flex-1 min-h-0 relative">
        {/* Desktop Sidebar */}
        <aside
          className={`hidden lg:flex flex-col border-r border-[var(--border-subtle)] bg-[var(--bg-surface)] p-3 shrink-0 transition-all duration-200 relative ${
            collapsed ? "w-16" : "w-60"
          }`}
        >
          <button
            onClick={() => setCollapsed((c) => !c)}
            title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            className="absolute -right-3 top-4 w-6 h-6 rounded-full nx-card flex items-center justify-center text-[var(--text-muted)] hover:text-[var(--text-primary)] shadow-xs cursor-pointer z-10"
          >
            {collapsed ? <ChevronRight className="w-3.5 h-3.5" /> : <ChevronLeft className="w-3.5 h-3.5" />}
          </button>
          {SidebarContent}
        </aside>

        {/* Mobile Drawer */}
        {mobileOpen && (
          <div className="fixed inset-0 z-40 lg:hidden flex">
            <div className="w-64 bg-[var(--bg-surface)] border-r border-[var(--border-subtle)] p-3 h-full">
              {SidebarContent}
            </div>
            <div className="flex-1 bg-black/50" onClick={() => setMobileOpen(false)} />
          </div>
        )}

        <main className="flex-1 overflow-y-auto p-5 lg:p-8">
          <div className="max-w-7xl mx-auto">{children}</div>
        </main>
      </div>

      <CommandPalette open={cmdOpen} onClose={() => setCmdOpen(false)} />
      <AIBrainDrawer open={brainOpen} onClose={() => setBrainOpen(false)} />
    </div>
  );
}
