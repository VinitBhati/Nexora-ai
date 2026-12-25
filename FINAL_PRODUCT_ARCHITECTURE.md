# NEXORA AI — FINAL PRODUCT ARCHITECTURE

## 1. Architectural Pattern: Modular Monolith

Nexora AI is structured as a **multi-tenant, workspace-isolated modular monolith**:
- **Backend:** Python / Flask 3.1 with domain-organized Blueprints, shared SQLAlchemy ORM models, service-layer business logic, and synchronous + background-capable task runners.
- **Frontend:** React 19 SPA with Vite 6, React Router 7, centralized CSS design tokens (Light & Dark themes), `ThemeContext`, `AuthContext`, and lazy-loaded module pages.
- **Database:** SQLAlchemy ORM supporting **SQLite** (local dev) and **MySQL** (`PyMySQL`, production) with idempotent schema migration utilities.

---

## 2. Backend Module Map (`backend/app/`)

### Blueprints (`app/blueprints/`)
| Blueprint | URL Prefix | Responsibilities |
|---|---|---|
| `auth.py` | `/api/auth` | Registration, login, JWT purpose-checked verify/reset, profile, workspace switching/creation, member roles, invitations. |
| `analytics.py` | `/api/analytics` | Command Center overview, date/platform/campaign filters, multi-module analytics, saved reports, CSV export. |
| `ai.py` | `/api/ai` | Nexora AI Brain conversational assistant (with structured DB tools & action confirmation), content gen/rewrite, smart reply, lead scoring, ticket triage. |
| `social.py` | `/api/social` | Social accounts, post CRUD, campaign linking, scheduling, publishing runner, approval status. |
| `inbox.py` | `/api/inbox` | Unified Social Inbox: conversations, messages, assignment, internal notes, sentiment, convert-to-lead. |
| `crm.py` | `/api/crm` | Contacts (CRUD, import/export, duplicate check, Customer 360), Companies, Deals/Leads, Pipeline Stages, Interactions. |
| `campaigns.py` | `/api/campaigns` | Campaign CRUD, budget/ROI tracking, linked posts & leads, comparison. |
| `automation.py` | `/api/automation` | Workflow builder CRUD, trigger/condition/action engine, execution logs, enable/disable. |
| `tickets.py` | `/api/tickets` | Customer Support & Ticketing, comments, SLA tracking, AI classification & reply drafting. |
| `communications.py` | `/api/communications` | Email templates, outbound CRM emails, email logs, public/workspace lead capture Forms & submissions. |
| `operations.py` | `/api/operations` | Tasks (Kanban/List/Calendar), Media Library uploads & metadata, Notifications, Global Search (`/api/search`), Audit Logs. |

### Services (`app/services/`)
- `ai_service.py`: Provider-neutral LLM abstraction (Groq API + deterministic local fallback), sentiment analysis, lead scoring & explanation, Nexora AI Brain tool-calling over workspace-scoped SQLAlchemy queries.
- `automation_engine.py`: Evaluates workflow triggers (`lead_created`, `lead_score_threshold`, `ticket_created`, `interaction_received`) and executes safe actions (`assign_owner`, `create_task`, `send_notification`, `update_lead_status`) with `WorkflowExecution` logging.
- `social_adapter.py`: Pluggable adapter interface (`MockSocialAdapter` for demo/sandbox, `LiveSocialAdapter` hook for Meta/LinkedIn/X OAuth).
- `email_service.py`: SMTP + dev-console email delivery with `EmailLog` persistence.
- `migration_service.py`: Safe idempotent schema upgrade helper for SQLite and MySQL (adds new tables and missing columns without dropping existing data).

---

## 3. Frontend Architecture (`frontend/src/`)

### Core Contexts & Design System
- `src/index.css`: Centralized CSS custom properties (`--bg-app`, `--bg-surface`, `--bg-elevated`, `--border-subtle`, `--text-primary`, `--text-secondary`, `--text-muted`, `--accent`, `--accent-hover`, `--success`, `--warning`, `--danger`) for `:root` (Light) and `.dark` (Dark).
- `src/context/ThemeContext.jsx`: Persistent `light` / `dark` / `system` preference in `localStorage` (`nexora_theme`), instant class toggle on `<html>`, zero-flash inline script in `index.html`.
- `src/context/AuthContext.jsx`: Auth state, JWT token, multi-workspace switching without full page reload (`workspaceVersion` key), role helpers.

### Enterprise Application Shell (`src/components/AppShell.jsx`)
- **Top Bar:** Nexora logo, Workspace selector, Global Search trigger (`Ctrl+K`), AI Brain quick toggle, Notifications bell, Quick Create (`+`) menu, Theme switcher, User profile menu.
- **Collapsible Sidebar:** Grouped into logical enterprise modules:
  1. **Command & AI:** Overview, Nexora AI Brain
  2. **Marketing & Social:** Content Studio, Calendar, Media Library, Unified Inbox, Campaigns
  3. **CRM & Sales:** Contacts & 360, Companies, Sales Pipeline, Tasks
  4. **Operations & Support:** Support Tickets, Email Center, Lead Forms, Automation
  5. **Intelligence & Admin:** Analytics & Reports, Integrations, Settings
- **Shared Components (`src/components/ui/`):** `CommandPalette.jsx`, `AIBrainDrawer.jsx`, `NotificationPopover.jsx`, `PageHeader.jsx`, `EmptyState.jsx`, `StatusBadge.jsx`, `Modal.jsx`, `ToastContext.jsx`.

---

## 4. Security & Multi-Tenancy
- Every tenant-owned table carries `workspace_id` with an index.
- Every protected endpoint uses `@require_permission("module.action")` which verifies JWT, resolves `X-Workspace-Id` against `WorkspaceMember`, and enforces RBAC (`owner > admin > manager > editor > sales_rep > support_agent > analyst > viewer`).
- JWT `purpose` claim validation on email verification and password reset tokens.
- Sensitive actions logged to `AuditEvent`.
- No API keys or social access tokens ever returned to the frontend.
