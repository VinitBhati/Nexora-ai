# NEXORA AI — DATABASE CHANGE PLAN

## Strategy
- Preserve all 15 existing tables and their data without destructive drops.
- Extend existing models with backward-compatible nullable/defaulted columns.
- Add new models for missing SaaS modules, all scoped by `workspace_id` (indexed).
- Provide an idempotent `ensure_schema_updates()` helper in `app/services/migration_service.py` that runs `db.create_all()` and safely issues `ALTER TABLE ... ADD COLUMN` for any new columns on existing tables (supporting both SQLite and MySQL).

---

## 1. Extensions to Existing Tables

| Table | New Columns | Purpose |
|---|---|---|
| `workspaces` | `industry VARCHAR(80)`, `timezone VARCHAR(60)`, `brand_color VARCHAR(20)`, `logo_url VARCHAR(500)`, `plan VARCHAR(30) DEFAULT 'growth'` | Workspace branding, preferences, subscription tier. |
| `campaigns` | `objective VARCHAR(80)`, `target_audience VARCHAR(255)`, `budget FLOAT DEFAULT 0`, `owner_id INTEGER` | Full campaign management & ROI tracking. |
| `posts` | `category VARCHAR(60)`, `tags JSON`, `approval_status VARCHAR(30) DEFAULT 'approved'`, `version INTEGER DEFAULT 1`, `error_message TEXT` | Content categories, approval workflow, versioning, failure tracking. |
| `contacts` | `company_id INTEGER`, `tags JSON`, `custom_fields JSON`, `communication_pref VARCHAR(30) DEFAULT 'email'`, `churn_risk VARCHAR(20) DEFAULT 'low'` | Company linking, tags, custom fields, Customer 360 intelligence. |
| `leads` | `campaign_id INTEGER`, `company_id INTEGER`, `source VARCHAR(40)`, `probability INTEGER DEFAULT 25`, `notes TEXT` | Campaign attribution, deal forecasting, company linking. |

---

## 2. New Tables

1. **`companies`**: `id`, `workspace_id`, `name`, `domain`, `industry`, `size`, `phone`, `website`, `owner_id`, `notes`, `created_at`, `updated_at`
2. **`tasks`**: `id`, `workspace_id`, `title`, `description`, `status` (`todo`, `in_progress`, `review`, `done`), `priority` (`low`, `medium`, `high`, `urgent`), `due_date`, `assigned_to`, `created_by`, `contact_id`, `lead_id`, `campaign_id`, `ticket_id`, `created_at`, `updated_at`
3. **`conversations`**: `id`, `workspace_id`, `contact_id`, `social_account_id`, `platform`, `subject`, `status` (`open`, `pending`, `resolved`, `closed`), `priority` (`low`, `normal`, `high`, `urgent`), `assigned_to`, `unread_count`, `tags JSON`, `sentiment_label`, `last_message_at`, `created_at`
4. **`messages`**: `id`, `workspace_id`, `conversation_id`, `sender_type` (`customer`, `agent`, `system`), `sender_id`, `sender_name`, `body`, `is_internal_note BOOLEAN`, `sentiment_label`, `created_at`
5. **`support_tickets`**: `id`, `workspace_id`, `ticket_code`, `contact_id`, `subject`, `description`, `category`, `priority` (`low`, `medium`, `high`, `urgent`), `status` (`open`, `in_progress`, `waiting`, `resolved`, `closed`), `assigned_to`, `sla_due_at`, `resolution_notes`, `ai_summary`, `sentiment_label`, `created_at`, `updated_at`
6. **`ticket_comments`**: `id`, `workspace_id`, `ticket_id`, `author_id`, `author_name`, `body`, `is_internal BOOLEAN`, `created_at`
7. **`email_templates`**: `id`, `workspace_id`, `name`, `subject`, `body_html`, `category`, `created_by`, `created_at`
8. **`email_logs`**: `id`, `workspace_id`, `contact_id`, `template_id`, `to_email`, `subject`, `body_preview`, `status` (`sent`, `logged_dev`, `failed`), `sent_by`, `created_at`
9. **`automation_workflows`**: `id`, `workspace_id`, `name`, `description`, `trigger_type`, `condition_config JSON`, `actions_config JSON`, `is_active BOOLEAN`, `run_count INTEGER`, `last_run_at`, `created_by`, `created_at`
10. **`workflow_executions`**: `id`, `workspace_id`, `workflow_id`, `status` (`success`, `failed`, `skipped`), `trigger_payload JSON`, `result_summary TEXT`, `error_message TEXT`, `executed_at`
11. **`forms`**: `id`, `workspace_id`, `name`, `slug` (unique), `description`, `fields JSON`, `is_active BOOLEAN`, `submission_count INTEGER`, `created_by`, `created_at`
12. **`form_submissions`**: `id`, `workspace_id`, `form_id`, `contact_id`, `data JSON`, `created_at`
13. **`media_assets`**: `id`, `workspace_id`, `filename`, `original_name`, `mime_type`, `size_bytes`, `folder`, `tags JSON`, `url`, `uploaded_by`, `created_at`
14. **`notifications`**: `id`, `workspace_id`, `user_id`, `title`, `message`, `type`, `link`, `is_read BOOLEAN`, `created_at`
15. **`reports`**: `id`, `workspace_id`, `name`, `module`, `config JSON`, `created_by`, `created_at`
16. **`user_preferences`**: `id`, `user_id` (unique), `theme` (`dark`, `light`, `system`), `dashboard_layout JSON`, `ai_tone`, `notifications_enabled BOOLEAN`
17. **`audit_events`**: `id`, `workspace_id`, `user_id`, `action`, `entity_type`, `entity_id`, `details JSON`, `created_at`
