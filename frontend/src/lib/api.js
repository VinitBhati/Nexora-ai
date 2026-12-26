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

// Load a protected file (such as an uploaded image) with the user's login.
// A normal <img src="..."> cannot send the login, so the file is fetched here first.
export async function apiFile(url) {
  const res = await fetch(url, {
    headers: { Authorization: `Bearer ${getToken()}`, "X-Workspace-Id": getWorkspaceId() },
  });
  if (!res.ok) throw new Error(`Could not load file (${res.status})`);
  return res.blob();
}
