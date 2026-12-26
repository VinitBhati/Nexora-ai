# Nexora AI — Complete Project Context (LLM Reference)

> **Purpose of this file:** Share this single document with any LLM so it immediately understands the full **Nexora AI** codebase—architecture, run commands, modules, API endpoints, database models, frontend routes, and conventions—and can answer your questions or help you write code accurately.

---

## 1. Project Overview

**Nexora AI** is a full-stack, multi-tenant **AI-powered Marketing, Social Media, CRM, Sales, Support & Automation Platform**.
- **Backend:** Python 3, Flask 3.1.0, Flask-SQLAlchemy 3.1.1, Flask-JWT-Extended 4.7.1, Flask-CORS 5.0.1, bcrypt 4.2.1.
- **Frontend:** React 19, Vite 6.2.0, Tailwind CSS v4, React Router v7, Recharts, Framer Motion, Lucide React.
- **Database:** SQLite (`backend/instance/nexora_dev.db`) by default for local development; MySQL (`mysql+pymysql://...`) supported via `DATABASE_URL`; optional Redis (`REDIS_URL`).

---

## 2. How to Run & Test Locally

### Start Backend (Port `5000`)
```powershell
cd backend
.\.venv\Scripts\python.exe run.py
```
- Entrypoint: `backend/run.py` calls `create_app()`. `backend/app/config.py` loads `backend/.env` first. Debug is off unless `FLASK_DEBUG=1`.
- On startup, `create_app()` runs `ensure_schema_updates()` and `seed_demo_data()` (skipped when `TESTING=True`).
- Health check: `GET http://localhost:5000/api/health` → `{"status": "ok", "service": "nexora-ai-api"}`.

### Start Frontend (Port `5173`)
```powershell
cd frontend
npm run dev
```
- Vite (`frontend/vite.config.js`) serves the React app on `http://localhost:5173` and proxies all `/api/*` requests to `http://127.0.0.1:5000`.

### Auto-Seeded Demo Credentials
- **Email:** `demo@nexora.ai`
- **Password:** `nexora123`
- **Workspace:** `Acme Growth Studio` (Role: `owner`)
- **Other roles (manager, two sales reps, support, second marketing user):** see `DEMO_TEAM` in `backend/app/seed_team.py`. Demo only, remove before going online.

### Run Backend Tests
```powershell
cd backend
.\.venv\Scripts\pytest.exe
```
- Uses `TestConfig` (`TESTING = True`, `SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"`) in `backend/tests/test_api.py`.

---

## 3. Repository Structure

```text
Master/
├── backend/
│   ├── run.py                          # Local Flask dev server entrypoint (port 5000)
│   ├── requirements.txt                # Python dependencies
│   ├── .env.example                    # Environment variable template
│   ├── tests/
│   │   └── test_api.py                 # API, RBAC, workspace isolation & integration tests
│   └── app/
│       ├── __init__.py                 # Application factory create_app(), registers 11 blueprints
│       ├── config.py                   # Config class reading env vars
│       ├── extensions.py               # Shared db (SQLAlchemy), jwt (JWTManager), cors (CORS)
│       ├── models.py                   # All 32 SQLAlchemy ORM models
│       ├── seed.py                     # Idempotent demo workspace & data seeder
│       ├── utils/
│       │   └── auth_helpers.py         # Current user, workspace resolution, audit logs
│       ├── security/                   # Role permissions, route decorator, own-row filters
│       ├── blueprints/                 # 11 modular REST API route blueprints
│       │   ├── auth.py                 # /api/auth
│       │   ├── analytics.py            # /api/analytics
│       │   ├── ai.py                   # /api/ai
│       │   ├── social.py               # /api/social
│       │   ├── campaigns.py            # /api/campaigns
│       │   ├── inbox.py                # /api/inbox
│       │   ├── crm.py                  # /api/crm
│       │   ├── tickets.py              # /api/tickets
│       │   ├── communications.py       # /api (email templates/logs/send + forms)
│       │   ├── operations.py           # /api (tasks, media, notifications, search)
│       │   └── automation.py           # /api/automation
│       └── services/                   # Business logic & external adapters
│           ├── ai_service.py           # Groq chat + deterministic fallback, lead scoring, triage, brain
│           ├── automation_engine.py    # Trigger -> Condition -> Action workflow runner
│           ├── email_service.py        # SMTP sender (console log fallback in dev)
│           ├── migration_service.py    # ensure_schema_updates() startup schema helper
│           └── social_adapter.py       # MockSocialAdapter for demo social publishing
└── frontend/
    ├── package.json                    # React 19, Vite 6, Tailwind v4, Router v7, Recharts
    ├── vite.config.js                  # Port 5173 + /api proxy to 127.0.0.1:5000
    └── src/
        ├── App.jsx                     # BrowserRouter, ProtectedRoutes, Context providers
        ├── lib/
        │   ├── api.js                  # apiRequest() & apiUpload() attaching JWT + X-Workspace-Id
        │   └── access.js               # Page -> permission map, canOpenPage()
        ├── context/
        │   ├── AuthContext.jsx         # Auth state, login/logout, workspace state
        │   ├── ThemeContext.jsx        # Dark/light theme state
        │   └── ToastContext.jsx        # Global toast notifications
        ├── components/
        │   ├── AppShell.jsx            # Sidebar navigation, topbar, theme/workspace switcher
        │   ├── AIBrainDrawer.jsx       # Slide-over AI assistant drawer
        │   └── CommandPalette.jsx      # Global Ctrl+K search & quick-navigation palette
        └── pages/                      # 19 route pages (listed in Section 8)
```

