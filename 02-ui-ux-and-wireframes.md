# 02. UI/UX Planning & Dashboard Design — Nexora AI (Phase 4)

**Status:** DRAFT — Phase 4 of the Development Roadmap.  
**Reference:** Follows the branding direction in [00-master-plan-ai-platform.md](file:///c:/Users/Bhagirath%20Bhati/OneDrive/Desktop/Master/00-master-plan-ai-platform.md) and maps directly to the schema in [01-database-design-and-er.md](file:///c:/Users/Bhagirath%20Bhati/OneDrive/Desktop/Master/01-database-design-and-er.md).

---

## 1. Visual System & Branding Tokens

- **Aesthetic:** Dark-mode-first (Linear / Stripe / Notion inspiration). High-craft, low-noise surfaces where data density and charts carry the visual weight—no heavy gradients or decorative blur.
- **Color Palette (Suggested Tokens):**
  - **Background / Canvas:** `#0B0D10` (main canvas), `#11141A` (sidebar & elevated panels), `#161A22` (cards & inputs).
  - **Borders:** `1px solid #232834` (subtle hairline dividers).
  - **Text:** `#F3F4F6` (primary), `#9CA3AF` (secondary), `#6B7280` (muted/timestamps).
  - **Single Primary Accent (used sparingly):** `#6366F1` (Indigo) — reserved strictly for primary CTAs (`Publish`, `Save`, `New Post`) and **AI-generated indicators** (e.g., `AI Generated` pill, AI suggestion border/sparkle icon) so users can instantly distinguish AI-authored content from human-authored content.
  - **Semantic Status Colors (muted):** Success `#10B981`, Warning `#F59E0B`, Error `#EF4444`.
- **Typography:** `Inter` (UI) + `JetBrains Mono` (metrics, IDs, timestamps, API/handle slugs).

---

## 2. Global App Shell & Navigation

```
+-------------------------------------------------------------------+
| [Nexora AI]  Workspace: Acme Studio v      [+ New Post]  [Avatar] |
+-------------------+-----------------------------------------------+
|                   |                                               |
|  Overview         |                                               |
|  Content Studio   |            Active View Canvas                 |
|  Calendar         |            (max-width, generous               |
|  CRM              |             padding & whitespace)             |
|    - Pipeline     |                                               |
|    - Contacts     |                                               |
|  Analytics        |                                               |
|                   |                                               |
|  ---              |                                               |
|  Integrations     |                                               |
|  Workspace        |                                               |
+-------------------+-----------------------------------------------+
```

- **Role-based visibility (`workspace_members.role`):**
  - `viewer`: read-only across Overview, Calendar, CRM, Analytics (no Create/Edit/Invite actions).
  - `editor`: can create/schedule posts, use AI Studio, manage CRM contacts/leads.
  - `admin` / `owner`: full access including Integrations and Workspace member invitations.

---

## 3. Auth & Onboarding Flows (MVP)

1. **Register / Login:** Clean centered card on `#0B0D10`. Registration triggers a verification email (`users.email_verified = false` until confirmed; unverified users see a dismissible top banner with "Resend verification").
2. **Password Reset:** Email link -> token validation -> new password form.
3. **Workspace Invitation Flow:**
   - Admin enters email + role (`admin` / `editor` / `viewer`) -> creates `workspace_invitations` row and sends email.
   - Recipient clicks invite link -> if logged in, one-click **Accept Invitation** (adds `workspace_members` row + notifies inviter); if new user, registers and auto-joins workspace.

---

## 4. Core Screen Wireframes

### A. Overview Dashboard (`/dashboard`)

```
+-----------------------------------------------------------------------+
| Overview                                        Last 30 days v        |
+----------------+----------------+----------------+--------------------+
| Scheduled Posts| Engagements    | Active Leads   | Pipeline Value     |
| 14             | 4,820 (+12%)   | 38 (+5)        | $24,500            |
+----------------+----------------+----------------+--------------------+
| Engagement & Lead Trend (Dual-series Line/Area Chart - Recharts)      |
| [Impressions / Engagements / New Leads over time]                     |
+-----------------------------------+-----------------------------------+
| Upcoming Scheduled Posts          | Recent Social -> CRM Signals      |
| - [IG] Product Launch (14:00)     | - @arjun_k commented -> Lead +15  |
| - [LI] Case Study Draft (Tom.)    | - @priya_m DM'd -> New Contact    |
+-----------------------------------+-----------------------------------+
```

- **Data sources:** `analytics_daily` (cached in Redis), `posts` (`status = 'scheduled'`), `interactions` joined with `contacts`.

---

### B. Content Studio & Calendar (`/studio`, `/calendar`)

**Content Studio (Split-Pane Composer):**

```
+-----------------------------------+-----------------------------------+
| Composer                          | Live Preview & AI Assistant       |
| Targets: [x] IG  [x] LI  [ ] FB   | [Tabs: Preview | AI Assistant]    |
|-----------------------------------|-----------------------------------|
| Title: Q4 Launch Teaser           | --- AI Content Generator ---      |
| Body:                             | Prompt: "Announce v2 beta for..." |
| +-------------------------------+ | Tone: [Professional v]            |
| | [AI] Excited to share...      | | [ Generate Draft ] (Accent CTA)   |
| |                               | |                                   |
| +-------------------------------+ | Suggested Hashtags:               |
| Media: [Dropzone -> Cloudinary]   | #SaaS #AIMarketing #ProductLaunch |
| Schedule: [Date] [Time]           | [ Insert into Post ]              |
|                                   |                                   |
| [Save Draft]  [Schedule Post]     | (Subtle Indigo badge: AI Assisted)|
+-----------------------------------+-----------------------------------+
```

- **Calendar View (`/calendar`):** Month / Week toggle showing `posts` color-coded by `status` (`draft`, `scheduled`, `published`, `failed`). Clicking a slot opens the Composer pre-filled with that date/time.

---

### C. CRM: Pipeline & Unified Contact Drawer (`/crm`)

**1. Pipeline Kanban (`/crm/pipeline`):**
- Columns driven by `pipeline_stages` (`New`, `Contacted`, `Qualified`, `Proposal`, `Won`).
- Cards show `leads.title`, `contacts.full_name`, `estimated_value`, `lead_score` badge, and linked social platform icons (`IG`, `LI`, `FB`).

**2. Contact Directory + Unified Contact Drawer (`/crm/contacts`):**

```
+-----------------------------------+-----------------------------------+
| Contacts Table                    | Contact Drawer: Arjun Mehta       |
| [Search]  [Filter: Stage / Score] | Stage: [Qualified v]  Score: 82   |
|-----------------------------------|-----------------------------------|
| Name        | Source | Score      | Linked Profiles:                  |
| Arjun Mehta | IG, LI | 82         |  - Instagram: @arjun_k            |
| Priya Nair  | LI     | 64         |  - LinkedIn: /in/arjunmehta       |
| ...                               |-----------------------------------|
|                                   | Unified Interaction Timeline:     |
|                                   | - [LI Comment] "Pricing?" (+pos)  |
|                                   | - [IG DM] "Sent deck" (neutral)   |
+-----------------------------------+-----------------------------------+
```

- **Key differentiator in UI:** One drawer shows **both** CRM fields (`lifecycle_stage`, `leads`, `notes`) and every social `interaction` across platforms in one chronological feed.

---

### D. Analytics (`/analytics`)

- **Controls:** Date range picker + Social Account filter (`All Accounts` or specific IG/FB/LI account).
- **Charts (Recharts):**
  1. Impressions & Engagement Rate by platform.
  2. Social-to-Lead Funnel (`Interactions` -> `Contacts` -> `Leads` -> `Won`).
  3. Top Performing Posts table (sorted by engagements & leads attributed).

---

### E. Settings: Integrations & Workspace (`/settings`)

- **Social Accounts (`/settings/integrations`):**
  - Lists connected `social_accounts` with platform badge, handle, status (`connected` / `expired`), and mode pill (**`Demo / Mock`** vs **`Live OAuth`**).
  - Includes a one-click **"Connect Demo Account"** button for instant testing/presentation alongside real Meta/LinkedIn OAuth buttons.
- **Workspace & Members (`/settings/workspace`):**
  - Active members list (`workspace_members`) with role selector (`admin`, `editor`, `viewer`).
  - Pending invitations table (`workspace_invitations`) with **Resend** / **Revoke** actions.

---

## 5. Next Step

- **Review & Sign-off:** Confirm you are happy with this Phase 4 UI/UX plan and the MVP scope across [00-master-plan-ai-platform.md](file:///c:/Users/Bhagirath%20Bhati/OneDrive/Desktop/Master/00-master-plan-ai-platform.md), [01-database-design-and-er.md](file:///c:/Users/Bhagirath%20Bhati/OneDrive/Desktop/Master/01-database-design-and-er.md), and [02-ui-ux-and-wireframes.md](file:///c:/Users/Bhagirath%20Bhati/OneDrive/Desktop/Master/02-ui-ux-and-wireframes.md).
- Once you sign off on the MVP scope, we can move to **Phase 5 (Frontend development)** and **Phase 6 (Backend development)**.
