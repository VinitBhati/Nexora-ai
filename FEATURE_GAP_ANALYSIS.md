# NEXORA AI — FEATURE GAP ANALYSIS

This document maps each required module (Modules A–P) against the current codebase and classifies capabilities as **Implemented**, **Partial**, **Mocked/Demo**, or **Missing**.

| Module | Feature / Capability | Current Status | Gap & Required Action |
|---|---|---|---|
| **Shell & UX** | Light & Dark Dual Theme + Tokens | **Missing** | Add CSS variables (`--bg-primary`, `--surface`, `--text`, etc.), `ThemeContext`, system detection, instant toggle, zero-flash init script. |
| **Shell & UX** | Collapsible Enterprise Sidebar | **Partial** | Refactor `AppShell.jsx` with collapsible groups, tooltips, active indicators, mobile drawer. |
| **Shell & UX** | Global Search (`Ctrl+K`) & Quick Create | **Missing** | Add `/api/search` backend endpoint + `CommandPalette` modal + Quick Create dropdown. |
| **Shell & UX** | Notifications & Onboarding | **Missing** | Add `Notification` model, `/api/notifications`, bell popover, and workspace onboarding checklist. |
| **A. Command Center** | KPIs, Charts, AI Summary, Filters | **Partial** | Extend `/api/analytics/overview` with date range, platform/campaign filters, period comparison, AI business summary, and saved widget layouts. |
| **B. Nexora AI Brain** | Conversational Business Assistant | **Missing** | Build `/api/ai/brain/chat` with structured workspace data tools (CRM, posts, campaigns, tickets, analytics), source citations, and confirmation gates for actions. |
| **C. Content & Publishing** | Studio, Calendar, Media, Approval | **Partial** | Add post edit/delete, campaign linking, AI rewrite/optimize, version/approval status, interactive calendar grid, and background/manual scheduled job runner. |
| **D. Unified Social Inbox** | Conversations, Assignment, Notes, AI Reply | **Missing** | Add `Conversation` & `Message` models, `/api/inbox/*` endpoints, demo conversation seeding, sentiment, assignment, internal notes, and Convert-to-Lead. |
| **E. Advanced CRM & 360** | Contacts, Leads, Companies, Deals, 360 | **Partial** | Add `Company`, `Deal`, `Task`, `Contact` tags/custom fields/edit/delete, CSV import/export, duplicate check, and full Customer 360 view. |
| **F. Campaigns** | Campaign CRUD, Attribution, ROI | **Partial** | Model exists (`Campaign`); build `/api/campaigns/*`, link posts & leads, track budget/ROI/conversions, and build `CampaignsPage.jsx`. |
| **G. Marketing Automation** | Visual Workflow Builder & Execution Logs | **Missing** | Add `AutomationWorkflow` & `WorkflowExecution` models, rule engine service, trigger hooks (new lead, high score, ticket), and `AutomationPage.jsx`. |
| **H. Customer Support** | Ticketing, SLA, AI Classification & Drafts | **Missing** | Add `SupportTicket` & `TicketComment` models, `/api/tickets/*`, AI triage/reply, and `TicketsPage.jsx`. |
| **I. Email Center** | Templates, Outbound CRM Email, Logs | **Partial** | `email_service.py` exists for auth/invites; add `EmailTemplate` & `EmailLog`, CRM outbound email composer, and `EmailCenterPage.jsx`. |
| **J. Forms & Lead Capture** | Form Builder, Public Links, Submissions | **Missing** | Add `Form` & `FormSubmission` models, public `/api/forms/public/<slug>/submit` creating CRM Contact+Lead, and `FormsPage.jsx`. |
| **K. Advanced Analytics** | Multi-Module Reports & CSV Export | **Partial** | Expand `/api/analytics/*` for Social, CRM, Campaigns, Support, Team, Automation; add `Report` model, CSV export, and upgraded `AnalyticsPage.jsx`. |
| **L. Tasks & Collaboration** | Task CRUD, Kanban/List, Comments | **Missing** | Add `Task` model, `/api/tasks/*`, personal & team task views, and `TasksPage.jsx`. |
| **M. Media Library** | Asset Upload, Folders, Tags, Previews | **Missing** | Add `MediaAsset` model, safe local/object upload endpoint `/api/media/*`, and `MediaLibraryPage.jsx`. |
| **N. Team & Workspaces** | Multi-Workspace, Granular Roles, Audit | **Partial** | Expand `ROLE_RANK` (`owner`, `admin`, `manager`, `editor`, `sales_rep`, `support_agent`, `analyst`, `viewer`), workspace creation, member management, and `AuditEvent`. |
| **O. Integrations** | Categorized Marketplace & Connector State | **Partial** | Expand `IntegrationsPage.jsx` with categories, capabilities, sync status, and honest Demo vs Live OAuth configuration states. |
| **P. Settings & Admin** | Profile, Security, AI Prefs, API Keys, Audit | **Partial** | Expand `WorkspaceSettingsPage.jsx` into tabbed Settings & Administration center with `UserPreference`, `AuditEvent`, and data export. |
