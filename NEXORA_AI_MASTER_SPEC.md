# NEXORA AI — MASTER PROJECT SPECIFICATION & LLM ONBOARDING GUIDE

> **Purpose:** This document is a complete, ground-truth technical specification of the **Nexora AI** codebase. It is structured so any engineer or LLM can immediately understand the architecture, data models, API surface, frontend routes, theming system, security model, and local/production setup.

---

## 1. Product Identity & Core Philosophy

**Product Name:** Nexora AI  
**Category:** AI-Powered Unified Business Management, Marketing Automation, Customer Relationship Management (CRM), Customer Support, and Content Intelligence Platform.  
**Core Philosophy:** *Everything connected. Everything intelligent. Everything in one place.*

Nexora AI is built as a **workspace-isolated modular monolith** (Python/Flask backend + React 19/Vite frontend + SQLAlchemy ORM supporting SQLite in dev and MySQL in production).

---

## 2. Tech Stack

### Backend (`backend/`)
- **Framework:** Python, Flask `3.1.0`, Flask Blueprints
- **ORM & DB:** Flask-SQLAlchemy `3.1.1`, `PyMySQL==1.1.1` (MySQL production), SQLite (`nexora_dev.db` default dev, `:memory:` in pytest)
- **Auth & Security:** `Flask-JWT-Extended==4.7.1`, `bcrypt==4.2.1`, `Flask-Cors==5.0.1`, `cryptography==44.0.1`
- **AI:** Provider-neutral `ai_service.py` supporting Groq (`llama-3.3-70b-versatile`) with a deterministic local fallback engine when `GROQ_API_KEY` is unset
- **Testing:** `pytest==8.3.4` (`backend/.venv`)

### Frontend (`frontend/`)
- **Framework:** React `19.0.0`, Vite `6.2.0`, React Router `7.2.0`
- **Styling:** Tailwind CSS `4.0.9` (`@tailwindcss/vite`) + centralized CSS design tokens (`--bg-app`, `--bg-surface`, etc.) for **Light & Dark** themes
- **Charts & Icons:** Recharts `2.15.1`, Lucide React `0.475.0`, Framer Motion `12.4.7`

---

## 3. Repository Structure

