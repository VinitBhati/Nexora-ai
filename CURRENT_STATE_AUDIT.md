# NEXORA AI — CURRENT STATE AUDIT

**Audit Date:** 2026-12-04  
**Codebase Version:** MVP v0.1.0  
**Backend:** Python / Flask 3.1.0 / SQLAlchemy / JWT / SQLite (`nexora_dev.db`) or MySQL (`PyMySQL`)  
**Frontend:** React 19 / Vite 6 / Tailwind CSS v4 / React Router 7 / Recharts / Lucide React

---

## 1. Executive Summary

Nexora AI currently exists as a **clean, working MVP** demonstrating a unified Social Publishing + CRM flow. Both backend (`pytest`: 2/2 passing) and frontend (`vite build`) are functional. However, the platform is currently an early-stage prototype with 15 database tables, 5 backend blueprints, and 9 frontend pages. Several enterprise capabilities—including dual light/dark theming, collapsible navigation, global search (`Ctrl+K`), Customer 360, Companies, Deals, Tasks, Unified Social Inbox, Campaigns UI, Marketing Automation, Support Ticketing, Forms, Media Library, AI Business Brain, and role-granular RBAC—are either partial or missing.

---

## 2. Backend Audit

### 2.1 Architecture & Configuration (`backend/app/`)
- **`__init__.py`**: Application factory `create_app()`. Registers 5 blueprints (`auth`, `social`, `crm`, `ai`, `analytics`), initializes `db`, `jwt`, `cors`, runs `db.create_all()` and `seed_demo_data()` on startup.
- **`config.py`**: Reads `SECRET_KEY`, `JWT_SECRET_KEY`, `SQLALCHEMY_DATABASE_URI` (defaults to `sqlite:///nexora_dev.db`), `GROQ_API_KEY`, `GEMINI_API_KEY`, `SMTP_*`, `REDIS_URL`.
  - **Security Note:** Default `JWT_SECRET_KEY` (`"nexora-dev-jwt-secret"`) is 21 bytes, triggering `InsecureKeyLengthWarning` for HS256 (minimum recommended: 32 bytes).
  - **CORS:** Currently `origins: "*"` on `/api/*`; should be configurable via `CORS_ORIGINS` / `FRONTEND_URL` in production.
- **Migrations:** Currently relies on `db.create_all()` with no Alembic/Flask-Migrate setup or incremental schema migration script.

### 2.2 Models (`backend/app/models.py`)
15 models implemented:
1. `User` (basic auth fields, `email_verified`, `is_active`)
2. `Workspace` (`name`, `slug`, `owner_id`)
3. `WorkspaceMember` (`role`: `owner`, `admin`, `editor`, `viewer`)
4. `WorkspaceInvitation` (`token_hash`, `status`, `expires_at`)
5. `SocialAccount` (`platform`, `is_mock`, `status`, encrypted token columns—currently unused)
6. `Campaign` (defined in DB, **no API endpoints or UI**)
7. `Post` & `PostTarget` (`draft`, `scheduled`, `published`, `metrics_snapshot`)
8. `Contact` (`lead_score`, `sentiment_avg`, `lifecycle_stage`)
9. `SocialProfile` (linked to `Contact`)
10. `Interaction` (`comment`, `dm`, `mention`, `like`, `share`, `email`, sentiment fields)
11. `PipelineStage` & `Lead` (basic Kanban lead tracking)
12. `AIGeneration` (logs `content_gen` and `smart_reply`)
13. `AnalyticsDaily` (daily aggregate metrics)

### 2.3 Blueprints & Endpoints
- **`auth.py` (`/api/auth`)**: `register`, `login`, `me`, `verify-email`, `resend-verification`, `forgot-password`, `reset-password`, `workspace/members`, `workspace/invite`, `workspace/accept-invite`.
  - **Gap/Bug:** `verify-email` and `reset-password` use `@jwt_required()` without checking the `purpose` claim (`"verify"` vs `"reset"` vs standard access token).
  - **Gap:** `accept_invite` does not check `inv.expires_at < utcnow()`.
  - **Gap:** No workspace creation endpoint for existing users, no member role update or removal endpoints, no profile update or password change endpoint.