---

## 4. Core Architecture, Multi-Tenancy & RBAC

1. **Request Flow:**
   - Frontend (`frontend/src/lib/api.js`) reads `nexora_token` and `nexora_workspace_id` from `localStorage` and sends:
     - `Authorization: Bearer <jwt>`
     - `X-Workspace-Id: <workspace_id>`
   - Flask (`backend/app/security/decorators.py`) protects routes with `@require_permission("module.action")`.
   - `get_active_workspace_id(user_id)` resolves `X-Workspace-Id` header (or `workspace_id` query param, or the user's first `WorkspaceMember` row) and verifies membership.
   - Nearly every business table has a `workspace_id` foreign key so workspaces are strictly isolated.

2. **RBAC (`backend/app/security/`):**
   - `permissions.py` lists the permissions of each role. `scope.py` limits rows: owner, admin and manager see all rows, other roles see only rows assigned to them.
   - Login and `/api/auth/me` return a `permissions` list for each workspace.
   - `frontend/src/lib/access.js` maps each page to a permission. The menu, routes, search and buttons use it only to hide things. The backend is the real security check.

3. **Environment Variables (`backend/app/config.py` / `.env.example`):**
   - `SECRET_KEY`, `JWT_SECRET_KEY` (JWT access token expires in 12 hours)
   - `DATABASE_URL` (defaults to `sqlite:///nexora_dev.db`)
   - `REDIS_URL`, `FRONTEND_URL` (defaults to `http://localhost:5173`), `CORS_ORIGINS` (`*`)
   - `GEMINI_API_KEY`, `GROQ_API_KEY` (optional; AI falls back to deterministic local generation if unset)
   - `SMTP_HOST`, `SMTP_PORT` (`587`), `SMTP_USER`, `SMTP_PASS` (optional; logs to console in dev)
   - `META_APP_ID`, `META_APP_SECRET`, `LINKEDIN_CLIENT_ID`, `LINKEDIN_CLIENT_SECRET` (optional)
   - `UPLOAD_FOLDER` (defaults to `backend/instance/uploads`), `MAX_CONTENT_LENGTH` (`16 MB`)

---

## 5. Backend API Endpoints (11 Blueprints)

| Blueprint | Prefix | Key Endpoints |
|---|---|---|
| `auth_bp` | `/api/auth` | `POST /register`, `POST /login`, `GET /me`, `PATCH /profile`, `POST /change-password`, `GET/PUT /preferences`, `POST /verify-email`, `POST /resend-verification`, `POST /forgot-password`, `POST /reset-password`, `POST /workspaces`, `PATCH /workspace`, `GET /workspace/members`, `POST /workspace/invite`, `PATCH/DELETE /workspace/members/<id>`, `POST /workspace/invite-info`, `POST /workspace/accept-invite`, `GET /audit-logs` |
| `analytics_bp` | `/api/analytics` | `GET /overview`, `GET /modules`, `GET /export`, `GET/POST /reports` |
| `ai_bp` | `/api/ai` | `POST /generate-content`, `POST /rewrite`, `POST /smart-reply`, `GET /lead-score/<contact_id>`, `POST /ticket-triage`, `POST /brain/chat`, `POST /brain/execute` |
| `social_bp` | `/api/social` | `GET /accounts`, `POST /accounts/connect-demo`, `DELETE /accounts/<id>`, `GET/POST /posts`, `PATCH/DELETE /posts/<id>`, `POST /posts/<id>/publish`, `POST /posts/run-scheduled` |
| `campaigns_bp` | `/api/campaigns` | `GET/POST ""`, `PATCH/DELETE /<campaign_id>` |
| `inbox_bp` | `/api/inbox` | `GET/POST /conversations`, `GET/PATCH /conversations/<id>`, `POST /conversations/<id>/messages`, `POST /conversations/<id>/ai-suggest`, `POST /conversations/<id>/convert-lead` |
| `crm_bp` | `/api/crm` | `GET/POST /contacts`, `GET/PATCH/DELETE /contacts/<id>`, `GET /contacts/<id>/360`, `GET /contacts/export`, `POST /contacts/import`, `POST /contacts/<id>/interactions`, `GET/POST /companies`, `DELETE /companies/<id>`, `GET /pipeline`, `POST /pipeline/stages`, `POST /leads`, `PATCH /leads/<id>/stage`, `PATCH/DELETE /leads/<id>` |
| `tickets_bp` | `/api/tickets` | `GET/POST ""`, `GET/PATCH /<ticket_id>`, `POST /<ticket_id>/comments` |
| `comm_bp` | `/api` | `GET/POST /email/templates`, `GET /email/logs`, `POST /email/send`, `GET/POST /forms`, `GET /forms/<id>/submissions`, `POST /forms/public/<slug>/submit` |
| `ops_bp` | `/api` | `GET/POST /tasks`, `PATCH/DELETE /tasks/<id>`, `GET /media`, `POST /media/upload`, `GET /media/files/<ws_id>/<filename>`, `DELETE /media/<id>`, `GET /notifications`, `POST /notifications/read-all`, `GET /search` |
| `automation_bp` | `/api/automation` | `GET/POST /workflows`, `PATCH /workflows/<id>/toggle`, `POST /workflows/<id>/test`, `DELETE /workflows/<id>` |

---

## 6. Backend Services (`backend/app/services/`)

- **`ai_service.py`**:
  - `generate_post_content()`, `rewrite_content()`, `analyze_sentiment()`, `generate_smart_reply()`, `score_lead_explainable()`, `triage_ticket()`, `gather_workspace_context()`, `brain_chat()`.
  - Uses Groq (`_call_groq_chat`) when `GROQ_API_KEY` is configured and automatically falls back to deterministic local logic (`_build_local_draft`, etc.) when offline or unconfigured.
- **`automation_engine.py`**:
  - `trigger_workflows(workspace_id, trigger_type, payload)` evaluates active `AutomationWorkflow` rules (`_matches_conditions`, `_render_template`), executes actions, and records `WorkflowExecution`.
- **`email_service.py`**:
  - `send_email()`, `send_verification_email()`, `send_password_reset_email()`, `send_workspace_invite_email()`.
- **`social_adapter.py`**:
  - `MockSocialAdapter` + `get_social_adapter(is_mock=True)` for hybrid demo/live social publishing.
- **`migration_service.py`**:
  - `ensure_schema_updates()` runs on app startup to ensure tables/columns exist.

---

## 7. Database Models (`backend/app/models.py` — 32 Models)

- **Auth & Multi-Tenancy:** `User`, `Workspace`, `WorkspaceMember`, `WorkspaceInvitation`, `UserPreference`, `AuditEvent`
- **Social & Marketing:** `SocialAccount`, `Campaign`, `Post`, `PostTarget`, `MediaAsset`
- **CRM & Sales:** `Company`, `Contact`, `SocialProfile`, `Interaction`, `PipelineStage`, `Lead`
- **Inbox & Support:** `Conversation`, `Message`, `SupportTicket`, `TicketComment`
- **Email & Forms:** `EmailTemplate`, `EmailLog`, `Form`, `FormSubmission`
- **Operations, AI & Analytics:** `Task`, `AutomationWorkflow`, `WorkflowExecution`, `Notification`, `Report`, `AIGeneration`, `AnalyticsDaily`

---

## 8. Frontend Pages & Routes (`frontend/src/App.jsx`)

- **Public Route:** `/login` → `LoginPage.jsx`
- **Protected Routes (wrapped in `AppShell`):**
  - `/dashboard` → `OverviewPage.jsx` (Command Center)
  - `/ai-brain` → `AIBrainPage.jsx` (Nexora AI Brain)
  - `/studio` → `StudioPage.jsx` (Content Studio)
  - `/calendar` → `CalendarPage.jsx` (Content Calendar)
  - `/marketing/media` → `MediaLibraryPage.jsx`
  - `/marketing/inbox` → `InboxPage.jsx` (Unified Inbox)
  - `/marketing/campaigns` → `CampaignsPage.jsx`
  - `/crm/contacts` → `ContactsPage.jsx` (Contacts & 360 View)
  - `/crm/companies` → `CompaniesPage.jsx`
  - `/crm/pipeline` → `PipelinePage.jsx` (Sales Pipeline Kanban)
  - `/operations/tasks` → `TasksPage.jsx`
  - `/operations/tickets` → `TicketsPage.jsx`
  - `/operations/email` → `EmailCenterPage.jsx`
  - `/operations/forms` → `FormsPage.jsx`
  - `/operations/automation` → `AutomationPage.jsx` (only for Owner and Admin)
  - `/analytics` → `AnalyticsPage.jsx`
  - `/settings/integrations` → `IntegrationsPage.jsx`
  - `/settings/workspace` → `WorkspaceSettingsPage.jsx`
  - `*` → redirects to `/dashboard`

---

## 9. How to Use This File With Any LLM

Paste or upload `LLM_PROJECT_CONTEXT.md` into any LLM chat and ask questions like:
- *"Explain how authentication and workspace isolation work in Nexora AI."*
- *"Add a new field to `Contact` in `models.py` and expose it in `crm.py` and `ContactsPage.jsx`."*
- *"How does the AI Brain execute actions, and where is it defined?"*
- *"Write a new automation trigger for when a ticket is created."*
