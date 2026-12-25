// Which permission opens each page. The menu, the routes and the search box all use this list.
// The backend sends the user's permissions after login (backend/app/security/permissions.py).
// Hiding a page is only for a clean screen. The real protection is on the backend.
export const PAGE_PERMISSIONS = {
  "/ai-brain": "ai_brain.use",
  "/studio": "content.read",
  "/calendar": "content.read",
  "/marketing/media": "media.read",
  "/marketing/inbox": "inbox.read",
  "/marketing/campaigns": "campaigns.read",
  "/crm/contacts": "contacts.read",
  "/crm/companies": "companies.read",
  "/crm/pipeline": "leads.read",
  "/operations/tasks": "tasks.read",
  "/operations/tickets": "tickets.read",
  "/operations/email": "email.read",
  "/operations/forms": "forms.read",
  "/operations/automation": "automation.read",
  "/analytics": "analytics.read",
  "/settings/integrations": "social_accounts.manage",
};

// Pages that every logged-in user can open.
const OPEN_PAGES = ["/dashboard", "/settings/workspace"];

// A page missing from both lists stays closed, so a forgotten page is never shown by mistake.
export function canOpenPage(permissions, path) {
  if (OPEN_PAGES.includes(path)) return true;
  const needed = PAGE_PERMISSIONS[path];
  return Boolean(needed) && permissions.includes(needed);
}

// "Create" shortcuts used in the top bar and in the search box.
export const CREATE_SHORTCUTS = [
  { label: "New Post", path: "/studio", permission: "content.write" },
  { label: "New Contact", path: "/crm/contacts", permission: "contacts.write" },
  { label: "New Campaign", path: "/marketing/campaigns", permission: "campaigns.write" },
  { label: "New Task", path: "/operations/tasks", permission: "tasks.write" },
  { label: "New Ticket", path: "/operations/tickets", permission: "tickets.write" },
];
