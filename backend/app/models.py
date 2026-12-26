"""SQLAlchemy ORM models for Nexora AI Unified Business Platform."""
from datetime import datetime, timezone
from app.extensions import db


def utcnow():
    """Return timezone-aware UTC now."""
    return datetime.now(timezone.utc)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    email_verified = db.Column(db.Boolean, default=False, nullable=False)
    email_verified_at = db.Column(db.DateTime(timezone=True), nullable=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class Workspace(db.Model):
    __tablename__ = "workspaces"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    slug = db.Column(db.String(120), unique=True, nullable=False, index=True)
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    industry = db.Column(db.String(80), nullable=True)
    timezone = db.Column(db.String(60), default="UTC", nullable=True)
    brand_color = db.Column(db.String(20), default="#6366F1", nullable=True)
    logo_url = db.Column(db.String(500), nullable=True)
    plan = db.Column(db.String(30), default="growth", nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class WorkspaceMember(db.Model):
    __tablename__ = "workspace_members"
    __table_args__ = (db.UniqueConstraint("workspace_id", "user_id", name="uq_workspace_user"),)

    id = db.Column(db.Integer, primary_key=True)
    workspace_id = db.Column(db.Integer, db.ForeignKey("workspaces.id"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    role = db.Column(db.String(30), nullable=False, default="editor")
    joined_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    user = db.relationship("User", backref="memberships")


class WorkspaceInvitation(db.Model):
    __tablename__ = "workspace_invitations"

    id = db.Column(db.Integer, primary_key=True)
    workspace_id = db.Column(db.Integer, db.ForeignKey("workspaces.id"), nullable=False, index=True)
    email = db.Column(db.String(255), nullable=False, index=True)
    role = db.Column(db.String(30), nullable=False, default="editor")
    token_hash = db.Column(db.String(255), nullable=False, unique=True)
    invited_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="pending")
    expires_at = db.Column(db.DateTime(timezone=True), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


class SocialAccount(db.Model):
    __tablename__ = "social_accounts"

    id = db.Column(db.Integer, primary_key=True)
    workspace_id = db.Column(db.Integer, db.ForeignKey("workspaces.id"), nullable=False, index=True)
    platform = db.Column(db.String(30), nullable=False)  # instagram, facebook, linkedin, x
    platform_account_id = db.Column(db.String(120), nullable=False)
    account_name = db.Column(db.String(120), nullable=False)
    account_handle = db.Column(db.String(120), nullable=False)
    access_token_enc = db.Column(db.Text, nullable=True)
    refresh_token_enc = db.Column(db.Text, nullable=True)
    token_expires_at = db.Column(db.DateTime(timezone=True), nullable=True)
    is_mock = db.Column(db.Boolean, default=True, nullable=False)
    status = db.Column(db.String(20), default="connected", nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


class Campaign(db.Model):
    __tablename__ = "campaigns"

    id = db.Column(db.Integer, primary_key=True)
    workspace_id = db.Column(db.Integer, db.ForeignKey("workspaces.id"), nullable=False, index=True)
    name = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, nullable=True)
    objective = db.Column(db.String(80), default="lead_generation", nullable=True)
    target_audience = db.Column(db.String(255), nullable=True)
    budget = db.Column(db.Float, default=0.0, nullable=True)
    start_date = db.Column(db.Date, nullable=True)
    end_date = db.Column(db.Date, nullable=True)
    status = db.Column(db.String(20), default="draft", nullable=False)
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


class Post(db.Model):
    __tablename__ = "posts"
    __table_args__ = (db.Index("ix_posts_ws_status_sched", "workspace_id", "status", "scheduled_at"),)

    id = db.Column(db.Integer, primary_key=True)
    workspace_id = db.Column(db.Integer, db.ForeignKey("workspaces.id"), nullable=False, index=True)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    assigned_to = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True, index=True)
    campaign_id = db.Column(db.Integer, db.ForeignKey("campaigns.id"), nullable=True)
    title = db.Column(db.String(200), nullable=False)
    body = db.Column(db.Text, nullable=False)
    media_urls = db.Column(db.JSON, default=list, nullable=False)
    hashtags = db.Column(db.JSON, default=list, nullable=False)
    category = db.Column(db.String(60), nullable=True)
    tags = db.Column(db.JSON, default=list, nullable=True)
    approval_status = db.Column(db.String(30), default="approved", nullable=True)  # pending_review, approved, changes_requested
    version = db.Column(db.Integer, default=1, nullable=True)
    error_message = db.Column(db.Text, nullable=True)
    ai_generated = db.Column(db.Boolean, default=False, nullable=False)
    ai_prompt = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(30), default="draft", nullable=False)  # draft, scheduled, published, failed
    scheduled_at = db.Column(db.DateTime(timezone=True), nullable=True)
    published_at = db.Column(db.DateTime(timezone=True), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    targets = db.relationship("PostTarget", backref="post", cascade="all, delete-orphan")


class PostTarget(db.Model):
    __tablename__ = "post_targets"

    id = db.Column(db.Integer, primary_key=True)
    post_id = db.Column(db.Integer, db.ForeignKey("posts.id"), nullable=False, index=True)
    social_account_id = db.Column(db.Integer, db.ForeignKey("social_accounts.id"), nullable=False)
    platform_post_id = db.Column(db.String(160), nullable=True)
    status = db.Column(db.String(20), default="pending", nullable=False)
    error_message = db.Column(db.Text, nullable=True)
    published_at = db.Column(db.DateTime(timezone=True), nullable=True)
    metrics_snapshot = db.Column(db.JSON, default=dict, nullable=False)

    social_account = db.relationship("SocialAccount")


class Company(db.Model):
    __tablename__ = "companies"

    id = db.Column(db.Integer, primary_key=True)
    workspace_id = db.Column(db.Integer, db.ForeignKey("workspaces.id"), nullable=False, index=True)
    name = db.Column(db.String(180), nullable=False)
    domain = db.Column(db.String(180), nullable=True)
    industry = db.Column(db.String(100), nullable=True)
    size = db.Column(db.String(40), nullable=True)  # 1-10, 11-50, 51-200, 200+
    phone = db.Column(db.String(40), nullable=True)
    website = db.Column(db.String(255), nullable=True)
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class Contact(db.Model):
    __tablename__ = "contacts"
    __table_args__ = (
        db.Index("ix_contacts_ws_email", "workspace_id", "email"),
        db.Index("ix_contacts_ws_score", "workspace_id", "lead_score"),
    )

    id = db.Column(db.Integer, primary_key=True)
    workspace_id = db.Column(db.Integer, db.ForeignKey("workspaces.id"), nullable=False, index=True)
    company_id = db.Column(db.Integer, db.ForeignKey("companies.id"), nullable=True)
    full_name = db.Column(db.String(160), nullable=False)
    email = db.Column(db.String(255), nullable=True)
    phone = db.Column(db.String(40), nullable=True)
    company = db.Column(db.String(160), nullable=True)
    source = db.Column(db.String(30), default="manual", nullable=False)
    lifecycle_stage = db.Column(db.String(30), default="lead", nullable=False)
    lead_score = db.Column(db.Integer, default=0, nullable=False)
    sentiment_avg = db.Column(db.Float, nullable=True)
    assigned_to = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    tags = db.Column(db.JSON, default=list, nullable=True)
    custom_fields = db.Column(db.JSON, default=dict, nullable=True)
    communication_pref = db.Column(db.String(30), default="email", nullable=True)
    churn_risk = db.Column(db.String(20), default="low", nullable=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    social_profiles = db.relationship("SocialProfile", backref="contact", cascade="all, delete-orphan")
    interactions = db.relationship("Interaction", backref="contact", order_by="Interaction.occurred_at.desc()")


class SocialProfile(db.Model):
    __tablename__ = "social_profiles"
    __table_args__ = (
        db.UniqueConstraint("workspace_id", "platform", "platform_user_id", name="uq_ws_platform_user"),
    )

    id = db.Column(db.Integer, primary_key=True)
    workspace_id = db.Column(db.Integer, db.ForeignKey("workspaces.id"), nullable=False, index=True)
    contact_id = db.Column(db.Integer, db.ForeignKey("contacts.id"), nullable=True, index=True)
    platform = db.Column(db.String(30), nullable=False)
    platform_user_id = db.Column(db.String(120), nullable=False)
    handle = db.Column(db.String(120), nullable=False)
    display_name = db.Column(db.String(160), nullable=True)
    avatar_url = db.Column(db.String(500), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


class Interaction(db.Model):
    __tablename__ = "interactions"
    __table_args__ = (
        db.UniqueConstraint("social_account_id", "platform_interaction_id", name="uq_account_interaction"),
    )

    id = db.Column(db.Integer, primary_key=True)
    workspace_id = db.Column(db.Integer, db.ForeignKey("workspaces.id"), nullable=False, index=True)
    social_account_id = db.Column(db.Integer, db.ForeignKey("social_accounts.id"), nullable=True)
    social_profile_id = db.Column(db.Integer, db.ForeignKey("social_profiles.id"), nullable=True)
    contact_id = db.Column(db.Integer, db.ForeignKey("contacts.id"), nullable=True, index=True)
    post_target_id = db.Column(db.Integer, db.ForeignKey("post_targets.id"), nullable=True)
    type = db.Column(db.String(30), nullable=False)
    direction = db.Column(db.String(20), default="inbound", nullable=False)
    content = db.Column(db.Text, nullable=True)
    sentiment_label = db.Column(db.String(20), nullable=True)
    sentiment_score = db.Column(db.Float, nullable=True)
    platform_interaction_id = db.Column(db.String(160), nullable=True)
    occurred_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    social_profile = db.relationship("SocialProfile")


class PipelineStage(db.Model):
    __tablename__ = "pipeline_stages"

    id = db.Column(db.Integer, primary_key=True)
    workspace_id = db.Column(db.Integer, db.ForeignKey("workspaces.id"), nullable=False, index=True)
    name = db.Column(db.String(80), nullable=False)
    position = db.Column(db.Integer, nullable=False, default=0)
    color = db.Column(db.String(20), nullable=False, default="#6366F1")


class Lead(db.Model):
    __tablename__ = "leads"

    id = db.Column(db.Integer, primary_key=True)
    workspace_id = db.Column(db.Integer, db.ForeignKey("workspaces.id"), nullable=False, index=True)
    contact_id = db.Column(db.Integer, db.ForeignKey("contacts.id"), nullable=False, index=True)
    stage_id = db.Column(db.Integer, db.ForeignKey("pipeline_stages.id"), nullable=False, index=True)
    campaign_id = db.Column(db.Integer, db.ForeignKey("campaigns.id"), nullable=True)
    company_id = db.Column(db.Integer, db.ForeignKey("companies.id"), nullable=True)
    title = db.Column(db.String(200), nullable=False)
    estimated_value = db.Column(db.Float, nullable=True)
    probability = db.Column(db.Integer, default=25, nullable=True)
    source = db.Column(db.String(40), default="manual", nullable=True)
    status = db.Column(db.String(20), default="open", nullable=False)  # open, won, lost
    assigned_to = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    expected_close_date = db.Column(db.Date, nullable=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    contact = db.relationship("Contact")
    stage = db.relationship("PipelineStage")


class Task(db.Model):
    __tablename__ = "tasks"

    id = db.Column(db.Integer, primary_key=True)
    workspace_id = db.Column(db.Integer, db.ForeignKey("workspaces.id"), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default="todo", nullable=False)  # todo, in_progress, review, done
    priority = db.Column(db.String(20), default="medium", nullable=False)  # low, medium, high, urgent
    due_date = db.Column(db.Date, nullable=True)
    assigned_to = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    contact_id = db.Column(db.Integer, db.ForeignKey("contacts.id"), nullable=True)
    lead_id = db.Column(db.Integer, db.ForeignKey("leads.id"), nullable=True)
    campaign_id = db.Column(db.Integer, db.ForeignKey("campaigns.id"), nullable=True)
    ticket_id = db.Column(db.Integer, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class Conversation(db.Model):
    __tablename__ = "conversations"

    id = db.Column(db.Integer, primary_key=True)
    workspace_id = db.Column(db.Integer, db.ForeignKey("workspaces.id"), nullable=False, index=True)
    contact_id = db.Column(db.Integer, db.ForeignKey("contacts.id"), nullable=True, index=True)
    social_account_id = db.Column(db.Integer, db.ForeignKey("social_accounts.id"), nullable=True)
    platform = db.Column(db.String(30), nullable=False, default="instagram")
    subject = db.Column(db.String(200), nullable=False)
    status = db.Column(db.String(20), default="open", nullable=False)  # open, pending, resolved, closed
    priority = db.Column(db.String(20), default="normal", nullable=False)  # low, normal, high, urgent
    assigned_to = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    unread_count = db.Column(db.Integer, default=1, nullable=False)
    tags = db.Column(db.JSON, default=list, nullable=True)
    sentiment_label = db.Column(db.String(20), default="neutral", nullable=True)
    last_message_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    contact = db.relationship("Contact")
    messages = db.relationship("Message", backref="conversation", cascade="all, delete-orphan", order_by="Message.created_at.asc()")


class Message(db.Model):
    __tablename__ = "messages"

    id = db.Column(db.Integer, primary_key=True)
    workspace_id = db.Column(db.Integer, db.ForeignKey("workspaces.id"), nullable=False, index=True)
    conversation_id = db.Column(db.Integer, db.ForeignKey("conversations.id"), nullable=False, index=True)
    sender_type = db.Column(db.String(20), nullable=False, default="customer")  # customer, agent, system
    sender_id = db.Column(db.Integer, nullable=True)
    sender_name = db.Column(db.String(120), nullable=False)
    body = db.Column(db.Text, nullable=False)
    is_internal_note = db.Column(db.Boolean, default=False, nullable=False)
    sentiment_label = db.Column(db.String(20), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


class SupportTicket(db.Model):
    __tablename__ = "support_tickets"

    id = db.Column(db.Integer, primary_key=True)
    workspace_id = db.Column(db.Integer, db.ForeignKey("workspaces.id"), nullable=False, index=True)
    ticket_code = db.Column(db.String(30), nullable=False, index=True)
    contact_id = db.Column(db.Integer, db.ForeignKey("contacts.id"), nullable=True, index=True)
    subject = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(60), default="general", nullable=False)
    priority = db.Column(db.String(20), default="medium", nullable=False)
    status = db.Column(db.String(20), default="open", nullable=False)  # open, in_progress, waiting, resolved, closed
    assigned_to = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    sla_due_at = db.Column(db.DateTime(timezone=True), nullable=True)
    resolution_notes = db.Column(db.Text, nullable=True)
    ai_summary = db.Column(db.Text, nullable=True)
    sentiment_label = db.Column(db.String(20), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    contact = db.relationship("Contact")
    comments = db.relationship("TicketComment", backref="ticket", cascade="all, delete-orphan", order_by="TicketComment.created_at.asc()")


class TicketComment(db.Model):
    __tablename__ = "ticket_comments"

    id = db.Column(db.Integer, primary_key=True)
    workspace_id = db.Column(db.Integer, db.ForeignKey("workspaces.id"), nullable=False, index=True)
    ticket_id = db.Column(db.Integer, db.ForeignKey("support_tickets.id"), nullable=False, index=True)
    author_id = db.Column(db.Integer, nullable=True)
    author_name = db.Column(db.String(120), nullable=False)
    body = db.Column(db.Text, nullable=False)
    is_internal = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


class EmailTemplate(db.Model):
    __tablename__ = "email_templates"

    id = db.Column(db.Integer, primary_key=True)
    workspace_id = db.Column(db.Integer, db.ForeignKey("workspaces.id"), nullable=False, index=True)
    name = db.Column(db.String(140), nullable=False)
    subject = db.Column(db.String(200), nullable=False)
    body_html = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(60), default="outreach", nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


class EmailLog(db.Model):
    __tablename__ = "email_logs"

    id = db.Column(db.Integer, primary_key=True)
    workspace_id = db.Column(db.Integer, db.ForeignKey("workspaces.id"), nullable=False, index=True)
    contact_id = db.Column(db.Integer, db.ForeignKey("contacts.id"), nullable=True)
    template_id = db.Column(db.Integer, db.ForeignKey("email_templates.id"), nullable=True)
    to_email = db.Column(db.String(255), nullable=False)
    subject = db.Column(db.String(200), nullable=False)
    body_preview = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(30), default="sent", nullable=False)
    sent_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


class AutomationWorkflow(db.Model):
    __tablename__ = "automation_workflows"

    id = db.Column(db.Integer, primary_key=True)
    workspace_id = db.Column(db.Integer, db.ForeignKey("workspaces.id"), nullable=False, index=True)
    name = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, nullable=True)
    trigger_type = db.Column(db.String(60), nullable=False)  # lead_created, lead_score_threshold, ticket_created, form_submitted
    condition_config = db.Column(db.JSON, default=dict, nullable=False)
    actions_config = db.Column(db.JSON, default=list, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    run_count = db.Column(db.Integer, default=0, nullable=False)
    last_run_at = db.Column(db.DateTime(timezone=True), nullable=True)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


class WorkflowExecution(db.Model):
    __tablename__ = "workflow_executions"

    id = db.Column(db.Integer, primary_key=True)
    workspace_id = db.Column(db.Integer, db.ForeignKey("workspaces.id"), nullable=False, index=True)
    workflow_id = db.Column(db.Integer, db.ForeignKey("automation_workflows.id"), nullable=False, index=True)
    status = db.Column(db.String(20), default="success", nullable=False)
    trigger_payload = db.Column(db.JSON, default=dict, nullable=False)
    result_summary = db.Column(db.Text, nullable=True)
    error_message = db.Column(db.Text, nullable=True)
    executed_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


class Form(db.Model):
    __tablename__ = "forms"

    id = db.Column(db.Integer, primary_key=True)
    workspace_id = db.Column(db.Integer, db.ForeignKey("workspaces.id"), nullable=False, index=True)
    name = db.Column(db.String(160), nullable=False)
    slug = db.Column(db.String(160), unique=True, nullable=False, index=True)
    description = db.Column(db.Text, nullable=True)
    fields = db.Column(db.JSON, default=list, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    submission_count = db.Column(db.Integer, default=0, nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


class FormSubmission(db.Model):
    __tablename__ = "form_submissions"

    id = db.Column(db.Integer, primary_key=True)
    workspace_id = db.Column(db.Integer, db.ForeignKey("workspaces.id"), nullable=False, index=True)
    form_id = db.Column(db.Integer, db.ForeignKey("forms.id"), nullable=False, index=True)
    contact_id = db.Column(db.Integer, db.ForeignKey("contacts.id"), nullable=True)
    data = db.Column(db.JSON, default=dict, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


class MediaAsset(db.Model):
    __tablename__ = "media_assets"

    id = db.Column(db.Integer, primary_key=True)
    workspace_id = db.Column(db.Integer, db.ForeignKey("workspaces.id"), nullable=False, index=True)
    filename = db.Column(db.String(255), nullable=False)
    original_name = db.Column(db.String(255), nullable=False)
    mime_type = db.Column(db.String(120), nullable=False)
    size_bytes = db.Column(db.Integer, default=0, nullable=False)
    folder = db.Column(db.String(100), default="General", nullable=False)
    tags = db.Column(db.JSON, default=list, nullable=True)
    url = db.Column(db.String(500), nullable=False)
    uploaded_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


class Notification(db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    workspace_id = db.Column(db.Integer, db.ForeignKey("workspaces.id"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True, index=True)
    title = db.Column(db.String(160), nullable=False)
    message = db.Column(db.Text, nullable=False)
    type = db.Column(db.String(30), default="info", nullable=False)
    link = db.Column(db.String(255), nullable=True)
    is_read = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


class Report(db.Model):
    __tablename__ = "reports"

    id = db.Column(db.Integer, primary_key=True)
    workspace_id = db.Column(db.Integer, db.ForeignKey("workspaces.id"), nullable=False, index=True)
    name = db.Column(db.String(160), nullable=False)
    module = db.Column(db.String(60), nullable=False)
    config = db.Column(db.JSON, default=dict, nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


class UserPreference(db.Model):
    __tablename__ = "user_preferences"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    theme = db.Column(db.String(20), default="dark", nullable=False)
    dashboard_layout = db.Column(db.JSON, default=dict, nullable=False)
    ai_tone = db.Column(db.String(30), default="professional", nullable=False)
    notifications_enabled = db.Column(db.Boolean, default=True, nullable=False)


class AuditEvent(db.Model):
    __tablename__ = "audit_events"

    id = db.Column(db.Integer, primary_key=True)
    workspace_id = db.Column(db.Integer, db.ForeignKey("workspaces.id"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    action = db.Column(db.String(80), nullable=False)
    entity_type = db.Column(db.String(60), nullable=False)
    entity_id = db.Column(db.String(60), nullable=True)
    details = db.Column(db.JSON, default=dict, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


class AIGeneration(db.Model):
    __tablename__ = "ai_generations"

    id = db.Column(db.Integer, primary_key=True)
    workspace_id = db.Column(db.Integer, db.ForeignKey("workspaces.id"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    feature_type = db.Column(db.String(40), nullable=False)
    prompt = db.Column(db.Text, nullable=False)
    output_text = db.Column(db.Text, nullable=False)
    provider = db.Column(db.String(50), nullable=False, default="nexora-local")
    model = db.Column(db.String(100), nullable=False, default="template-v1")
    tokens_used = db.Column(db.Integer, nullable=True)
    accepted = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


class AnalyticsDaily(db.Model):
    __tablename__ = "analytics_daily"

    id = db.Column(db.Integer, primary_key=True)
    workspace_id = db.Column(db.Integer, db.ForeignKey("workspaces.id"), nullable=False, index=True)
    social_account_id = db.Column(db.Integer, db.ForeignKey("social_accounts.id"), nullable=True)
    metric_date = db.Column(db.Date, nullable=False, index=True)
    impressions = db.Column(db.Integer, default=0, nullable=False)
    engagements = db.Column(db.Integer, default=0, nullable=False)
    new_leads = db.Column(db.Integer, default=0, nullable=False)
    conversions = db.Column(db.Integer, default=0, nullable=False)
    sentiment_avg = db.Column(db.Float, nullable=True)
