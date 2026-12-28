import { useEffect, useState } from "react";
import { Building, Plus, Settings, Shield, Trash2, User } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import { useConfirm } from "../context/ConfirmContext";
import { useToast } from "../context/ToastContext";
import { apiRequest } from "../lib/api";

export default function WorkspaceSettingsPage() {
  const { user, activeWorkspace, createWorkspace, refreshMe, workspaceVersion, can } = useAuth();
  const { theme, setTheme } = useTheme();
  const toast = useToast();
  const confirm = useConfirm();
  const isAdmin = can("workspace.manage");

  const [tab, setTab] = useState(isAdmin ? "workspace" : "profile"); // profile, workspace, team, audit
  const [members, setMembers] = useState([]);
  const [invites, setInvites] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);

  const [profileName, setProfileName] = useState(user?.name || "");
  const [wsName, setWsName] = useState(activeWorkspace?.name || "");
  const [wsIndustry, setWsIndustry] = useState(activeWorkspace?.industry || "");
  const [newWsName, setNewWsName] = useState("");

  const [inviteEmail, setInviteEmail] = useState("");
  const [inviteRole, setInviteRole] = useState("editor");

  async function loadTeam() {
    const res = await apiRequest("/auth/workspace/members");
    setMembers(res.members || []);
    setInvites(res.invitations || []);
  }

  async function loadAudit() {
    try {
      const res = await apiRequest("/auth/audit-logs");
      setAuditLogs(res.events || []);
    } catch {}
  }

  useEffect(() => {
    setWsName(activeWorkspace?.name || "");
    setWsIndustry(activeWorkspace?.industry || "");
    if (isAdmin) {
      loadTeam().catch(() => {});
      loadAudit();
    } else {
      setTab("profile");
    }
  }, [workspaceVersion, activeWorkspace?.id]);

  async function saveProfile(e) {
    e.preventDefault();
    try {
      await apiRequest("/auth/profile", { method: "PATCH", body: JSON.stringify({ name: profileName }) });
      await refreshMe();
      toast.success("Profile updated");
    } catch (err) {
      toast.error(err.message);
    }
  }

  async function saveWorkspace(e) {
    e.preventDefault();
    try {
      await apiRequest("/auth/workspace", { method: "PATCH", body: JSON.stringify({ name: wsName, industry: wsIndustry }) });
      await refreshMe();
      toast.success("Workspace updated");
    } catch (err) {
      toast.error(err.message);
    }
  }

  async function handleCreateWorkspace(e) {
    e.preventDefault();
    if (!newWsName.trim()) return;
    try {
      await createWorkspace(newWsName.trim());
      setNewWsName("");
      toast.success("New workspace created & switched");
    } catch (err) {
      toast.error(err.message);
    }
  }

  async function sendInvite(e) {
    e.preventDefault();
    try {
      await apiRequest("/auth/workspace/invite", {
        method: "POST",
        body: JSON.stringify({ email: inviteEmail, role: inviteRole }),
      });
      toast.success(`Invitation sent to ${inviteEmail}`);
      setInviteEmail("");
      loadTeam();
    } catch (err) {
      toast.error(err.message);
    }
  }

  async function removeMember(member) {
    const yes = await confirm({
      title: `Remove ${member.name} from the team?`,
      message: "This person will lose access to this workspace. You can invite them again later.",
      action: "Remove",
    });
    if (!yes) return;
    try {
      await apiRequest(`/auth/workspace/members/${member.id}`, { method: "DELETE" });
      toast.success("Member removed");
      loadTeam();
    } catch (err) {
      toast.error(err.message);
    }
  }

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-lg font-semibold tracking-tight flex items-center gap-2">
          <Settings className="w-5 h-5 text-[var(--accent)]" />
          Settings &amp; Administration
        </h1>
        <p className="text-xs text-[var(--text-secondary)] mt-0.5">
          Manage your profile, theme preferences, workspaces, team RBAC roles, and audit logs
        </p>
      </div>

      <div className="flex flex-wrap gap-2 border-b border-[var(--border-subtle)] pb-2 text-xs">
        {[
          ...(isAdmin
            ? [
                { key: "workspace", label: "Workspace", icon: Building },
                { key: "team", label: "Team & Roles", icon: Shield },
              ]
            : []),
          { key: "profile", label: "My Profile & Theme", icon: User },
          ...(isAdmin ? [{ key: "audit", label: "Audit Logs", icon: Settings }] : []),
        ].map(({ key, label, icon: Icon }) => (
          <button
            key={key}
            onClick={() => setTab(key)}
            className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg font-medium cursor-pointer ${
              tab === key ? "bg-[var(--accent-soft)] text-[var(--accent)]" : "text-[var(--text-secondary)] hover:bg-[var(--bg-elevated)]"
            }`}
          >
            <Icon className="w-3.5 h-3.5" />
            {label}
          </button>
        ))}
      </div>

      {tab === "workspace" && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          <form onSubmit={saveWorkspace} className="nx-card p-5 space-y-3 text-xs">
            <h2 className="text-sm font-semibold">Active Workspace Settings</h2>
            <div>
              <label className="block text-[var(--text-secondary)] mb-1">Workspace Name</label>
              <input value={wsName} onChange={(e) => setWsName(e.target.value)} className="nx-input w-full" />
            </div>
            <div>
              <label className="block text-[var(--text-secondary)] mb-1">Industry</label>
              <input value={wsIndustry} onChange={(e) => setWsIndustry(e.target.value)} placeholder="e.g. SaaS, Agency, E-commerce" className="nx-input w-full" />
            </div>
            <button type="submit" className="nx-btn-primary">Save Workspace</button>
          </form>

          <form onSubmit={handleCreateWorkspace} className="nx-card p-5 space-y-3 text-xs">
            <h2 className="text-sm font-semibold">Create Additional Workspace</h2>
            <p className="text-[var(--text-muted)]">Launch a separate isolated workspace for another brand or client.</p>
            <input value={newWsName} onChange={(e) => setNewWsName(e.target.value)} placeholder="New workspace name..." className="nx-input w-full" />
            <button type="submit" className="nx-btn-secondary inline-flex items-center gap-1.5">
              <Plus className="w-3.5 h-3.5" />
              Create Workspace
            </button>
          </form>
        </div>
      )}

      {tab === "team" && (
        <div className="space-y-5">
          <form onSubmit={sendInvite} className="nx-card p-4 flex flex-wrap gap-2 items-center">
            <input required type="email" placeholder="Teammate email..." value={inviteEmail} onChange={(e) => setInviteEmail(e.target.value)} className="nx-input flex-1 min-w-[200px]" />
            <select value={inviteRole} onChange={(e) => setInviteRole(e.target.value)} className="nx-input">
              <option value="admin">Admin</option>
              <option value="manager">Manager</option>
              <option value="editor">Editor</option>
              <option value="sales_rep">Sales Rep</option>
              <option value="support_agent">Support Agent</option>
              <option value="analyst">Analyst</option>
              <option value="viewer">Viewer</option>
            </select>
            <button type="submit" className="nx-btn-primary">Send Invite</button>
          </form>

          <div className="nx-card p-5 space-y-3">
            <h2 className="text-sm font-semibold">Members ({members.length})</h2>
            <div className="space-y-2">
              {members.map((m) => (
                <div key={m.id} className="flex items-center justify-between p-3 rounded-lg nx-elevated text-xs">
                  <div>
                    <div className="font-medium">{m.name}</div>
                    <div className="text-[11px] text-[var(--text-muted)]">{m.email}</div>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="uppercase text-[10px] px-2 py-0.5 rounded nx-card">{m.role}</span>
                    {m.role !== "owner" && (
                      <button onClick={() => removeMember(m)} className="text-rose-500 cursor-pointer">
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
            {invites.length > 0 && (
              <div className="pt-3 border-t border-[var(--border-subtle)] text-xs">
                <div className="font-semibold mb-2">Pending Invitations ({invites.length})</div>
                {invites.map((inv) => (
                  <div key={inv.id} className="text-[11px] text-[var(--text-secondary)]">
                    {inv.email} · {inv.role}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {tab === "profile" && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5 text-xs">
          <form onSubmit={saveProfile} className="nx-card p-5 space-y-3">
            <h2 className="text-sm font-semibold">My Profile</h2>
            <input value={profileName} onChange={(e) => setProfileName(e.target.value)} className="nx-input w-full" />
            <button type="submit" className="nx-btn-primary">Save Profile</button>
          </form>

          <div className="nx-card p-5 space-y-3">
            <h2 className="text-sm font-semibold">Appearance &amp; Theme</h2>
            <div className="flex gap-2">
              {["light", "dark", "system"].map((mode) => (
                <button
                  key={mode}
                  onClick={() => setTheme(mode)}
                  className={`px-3 py-2 rounded-lg capitalize border cursor-pointer ${
                    theme === mode
                      ? "bg-[var(--accent-soft)] border-[var(--accent)] text-[var(--accent)] font-medium"
                      : "nx-elevated"
                  }`}
                >
                  {mode}
                </button>
              ))}
            </div>
          </div>
        </div>
      )}

      {tab === "audit" && (
        <div className="nx-card p-5 space-y-2 text-xs">
          <h2 className="text-sm font-semibold mb-2">Workspace Audit Log</h2>
          {auditLogs.length === 0 && <div className="text-[var(--text-muted)]">No audit events recorded yet.</div>}
          {auditLogs.map((ev) => (
            <div key={ev.id} className="flex items-center justify-between p-2.5 rounded-lg nx-elevated">
              <span>
                <strong className="font-mono-num">{ev.action}</strong> on {ev.entity_type}
              </span>
              <span className="text-[var(--text-muted)]">{new Date(ev.created_at).toLocaleString()}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