```text
Master/
├── backend/
│   ├── .env.example
│   ├── requirements.txt
│   ├── run.py
│   ├── tests/
│   │   └── test_api.py              # Comprehensive pytest suite (4 test suites)
│   └── app/
│       ├── __init__.py              # create_app() factory, registers 11 blueprints, runs migrations & seeding
│       ├── config.py                # Config class (JWT, DB, CORS, AI keys, SMTP, UPLOAD_FOLDER)
│       ├── extensions.py            # db, jwt, cors instances
│       ├── models.py                # 32 SQLAlchemy ORM models
│       ├── seed.py                  # Idempotent demo data seeder (demo@nexora.ai / nexora123)
│       ├── utils/
│       │   └── auth_helpers.py      # Current user, active workspace, log_audit_event()
│       ├── security/                # Role permissions, route decorator, own-row filters (see README.md inside)
│       ├── services/
│       │   ├── ai_service.py        # Content gen, rewrite, smart reply, sentiment, lead scoring, ticket triage, AI Brain
│       │   ├── automation_engine.py # Rule evaluator & action executor (tasks, notifications, owner assignment)
│       │   ├── email_service.py     # SMTP + dev-console email sender
│       │   ├── migration_service.py # Idempotent ensure_schema_updates() for SQLite & MySQL
│       │   └── social_adapter.py    # MockSocialAdapter + live OAuth extension hook
│       └── blueprints/
│           ├── auth.py              # /api/auth/*
│           ├── ai.py                # /api/ai/*
│           ├── analytics.py         # /api/analytics/*
│           ├── automation.py        # /api/automation/*
│           ├── campaigns.py         # /api/campaigns/*
│           ├── communications.py    # /api/email/* & /api/forms/*
│           ├── crm.py               # /api/crm/*
│           ├── inbox.py             # /api/inbox/*
│           ├── operations.py        # /api/tasks, /api/media, /api/notifications, /api/search
│           ├── social.py            # /api/social/*
│           └── tickets.py           # /api/tickets/*
└── frontend/
    ├── index.html                   # Zero-flash inline theme script + Inter/JetBrains Mono fonts
    ├── package.json
    ├── vite.config.js               # Proxies /api -> http://127.0.0.1:5000
    └── src/
        ├── App.jsx                  # ThemeProvider, ToastProvider, AuthProvider, BrowserRouter routes
        ├── index.css                # CSS variables (:root light, .dark dark) + .nx-* utility classes
        ├── lib/
        │   └── api.js               # apiRequest() & apiUpload() injecting Bearer JWT + X-Workspace-Id
        ├── context/
        │   ├── AuthContext.jsx      # User session, multi-workspace switching (reactive), createWorkspace
        │   ├── ThemeContext.jsx     # light / dark / system mode persisted in localStorage("nexora_theme")
        │   └── ToastContext.jsx     # toast.success / error / info notifications
        ├── components/
        │   ├── AppShell.jsx         # Enterprise collapsible sidebar, top bar, notifications, quick create, theme toggle
        │   ├── CommandPalette.jsx   # Ctrl+K / Cmd+K global search & quick navigation modal
        │   └── AIBrainDrawer.jsx    # Slide-over Nexora AI Brain assistant
        └── pages/
            ├── LoginPage.jsx
            ├── OverviewPage.jsx     # Business Command Center
            ├── AIBrainPage.jsx      # Full-page Nexora AI Brain
            ├── StudioPage.jsx       # Content Studio (AI draft, optimize, schedule, publish)
            ├── CalendarPage.jsx     # Monthly Content Calendar + run-scheduled trigger
            ├── MediaLibraryPage.jsx # Asset upload, folder organization, preview, copy URL
            ├── InboxPage.jsx        # Unified Social Inbox + Convert to Lead
            ├── CampaignsPage.jsx    # Campaign management & ROI tracking
            ├── ContactsPage.jsx     # Contacts list, CSV import/export, Customer 360 drawer
            ├── CompaniesPage.jsx    # B2B Companies & Organizations
            ├── PipelinePage.jsx     # Sales Pipeline Kanban & weighted forecasting
            ├── TasksPage.jsx        # Tasks Kanban (To Do, In Progress, Review, Done)
            ├── TicketsPage.jsx      # Customer Support Helpdesk + AI triage
            ├── EmailCenterPage.jsx  # Email templates, outbound composer, sent logs
            ├── FormsPage.jsx        # Lead Capture Form builder & public submission tester
            ├── AutomationPage.jsx   # Workflow builder, toggle, test run, execution logs
            ├── AnalyticsPage.jsx    # Multi-module analytics, saved reports, CSV export
            ├── IntegrationsPage.jsx # Categorized integrations marketplace (Demo adapters labeled)
            └── WorkspaceSettingsPage.jsx # Tabbed Workspace, Team RBAC, Profile/Theme, Audit Logs
```

---

## 4. Database Schema (`backend/app/models.py`)

All tenant-owned tables carry `workspace_id` (indexed) and are enforced at the backend API layer via `@require_permission`.

### Core Auth & Tenancy
- **`User`** (`users`): `id`, `name`, `email` (unique), `password_hash`, `email_verified`, `email_verified_at`, `is_active`, `created_at`, `updated_at`
- **`Workspace`** (`workspaces`): `id`, `name`, `slug` (unique), `owner_id`, `industry`, `timezone`, `brand_color`, `logo_url`, `plan`, timestamps
- **`WorkspaceMember`** (`workspace_members`): `id`, `workspace_id`, `user_id`, `role`, `joined_at` (unique `(workspace_id, user_id)`)
- **`WorkspaceInvitation`** (`workspace_invitations`): `id`, `workspace_id`, `email`, `role`, `token_hash`, `invited_by`, `status`, `expires_at`, `created_at`
- **`UserPreference`** (`user_preferences`): `id`, `user_id` (unique), `theme`, `dashboard_layout` (JSON), `ai_tone`, `notifications_enabled`
- **`AuditEvent`** (`audit_events`): `id`, `workspace_id`, `user_id`, `action`, `entity_type`, `entity_id`, `details` (JSON), `created_at`

