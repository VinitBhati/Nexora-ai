# 03. Nexora AI — MVP Screen Guide & Testing Checklist

Use this guide to run **Nexora AI** locally, understand what each screen displays, and test every MVP feature end-to-end.

---

## 1. Starting the App Locally

Open two terminals in `C:\Users\Bhagirath Bhati\OneDrive\Desktop\Master`:

**Terminal 1 — Backend (Flask API on `http://127.0.0.1:5000`):**
```cmd
cd backend
.\.venv\Scripts\python.exe run.py
```

**Terminal 2 — Frontend (React + Vite on `http://localhost:5173`):**
```cmd
cd frontend
npm.cmd run dev
```

Open **`http://localhost:5173`** in your browser.

---

## 2. Screen-by-Screen Guide & How to Test

### Screen 1: Sign In / Create Account (`/login`)
- **What it shows:**
  - **Sign In** and **Create Account** tabs.
  - Demo credentials: listed at the bottom of `backend/requirements.txt` (seeded automatically with 3 social accounts, 3 posts, 3 contacts, 3 leads, and 14 days of analytics).
- **How to test:**
  1. Type a demo login and click **Sign In** -> redirects to `/dashboard`.
  2. *(Optional)* Sign out (top-right icon), switch to **Create Account**, create a new user + workspace -> you will see the **Email Verification banner** at the top; click **Verify now (Dev)** to mark the email verified.

---

### Screen 2: Overview (`/dashboard`)
- **What it shows:**
  - **4 KPI Cards:** `Scheduled Posts`, `Total Engagements`, `Active Leads`, and `Pipeline Value`.
  - **Impressions & Engagement Trend:** 14-day area chart across connected channels.
  - **Upcoming Scheduled Posts:** Next scheduled posts with channel tags (`IG`, `FB`, etc.) and an `AI` badge on AI-assisted posts.
  - **Recent Social → CRM Signals:** Latest comments/DMs linked to CRM contacts and their current `lead_score`.
- **How to test:**
  - Verify the seeded numbers load (`2` scheduled posts, `3` active/won leads, `$6,000` open pipeline value).
  - After publishing a post or logging a contact interaction (below), return to **Overview** and refresh to see the KPIs and signals update.

---

### Screen 3: Content Studio (`/studio`)
- **What it shows:**
  - **Left Pane (Composer):** Target Account toggles (`@acmestudio.ai`, `acme-growth-studio`, `AcmeGrowthStudio`), Post Title, Post Copy, Hashtag chips, schedule date/time picker, and **Save Draft / Schedule / Publish Now** buttons.
  - **Right Pane (AI Content Generator):** Topic/Brief input, Tone selector (`Professional`, `Casual`, `Bold`, `Educational`), Platform selector (`LinkedIn`, `Instagram`, `Facebook`).
- **How to test:**
  1. On the right, enter a brief (e.g. `"Announcing our winter product release"`) and click **Generate Draft & Hashtags**.
  2. Notice the left editor fills with generated copy, hashtags appear, and an **AI Generated** badge + Indigo border highlights the AI-assisted copy.
  3. Select one or more Target Accounts and click **Publish Now** (or pick a future date/time and click **Schedule**).

---

### Screen 4: Content Calendar (`/calendar`)
- **What it shows:**
  - Filter tabs: `all`, `scheduled`, `published`, `draft`.
  - List of all posts with status badges, `AI` badge (when AI-generated), scheduled/published timestamps, and target channels.
- **How to test:**
  1. Filter by **scheduled** to see upcoming posts.
  2. Click **Publish Now** on a scheduled or draft post -> its status immediately changes to `published` and it moves to the **published** tab.

---

### Screen 5: CRM Pipeline (`/crm/pipeline`)
- **What it shows:**
  - 5-column Kanban board: `New`, `Contacted`, `Qualified`, `Proposal`, `Won`.
  - Each deal card shows the deal title, linked contact name, `lead_score`, and `estimated_value`.
- **How to test:**
  - Use the stage dropdown on any lead card (e.g., move `Velox Labs — 6 Seat Team` from `Qualified` to `Proposal` or `Won`).
  - Moving a deal to **Won** marks the lead status as `won` and updates Overview's `Active Leads` / `Pipeline Value`.

---

### Screen 6: Unified Contacts (`/crm/contacts`)
- **What it shows:**
  - **Left Pane:** Searchable contact directory showing company, linked social handles, `lead_score`, and `lifecycle_stage`.
  - **Right Pane (Unified Contact Drawer):** Selected contact's details, all linked `social_profiles` (e.g., Arjun Mehta has both LinkedIn `/in/arjunmehta` and Instagram `@arjun_k`), and chronological `interactions` with sentiment labels (`positive`, `neutral`, `negative`).
- **How to test:**
  1. Click **Arjun Mehta** -> inspect both LinkedIn and Instagram profiles and his past comments/DMs in one timeline.
  2. In the **"Simulate/log inbound comment or DM..."** box, type `"Love this! Interested in pricing"` and click **Log** -> watch his `lead_score` increase automatically and the new interaction appear with `positive` sentiment.
  3. Click **Generate Smart Reply** under any interaction to see an AI reply suggestion.
  4. Click **+ Add Contact** at the top right to create a new contact with a social handle.

---

### Screen 7: Analytics (`/analytics`)
- **What it shows:**
  - **Social-to-Lead Conversion Funnel** bar chart (`Interactions` → `Contacts` → `Active Leads` → `Won`).
  - **Daily New Leads** bar chart over the last 14 days.
- **How to test:**
  - Log a new contact or interaction in `/crm/contacts`, then check `/analytics` to confirm the funnel counts update.

---

### Screen 8: Social Integrations (`/settings/integrations`)
- **What it shows:**
  - Connected social accounts (`instagram`, `linkedin`, `facebook`) labeled `Demo / Mock`.
  - Form to connect additional demo accounts.
- **How to test:**
  1. Select a platform, enter a handle (e.g. `@nexora_test`), and click **Connect Demo Account** -> it appears immediately and becomes selectable in **Content Studio**.
  2. Click the unplug icon on an account to disconnect it.

---

### Screen 9: Workspace & Members (`/settings/workspace`)
- **What it shows:**
  - **Active Members** list with roles (`owner`, `admin`, `editor`, `viewer`).
  - **Send Invite** form and **Pending Invitations** list.
- **How to test:**
  - Enter a teammate email, pick a role (`editor` or `viewer`), and click **Send Invite** -> the invitation appears under **Pending Invitations**. Without a mail server, copy the `/accept-invite?token=...` link from the backend terminal and open it in a private window.
  - With `DEMO_PASSWORD_RESET=1` in `backend/.env`, **Forgot password?** shows email, new password and repeat password (demo only). Without it, open the `/reset-password?token=...` link from the backend terminal.

---

## 3. Automated Backend Test Check

Run the automated API test suite anytime from `backend/`:
```cmd
.\.venv\Scripts\python.exe -m pytest -v
```
Expected result: `2 passed` (`test_health` and `test_full_mvp_flow`).
