# 01. Database Design & ER Diagram (Phase 3)

**Status:** DRAFT — Phase 3 of the Development Roadmap.  
**Database Engine:** MySQL 8.x (via SQLAlchemy ORM) + Redis (scheduled job queue & dashboard cache).

---

## 1. Core Design Principle: Unified Social + CRM Identity

To fulfill the core opportunity in [00-master-plan-ai-platform.md](file:///c:/Users/Bhagirath%20Bhati/OneDrive/Desktop/Master/00-master-plan-ai-platform.md) without breaking on anonymous/unmatched social users:

1. Every social user who comments, messages, or engages gets a **`social_profiles`** row (`platform` + `platform_user_id`).
2. **`contacts`** holds the canonical CRM person (name, email, phone, company, lifecycle stage, lead score).
3. **`social_profiles.contact_id`** links one or more social handles (e.g., Instagram + LinkedIn) to **one** CRM `contact` (auto-created as a stub contact on first meaningful interaction, or merged later).
4. **`interactions`** logs every inbound/outbound touchpoint (comment, DM, mention, email) tied to both `post_targets` (content) and `contacts` (CRM), giving AI lead scoring and sentiment analysis a single continuous data flow.

---

## 2. Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    users ||--o{ workspaces : owns
    users ||--o{ workspace_members : belongs_to
    workspaces ||--o{ workspace_members : has
    workspaces ||--o{ social_accounts : connects
    workspaces ||--o{ posts : contains
    workspaces ||--o{ campaigns : runs
    workspaces ||--o{ contacts : manages
    workspaces ||--o{ pipeline_stages : defines
    workspaces ||--o{ leads : tracks
    workspaces ||--o{ ai_generations : logs

    campaigns ||--o{ posts : groups
    posts ||--o{ post_targets : publishes_to
    social_accounts ||--o{ post_targets : receives

    contacts ||--o{ social_profiles : has_handles
    contacts ||--o{ leads : converts_to
    contacts ||--o{ interactions : participates_in
    pipeline_stages ||--o{ leads : categorizes

    social_accounts ||--o{ interactions : captures
    social_profiles ||--o{ interactions : triggers
    post_targets ||--o{ interactions : generates
```

---

## 3. Table Specifications

### A. Auth & Multi-Tenant Workspaces (MVP)

| Table | Key Columns | Notes |
|---|---|---|
| `users` | `id` (PK), `name`, `email` (UNIQUE), `password_hash` (bcrypt), `email_verified` (BOOL, default FALSE), `email_verified_at` (NULLABLE), `is_active`, `created_at`, `updated_at` | Global user identity |
| `workspaces` | `id` (PK), `name`, `slug` (UNIQUE), `owner_id` (FK -> `users.id`), `created_at`, `updated_at` | Tenant boundary for all data |
| `workspace_members` | `id` (PK), `workspace_id` (FK), `user_id` (FK), `role` (`owner`, `admin`, `editor`, `viewer`), `joined_at` | Unique `(workspace_id, user_id)` |
| `workspace_invitations` | `id` (PK), `workspace_id` (FK), `email`, `role` (`admin`, `editor`, `viewer`), `token_hash`, `invited_by` (FK -> `users.id`), `status` (`pending`, `accepted`, `expired`, `revoked`), `expires_at`, `created_at` | Powers invite emails, acceptance flow, and notifications |

---

### B. Social Accounts & Content Publishing (MVP + Advanced)

| Table | Key Columns | Notes |
|---|---|---|
| `social_accounts` | `id` (PK), `workspace_id` (FK), `platform` (`instagram`, `facebook`, `linkedin`), `platform_account_id`, `account_name`, `account_handle`, `access_token_enc`, `refresh_token_enc`, `token_expires_at`, `is_mock` (BOOL), `status` (`connected`, `expired`, `disconnected`), `created_at` | `is_mock` supports demo/sandbox mode cleanly |
| `campaigns` | `id` (PK), `workspace_id` (FK), `name`, `description`, `start_date`, `end_date`, `status` (`draft`, `active`, `completed`), `created_by` (FK -> `users.id`), `created_at` | Optional in MVP; full UI in Advanced |
| `posts` | `id` (PK), `workspace_id` (FK), `created_by` (FK -> `users.id`), `campaign_id` (FK NULLABLE), `title`, `body` (TEXT), `media_urls` (JSON), `hashtags` (JSON), `ai_generated` (BOOL), `status` (`draft`, `pending_approval`, `scheduled`, `publishing`, `published`, `failed`), `scheduled_at`, `published_at`, `created_at`, `updated_at` | `ai_generated` supports UI badge/accent distinction |
| `post_targets` | `id` (PK), `post_id` (FK), `social_account_id` (FK), `platform_post_id` (NULLABLE), `status` (`pending`, `published`, `failed`), `error_message` (TEXT NULLABLE), `published_at`, `metrics_snapshot` (JSON) | Enables one post to target multiple platforms independently |

---

### C. Unified CRM & Social Interactions (MVP + Advanced)

| Table | Key Columns | Notes |
|---|---|---|
| `contacts` | `id` (PK), `workspace_id` (FK), `full_name`, `email` (NULLABLE), `phone` (NULLABLE), `company` (NULLABLE), `source` (`manual`, `instagram`, `facebook`, `linkedin`, `email`, `import`), `lifecycle_stage` (`subscriber`, `lead`, `qualified`, `customer`, `churned`), `lead_score` (INT, default 0), `sentiment_avg` (FLOAT NULLABLE), `assigned_to` (FK -> `users.id` NULLABLE), `notes` (TEXT), `created_at`, `updated_at` | Index `(workspace_id, email)` and `(workspace_id, lead_score)` |
| `social_profiles` | `id` (PK), `workspace_id` (FK), `contact_id` (FK -> `contacts.id` NULLABLE), `platform` (`instagram`, `facebook`, `linkedin`), `platform_user_id`, `handle`, `display_name`, `avatar_url`, `created_at` | Unique `(workspace_id, platform, platform_user_id)` |
| `interactions` | `id` (PK), `workspace_id` (FK), `social_account_id` (FK NULLABLE), `social_profile_id` (FK NULLABLE), `contact_id` (FK NULLABLE), `post_target_id` (FK NULLABLE), `type` (`comment`, `dm`, `mention`, `like`, `share`, `email`), `direction` (`inbound`, `outbound`), `content` (TEXT), `sentiment_label` (`positive`, `neutral`, `negative` NULLABLE), `sentiment_score` (FLOAT NULLABLE), `platform_interaction_id` (NULLABLE), `occurred_at`, `created_at` | Unified activity stream for Inbox, Sentiment, and Lead Scoring |
| `pipeline_stages` | `id` (PK), `workspace_id` (FK), `name`, `position` (INT), `color` (VARCHAR(20)) | Default stages seeded per workspace (e.g., New, Contacted, Qualified, Proposal, Won) |
| `leads` | `id` (PK), `workspace_id` (FK), `contact_id` (FK), `stage_id` (FK -> `pipeline_stages.id`), `title`, `estimated_value` (DECIMAL(12,2) NULLABLE), `status` (`open`, `won`, `lost`), `assigned_to` (FK -> `users.id` NULLABLE), `expected_close_date` (DATE NULLABLE), `created_at`, `updated_at` | Powers CRM Kanban pipeline |

---

### D. AI Audit & Analytics Aggregates

| Table | Key Columns | Notes |
|---|---|---|
| `ai_generations` | `id` (PK), `workspace_id` (FK), `user_id` (FK), `feature_type` (`content_gen`, `optimizer`, `hashtag`, `smart_reply`), `prompt` (TEXT), `output_text` (TEXT), `provider` (VARCHAR(50)), `model` (VARCHAR(100)), `tokens_used` (INT NULLABLE), `accepted` (BOOL), `created_at` | Tracks AI usage, rate limits, and acceptance rate |
| `analytics_daily` | `id` (PK), `workspace_id` (FK), `social_account_id` (FK NULLABLE), `metric_date` (DATE), `impressions` (INT), `engagements` (INT), `new_leads` (INT), `conversions` (INT), `sentiment_avg` (FLOAT NULLABLE) | Pre-aggregated daily metrics; cached in Redis for fast dashboard loads |

---

## 4. Key Indexes & Integrity Rules

- **Tenant isolation:** Every domain table includes `workspace_id` with a composite index leading with `workspace_id` (e.g., `(workspace_id, status, scheduled_at)` on `posts` for the scheduler worker).
- **Idempotency for social webhooks/sync:** Unique constraint on `(social_account_id, platform_interaction_id)` in `interactions` (where non-null) prevents duplicate comment/DM ingestion.
- **Token security:** `access_token_enc` and `refresh_token_enc` in `social_accounts` are encrypted at rest (Fernet/AES using app secret from env vars), never stored in plaintext.
- **Redis responsibilities (non-persistent/ephemeral):**
  1. Scheduled post job queue (`post_targets` due at `scheduled_at`).
  2. Dashboard aggregate cache (`analytics:workspace:{id}:summary`, TTL 5–15 min).
  3. Per-user/workspace rate-limit counters for AI endpoints.

---

## 5. Next Phase

- **Phase 4:** UI/UX planning and dashboard wireframes (Dashboard, Content Studio + Calendar, CRM Pipeline + Unified Contact View, Analytics).