### Marketing, Content & Social
- **`SocialAccount`** (`social_accounts`): `id`, `workspace_id`, `platform` (`instagram`, `facebook`, `linkedin`, `x`), `platform_account_id`, `account_name`, `account_handle`, `access_token_enc`, `refresh_token_enc`, `token_expires_at`, `is_mock`, `status`, `created_at`
- **`Campaign`** (`campaigns`): `id`, `workspace_id`, `name`, `description`, `objective`, `target_audience`, `budget`, `start_date`, `end_date`, `status`, `owner_id`, `created_by`, `created_at`
- **`Post`** (`posts`): `id`, `workspace_id`, `created_by`, `campaign_id`, `title`, `body`, `media_urls` (JSON), `hashtags` (JSON), `category`, `tags` (JSON), `approval_status`, `version`, `error_message`, `ai_generated`, `ai_prompt`, `status` (`draft`, `scheduled`, `published`, `failed`), `scheduled_at`, `published_at`, timestamps
- **`PostTarget`** (`post_targets`): `id`, `post_id`, `social_account_id`, `platform_post_id`, `status`, `error_message`, `published_at`, `metrics_snapshot` (JSON)
- **`MediaAsset`** (`media_assets`): `id`, `workspace_id`, `filename`, `original_name`, `mime_type`, `size_bytes`, `folder`, `tags` (JSON), `url`, `uploaded_by`, `created_at`
- **`Conversation`** (`conversations`): `id`, `workspace_id`, `contact_id`, `social_account_id`, `platform`, `subject`, `status`, `priority`, `assigned_to`, `unread_count`, `tags` (JSON), `sentiment_label`, `last_message_at`, `created_at`
- **`Message`** (`messages`): `id`, `workspace_id`, `conversation_id`, `sender_type` (`customer`, `agent`, `system`), `sender_id`, `sender_name`, `body`, `is_internal_note`, `sentiment_label`, `created_at`

### CRM, Sales & Operations
- **`Company`** (`companies`): `id`, `workspace_id`, `name`, `domain`, `industry`, `size`, `phone`, `website`, `owner_id`, `notes`, timestamps
- **`Contact`** (`contacts`): `id`, `workspace_id`, `company_id`, `full_name`, `email`, `phone`, `company`, `source`, `lifecycle_stage`, `lead_score`, `sentiment_avg`, `assigned_to`, `tags` (JSON), `custom_fields` (JSON), `communication_pref`, `churn_risk`, `notes`, timestamps
- **`SocialProfile`** (`social_profiles`): `id`, `workspace_id`, `contact_id`, `platform`, `platform_user_id`, `handle`, `display_name`, `avatar_url`, `created_at`
- **`Interaction`** (`interactions`): `id`, `workspace_id`, `social_account_id`, `social_profile_id`, `contact_id`, `post_target_id`, `type`, `direction`, `content`, `sentiment_label`, `sentiment_score`, `platform_interaction_id`, `occurred_at`, `created_at`
- **`PipelineStage`** (`pipeline_stages`): `id`, `workspace_id`, `name`, `position`, `color`
- **`Lead`** (`leads`): `id`, `workspace_id`, `contact_id`, `stage_id`, `campaign_id`, `company_id`, `title`, `estimated_value`, `probability`, `source`, `status` (`open`, `won`, `lost`), `assigned_to`, `expected_close_date`, `notes`, timestamps
- **`Task`** (`tasks`): `id`, `workspace_id`, `title`, `description`, `status` (`todo`, `in_progress`, `review`, `done`), `priority`, `due_date`, `assigned_to`, `created_by`, `contact_id`, `lead_id`, `campaign_id`, `ticket_id`, timestamps

### Support, Email, Forms, Automation & Analytics
- **`SupportTicket`** (`support_tickets`): `id`, `workspace_id`, `ticket_code`, `contact_id`, `subject`, `description`, `category`, `priority`, `status`, `assigned_to`, `sla_due_at`, `resolution_notes`, `ai_summary`, `sentiment_label`, timestamps
- **`TicketComment`** (`ticket_comments`): `id`, `workspace_id`, `ticket_id`, `author_id`, `author_name`, `body`, `is_internal`, `created_at`
- **`EmailTemplate`** (`email_templates`): `id`, `workspace_id`, `name`, `subject`, `body_html`, `category`, `created_by`, `created_at`
- **`EmailLog`** (`email_logs`): `id`, `workspace_id`, `contact_id`, `template_id`, `to_email`, `subject`, `body_preview`, `status`, `sent_by`, `created_at`
- **`AutomationWorkflow`** (`automation_workflows`): `id`, `workspace_id`, `name`, `description`, `trigger_type`, `condition_config` (JSON), `actions_config` (JSON), `is_active`, `run_count`, `last_run_at`, `created_by`, `created_at`
- **`WorkflowExecution`** (`workflow_executions`): `id`, `workspace_id`, `workflow_id`, `status`, `trigger_payload` (JSON), `result_summary`, `error_message`, `executed_at`
- **`Form`** (`forms`): `id`, `workspace_id`, `name`, `slug` (unique), `description`, `fields` (JSON), `is_active`, `submission_count`, `created_by`, `created_at`
- **`FormSubmission`** (`form_submissions`): `id`, `workspace_id`, `form_id`, `contact_id`, `data` (JSON), `created_at`
- **`Notification`** (`notifications`): `id`, `workspace_id`, `user_id`, `title`, `message`, `type`, `link`, `is_read`, `created_at`
- **`Report`** (`reports`): `id`, `workspace_id`, `name`, `module`, `config` (JSON), `created_by`, `created_at`
- **`AIGeneration`** (`ai_generations`): `id`, `workspace_id`, `user_id`, `feature_type`, `prompt`, `output_text`, `provider`, `model`, `tokens_used`, `accepted`, `created_at`
- **`AnalyticsDaily`** (`analytics_daily`): `id`, `workspace_id`, `social_account_id`, `metric_date`, `impressions`, `engagements`, `new_leads`, `conversions`, `sentiment_avg`

