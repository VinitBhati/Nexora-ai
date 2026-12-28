import { createContext, useContext, useEffect, useState } from "react";
import { canOpenPage } from "../lib/access";
import { apiRequest } from "../lib/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [workspaces, setWorkspaces] = useState([]);
  const [activeWorkspace, setActiveWorkspace] = useState(null);
  const [workspaceVersion, setWorkspaceVersion] = useState(0);
  const [loading, setLoading] = useState(true);

  async function loadMe() {
    const token = localStorage.getItem("nexora_token");
    if (!token) {
      setLoading(false);
      return;
    }
    try {
      const data = await apiRequest("/auth/me");
      setUser(data.user);
      setWorkspaces(data.workspaces || []);
      const savedId = Number(localStorage.getItem("nexora_workspace_id"));
      const current =
        data.workspaces.find((w) => w.id === savedId) || data.workspaces[0] || null;
      setActiveWorkspace(current);
      if (current) {
        localStorage.setItem("nexora_workspace_id", String(current.id));
      }
    } catch {
      localStorage.removeItem("nexora_token");
      localStorage.removeItem("nexora_workspace_id");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadMe();
  }, []);

  async function login(email, password) {
    const data = await apiRequest("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    localStorage.setItem("nexora_token", data.access_token);
    setUser(data.user);
    setWorkspaces(data.workspaces || []);
    const first = data.workspaces?.[0] || null;
    setActiveWorkspace(first);
    if (first) localStorage.setItem("nexora_workspace_id", String(first.id));
    setWorkspaceVersion((v) => v + 1);
    return data;
  }

  async function register(name, email, password, workspaceName, inviteToken) {
    const data = await apiRequest("/auth/register", {
      method: "POST",
      body: JSON.stringify({ name, email, password, workspace_name: workspaceName, invite_token: inviteToken }),
    });
    localStorage.setItem("nexora_token", data.access_token);
    setUser(data.user);
    setWorkspaces([data.workspace]);
    setActiveWorkspace(data.workspace);
    localStorage.setItem("nexora_workspace_id", String(data.workspace.id));
    setWorkspaceVersion((v) => v + 1);
    return data;
  }

  // Join the company from an invite link and open it.
  async function acceptInvite(token) {
    const data = await apiRequest("/auth/workspace/accept-invite", {
      method: "POST",
      body: JSON.stringify({ token }),
    });
    localStorage.setItem("nexora_workspace_id", String(data.workspace_id));
    await loadMe();
    setWorkspaceVersion((v) => v + 1);
  }

  async function createWorkspace(name, industry = "") {
    const data = await apiRequest("/auth/workspaces", {
      method: "POST",
      body: JSON.stringify({ name, industry }),
    });
    const ws = data.workspace;
    setWorkspaces((prev) => [...prev, ws]);
    setActiveWorkspace(ws);
    localStorage.setItem("nexora_workspace_id", String(ws.id));
    setWorkspaceVersion((v) => v + 1);
    return ws;
  }

  async function verifyEmailNow() {
    await apiRequest("/auth/verify-email", { method: "POST" });
    setUser((prev) => (prev ? { ...prev, email_verified: true } : prev));
  }

  function switchWorkspace(wsId) {
    const found = workspaces.find((w) => w.id === Number(wsId));
    if (found) {
      setActiveWorkspace(found);
      localStorage.setItem("nexora_workspace_id", String(found.id));
      setWorkspaceVersion((v) => v + 1);
    }
  }

  function logout() {
    localStorage.removeItem("nexora_token");
    localStorage.removeItem("nexora_workspace_id");
    setUser(null);
    setWorkspaces([]);
    setActiveWorkspace(null);
  }

  // What the current user may do in the active workspace.
  const permissions = activeWorkspace?.permissions || [];
  const can = (permission) => permissions.includes(permission);
  const canOpen = (path) => canOpenPage(permissions, path);

  return (
    <AuthContext.Provider
      value={{
        user,
        workspaces,
        activeWorkspace,
        can,
        canOpen,
        workspaceVersion,
        loading,
        login,
        register,
        acceptInvite,
        createWorkspace,
        refreshMe: loadMe,
        verifyEmailNow,
        switchWorkspace,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