- **`social.py` (`/api/social`)**: `accounts` (GET), `accounts/connect-demo` (POST), `accounts/<id>` (DELETE), `posts` (GET/POST), `posts/<id>/publish` (POST).
  - **Gap:** No post editing (`PATCH`), deleting (`DELETE`), or campaign linking; no background scheduler for `scheduled` posts; no media upload/library.
- **`crm.py` (`/api/crm`)**: `contacts` (GET/POST), `contacts/<id>` (GET), `contacts/<id>/interactions` (POST), `pipeline` (GET), `leads` (POST), `leads/<id>/stage` (PATCH).
  - **Gap:** No contact update/delete, no stage CRUD, no lead update/delete, no Companies, Deals, Tasks, or Customer 360 aggregation.
- **`ai.py` (`/api/ai`)**: `generate-content` (POST), `smart-reply` (POST).
  - **Gap:** `smart_reply` does not call Groq LLM (only rule-based templates). No conversational AI Business Brain, no natural-language analytics, no lead scoring explanation, no ticket/email drafting.
- **`analytics.py` (`/api/analytics`)**: `overview` (GET).
  - **Gap:** Only returns a fixed overview payload; no date range filtering, no platform filtering, no campaign/CRM/support/team analytics, no CSV/JSON export.

---

## 3. Frontend Audit (`frontend/src/`)

### 3.1 Styling & Theme (`index.css`, `index.html`, `AppShell.jsx`)
- **Hardcoded Dark Theme:** Every page and component hardcodes hex colors (`#0B0D10`, `#11141A`, `#161A22`, `#232834`, `#F3F4F6`, `#9CA3AF`). There is **no light mode**, **no theme switcher**, and **no CSS design tokens**.
- **Layout (`AppShell.jsx`):** Flat 8-item sidebar (6 main + 2 settings), not collapsible, no module grouping, no global search (`Ctrl+K`), no notifications center, no quick-create menu, no AI assistant drawer.
- **Workspace Switching (`AuthContext.jsx`):** Calls `window.location.reload()` on workspace switch instead of reactive state refresh.

### 3.2 Pages Audit
| Page | Status | Notes |
|---|---|---|
| `LoginPage.jsx` | Working | Login & register tabs; lacks forgot-password flow UI. |
| `OverviewPage.jsx` | Working (Basic) | 4 KPI cards, 14-day AreaChart, upcoming posts, recent signals. No date filters, no AI summary, no customizable widgets. |
| `StudioPage.jsx` | Working (Basic) | AI post generator + composer + post list. Lacks editing, media library, tone/optimization tools, campaign selector. |
| `CalendarPage.jsx` | Working (Basic) | Lists scheduled/published posts. Lacks full calendar grid & drag/reschedule. |
| `ContactsPage.jsx` | Working (Basic) | Contact list + slide-over interaction drawer + smart reply. Lacks full Customer 360, edit/delete, tags, companies, import/export. |
| `PipelinePage.jsx` | Working (Basic) | Stage columns + add lead + move stage. Lacks deal values forecasting, stage management, lead edit/delete. |
| `AnalyticsPage.jsx` | Working (Basic) | Basic charts from `/analytics/overview`. Lacks multi-module analytics, filters, and exports. |
| `IntegrationsPage.jsx` | Working (Demo) | Connects/disconnects demo social accounts. Lacks categorized marketplace & status details. |
| `WorkspaceSettingsPage.jsx` | Working (Basic) | Lists members & sends invites. Lacks role editing, member removal, profile/security/branding/API keys/audit tabs. |

---

## 4. Security & Performance Findings

1. **JWT Purpose Validation Missing:** `/verify-email` and `/reset-password` accept any valid JWT instead of verifying `claims["purpose"]`.
2. **JWT Key Length:** Dev fallback key is < 32 bytes.
3. **Invitation Expiry Check Missing:** `accept-invite` doesn't reject expired invitations.
4. **Workspace Isolation:** Existing `require_workspace_role` decorator correctly enforces workspace membership on decorated routes, which is a strong foundation to preserve and extend.
5. **No Rate Limiting / Audit Logging:** No `AuditEvent` or `ActivityLog` tracking for sensitive actions.
6. **No Pagination:** List endpoints (`/contacts`, `/posts`, `/leads`) return all rows without `page`/`per_page`.