---

## 5. Security, RBAC & Multi-Tenancy

1. **Workspace Isolation:** Every workspace-scoped API endpoint uses `@require_permission("module.action")`. It verifies the JWT, reads `X-Workspace-Id` (or query param `workspace_id`, or first membership), checks `WorkspaceMember`, and rejects unauthorized cross-workspace access with `403`.
2. **Role permissions (`backend/app/security/permissions.py`):** each role has its own list of permissions, not a rank. Owner, admin and manager see all rows. Other roles see only rows assigned to them (`security/scope.py`).
3. **JWT Purpose Validation:**
   - `/api/auth/verify-email` rejects tokens whose `purpose` claim is not `None` or `"verify"`.
   - `/api/auth/reset-password` strictly requires `purpose == "reset"`.
   - `/api/auth/workspace/accept-invite` checks `expires_at` and marks expired tokens as `"expired"` (`410`).
4. **No Secret Leakage:** `GROQ_API_KEY`, `SECRET_KEY`, `JWT_SECRET_KEY`, `SMTP_PASS`, and social OAuth tokens are never returned to the frontend.

---

## 6. Complete Backend API Surface

### Health & Auth (`/api/auth`)
- `GET /api/health`
- `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`
- `PATCH /api/auth/profile`, `POST /api/auth/change-password`
- `GET/PUT /api/auth/preferences`
- `POST /api/auth/verify-email`, `POST /api/auth/resend-verification`
- `POST /api/auth/forgot-password`, `POST /api/auth/reset-password`
- `POST /api/auth/workspaces`, `PATCH /api/auth/workspace`
- `GET /api/auth/workspace/members`, `POST /api/auth/workspace/invite`, `PATCH/DELETE /api/auth/workspace/members/<id>`, `POST /api/auth/workspace/accept-invite`
- `GET /api/auth/audit-logs`

### AI & Nexora AI Brain (`/api/ai`)
- `POST /api/ai/generate-content` — Generate post copy + hashtags
- `POST /api/ai/rewrite` — Rewrite/optimize existing copy
- `POST /api/ai/smart-reply` — Generate reply suggestion + sentiment
- `GET /api/ai/lead-score/<contact_id>` — Explainable lead score, churn risk, next best action
- `POST /api/ai/ticket-triage` — Classify ticket category, priority, sentiment, summary, draft reply
- `POST /api/ai/brain/chat` — Natural-language business assistant grounded in SQLAlchemy workspace queries
- `POST /api/ai/brain/execute` — Confirmation-gated action execution (e.g., `create_task`)

### CRM, Companies & Pipeline (`/api/crm`)
- `GET/POST /api/crm/contacts`, `GET/PATCH/DELETE /api/crm/contacts/<id>`
- `GET /api/crm/contacts/<id>/360` — Aggregated Customer 360 (profile, company, leads, conversations, tickets, tasks, emails, AI intelligence)
- `GET /api/crm/contacts/export` (CSV), `POST /api/crm/contacts/import` (JSON rows from CSV)
- `POST /api/crm/contacts/<id>/interactions` — Logs interaction + updates `lead_score` & `sentiment_avg`
- `GET/POST /api/crm/companies`, `DELETE /api/crm/companies/<id>`
- `GET /api/crm/pipeline`, `POST /api/crm/pipeline/stages`
- `POST /api/crm/leads`, `PATCH/DELETE /api/crm/leads/<id>`, `PATCH /api/crm/leads/<id>/stage`

