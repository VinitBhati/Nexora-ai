const API_BASE = "/api";

export function getToken() {
  return localStorage.getItem("nexora_token") || "";
}

export function getWorkspaceId() {
  return localStorage.getItem("nexora_workspace_id") || "";
}

export async function apiRequest(path, options = {}) {
  const token = getToken();
  const wsId = getWorkspaceId();

  const headers = {
    "Content-Type": "application/json",
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(wsId ? { "X-Workspace-Id": wsId } : {}),
    ...(options.headers || {}),
  };

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.error || `Request failed (${res.status})`);
  }
  return data;
}

export async function apiUpload(path, formData) {
  const token = getToken();
  const wsId = getWorkspaceId();
  const headers = {
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(wsId ? { "X-Workspace-Id": wsId } : {}),
  };
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers,
    body: formData,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.error || `Upload failed (${res.status})`);
  }
  return data;
}