### Social, Calendar & Unified Inbox (`/api/social`, `/api/inbox`)
- `GET /api/social/accounts`, `POST /api/social/accounts/connect-demo`, `DELETE /api/social/accounts/<id>`
- `GET/POST /api/social/posts`, `PATCH/DELETE /api/social/posts/<id>`, `POST /api/social/posts/<id>/publish`, `POST /api/social/posts/run-scheduled`
- `GET/POST /api/inbox/conversations`, `GET/PATCH /api/inbox/conversations/<id>`
- `POST /api/inbox/conversations/<id>/messages`, `POST /api/inbox/conversations/<id>/ai-suggest`, `POST /api/inbox/conversations/<id>/convert-lead`

### Campaigns, Support, Email, Forms, Tasks, Media & Automation
- `GET/POST /api/campaigns`, `PATCH/DELETE /api/campaigns/<id>`
- `GET/POST /api/tickets`, `GET/PATCH /api/tickets/<id>`, `POST /api/tickets/<id>/comments`
- `GET/POST /api/email/templates`, `GET /api/email/logs`, `POST /api/email/send`
- `GET/POST /api/forms`, `GET /api/forms/<id>/submissions`, `POST /api/forms/public/<slug>/submit` (public)
- `GET/POST /api/tasks`, `PATCH/DELETE /api/tasks/<id>`
- `GET /api/media`, `POST /api/media/upload`, `GET /api/media/files/<ws_id>/<filename>`, `DELETE /api/media/<id>`
- `GET /api/notifications`, `POST /api/notifications/read-all`
- `GET /api/search?q=...` — Global search across 8 entity types
- `GET/POST /api/automation/workflows`, `PATCH /api/automation/workflows/<id>/toggle`, `POST /api/automation/workflows/<id>/test`, `DELETE /api/automation/workflows/<id>`

### Analytics (`/api/analytics`)
- `GET /api/analytics/overview?days=14&platform=...&campaign_id=...`
- `GET /api/analytics/modules`
- `GET /api/analytics/export` (CSV)
- `GET/POST /api/analytics/reports`

---

## 7. Frontend Architecture & Dual Theme System

1. **Zero-Flash Theme Initialization:** `frontend/index.html` runs an inline script before React mounts to apply `.dark` on `<html>` based on `localStorage.getItem("nexora_theme")`.
2. **Design Tokens (`frontend/src/index.css`):** All surfaces, borders, text colors, accents, and Recharts grid/axis/tooltip colors reference CSS custom properties (`--bg-app`, `--bg-surface`, `--bg-elevated`, `--border-subtle`, `--text-primary`, `--text-secondary`, `--text-muted`, `--accent`, `--chart-grid`, `--chart-axis`, `--tooltip-bg`).
3. **Reactive Workspace Switching:** `AuthContext.jsx` increments `workspaceVersion` when switching workspaces so pages re-fetch cleanly without `window.location.reload()`.
4. **Global Shortcuts & Drawers:** `Ctrl+K` / `Cmd+K` opens `CommandPalette.jsx`; the top bar "AI Brain" button opens `AIBrainDrawer.jsx` on any route.

---

## 8. Running & Testing Locally

### Backend
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v   # Runs all 4 test suites (in-memory SQLite)
.\.venv\Scripts\python.exe run.py         # Starts Flask API on http://127.0.0.1:5000
```
*Default Demo Login:* `demo@nexora.ai` / `nexora123` (auto-seeded on first non-test startup).

### Frontend
```powershell
cd frontend
npm.cmd run dev     # Starts Vite dev server on http://localhost:5173 (proxies /api -> :5000)
npm.cmd run build   # Production build verification
```

### Optional Production Environment Variables (`backend/.env`)
- `DATABASE_URL`: `mysql+pymysql://user:pass@host:3306/nexora_ai`
- `SECRET_KEY` & `JWT_SECRET_KEY`: >= 32-byte random secrets
- `GROQ_API_KEY`: Enables Groq `llama-3.3-70b-versatile` for AI Studio, Smart Reply, and AI Brain
- `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`: Enables live SMTP email delivery
- `META_APP_ID`, `META_APP_SECRET`, `LINKEDIN_CLIENT_ID`, `LINKEDIN_CLIENT_SECRET`: For live social OAuth adapters (Demo mode is clearly labeled when unset)
