"""Database seed helper for Nexora AI demo workspace."""
from datetime import date, datetime, timedelta, timezone
import bcrypt
from app.extensions import db
from app.models import (
    AnalyticsDaily,
    AutomationWorkflow,
    Campaign,
    Company,
    Contact,
    Conversation,
    EmailTemplate,
    Form,
    Interaction,
    Lead,
    Message,
    Notification,
    PipelineStage,
    Post,
    PostTarget,
    SocialAccount,
    SocialProfile,
    SupportTicket,
    Task,
    User,
    UserPreference,
    Workspace,
    WorkspaceMember,
)


def seed_demo_data():
    """Idempotently seed a rich demo workspace if no users exist yet."""
    if User.query.first():
        seed_extended_demo_data()
        return

    now = datetime.now(timezone.utc)
    pw_hash = bcrypt.hashpw(b"nexora123", bcrypt.gensalt()).decode("utf-8")
    user = User(
        name="Aarav Sharma",
        email="demo@nexora.ai",
        password_hash=pw_hash,
        email_verified=True,
        email_verified_at=now,
    )
    db.session.add(user)
    db.session.flush()

    ws = Workspace(name="Acme Growth Studio", slug="acme-growth-studio", owner_id=user.id)
    db.session.add(ws)
    db.session.flush()

    db.session.add(WorkspaceMember(workspace_id=ws.id, user_id=user.id, role="owner"))

    # Social accounts (Hybrid Mock/Demo mode)
    ig = SocialAccount(
        workspace_id=ws.id,
        platform="instagram",
        platform_account_id="demo_ig_01",
        account_name="Acme Studio IG",
        account_handle="@acmestudio.ai",
        is_mock=True,
        status="connected",
    )
    li = SocialAccount(
        workspace_id=ws.id,
        platform="linkedin",
        platform_account_id="demo_li_01",
        account_name="Acme Studio LinkedIn",
        account_handle="acme-growth-studio",
        is_mock=True,
        status="connected",
    )
    fb = SocialAccount(
        workspace_id=ws.id,
        platform="facebook",
        platform_account_id="demo_fb_01",
        account_name="Acme Studio Page",
        account_handle="AcmeGrowthStudio",
        is_mock=True,
        status="connected",
    )
    db.session.add_all([ig, li, fb])
    db.session.flush()

    # Pipeline stages
    stage_specs = [
        ("New", 0, "#6366F1"),
        ("Contacted", 1, "#3B82F6"),
        ("Qualified", 2, "#8B5CF6"),
        ("Proposal", 3, "#F59E0B"),
        ("Won", 4, "#10B981"),
    ]
    stages = []
    for name, pos, color in stage_specs:
        st = PipelineStage(workspace_id=ws.id, name=name, position=pos, color=color)
        db.session.add(st)
        stages.append(st)
    db.session.flush()

    # Posts
    p1 = Post(
        workspace_id=ws.id,
        created_by=user.id,
        title="Q4 AI Workflow Launch",
        body="Unified content publishing meets real-time CRM intelligence—so every comment turns into pipeline.",
        hashtags=["#NexoraAI", "#AIMarketing", "#SocialCRM"],
        ai_generated=True,
        status="published",
        published_at=now - timedelta(days=2),
    )
    p2 = Post(
        workspace_id=ws.id,
        created_by=user.id,
        title="Customer Case Study Teaser",
        body="How a 4-person agency cut scheduling & lead follow-up time by 60% using one workspace.",
        hashtags=["#CaseStudy", "#AgencyGrowth"],
        ai_generated=False,
        status="scheduled",
        scheduled_at=now + timedelta(days=1, hours=3),
    )
    p3 = Post(
        workspace_id=ws.id,
        created_by=user.id,
        title="Weekend Product Tip",
        body="Tip: Track sentiment across Instagram comments and LinkedIn DMs in one contact drawer.",
        hashtags=["#ProductTip", "#CRM"],
        ai_generated=True,
        status="scheduled",
        scheduled_at=now + timedelta(days=3),
    )
    db.session.add_all([p1, p2, p3])
    db.session.flush()

    pt1 = PostTarget(
        post_id=p1.id,
        social_account_id=li.id,
        platform_post_id="mock_li_launch_01",
        status="published",
        published_at=now - timedelta(days=2),
        metrics_snapshot={"impressions": 1840, "likes": 94, "comments": 14, "shares": 9},
    )
    pt2 = PostTarget(post_id=p2.id, social_account_id=ig.id, status="pending")
    pt3 = PostTarget(post_id=p3.id, social_account_id=fb.id, status="pending")
    db.session.add_all([pt1, pt2, pt3])
    db.session.flush()

    # Unified Contacts + Social Profiles + Interactions
    c1 = Contact(
        workspace_id=ws.id,
        full_name="Arjun Mehta",
        email="arjun@veloxlabs.io",
        company="Velox Labs",
        source="linkedin",
        lifecycle_stage="qualified",
        lead_score=86,
        sentiment_avg=0.8,
        notes="Asked for team pricing after Q4 launch post.",
    )
    c2 = Contact(
        workspace_id=ws.id,
        full_name="Priya Nair",
        email="priya@craftscale.co",
        company="CraftScale",
        source="instagram",
        lifecycle_stage="lead",
        lead_score=64,
        sentiment_avg=0.6,
        notes="Engaged on Instagram carousel.",
    )
    c3 = Contact(
        workspace_id=ws.id,
        full_name="Rohan Kapoor",
        email="rohan@pixelworks.in",
        company="PixelWorks",
        source="facebook",
        lifecycle_stage="customer",
        lead_score=94,
        sentiment_avg=0.9,
        notes="Converted from demo.",
    )
    db.session.add_all([c1, c2, c3])
    db.session.flush()

    sp1_li = SocialProfile(
        workspace_id=ws.id, contact_id=c1.id, platform="linkedin",
        platform_user_id="li_arjun_1", handle="/in/arjunmehta", display_name="Arjun Mehta"
    )
    sp1_ig = SocialProfile(
        workspace_id=ws.id, contact_id=c1.id, platform="instagram",
        platform_user_id="ig_arjun_1", handle="@arjun_k", display_name="Arjun M."
    )
    sp2_ig = SocialProfile(
        workspace_id=ws.id, contact_id=c2.id, platform="instagram",
        platform_user_id="ig_priya_2", handle="@priya_nair", display_name="Priya Nair"
    )
    sp3_fb = SocialProfile(
        workspace_id=ws.id, contact_id=c3.id, platform="facebook",
        platform_user_id="fb_rohan_3", handle="rohan.kapoor", display_name="Rohan Kapoor"
    )
    db.session.add_all([sp1_li, sp1_ig, sp2_ig, sp3_fb])
    db.session.flush()

    db.session.add_all([
        Interaction(
            workspace_id=ws.id, social_account_id=li.id, social_profile_id=sp1_li.id,
            contact_id=c1.id, post_target_id=pt1.id, type="comment", direction="inbound",
            content="Love this unified CRM flow! Can you share team pricing and a quick demo?",
            sentiment_label="positive", sentiment_score=0.8, platform_interaction_id="ix_seed_1",
            occurred_at=now - timedelta(hours=5),
        ),
        Interaction(
            workspace_id=ws.id, social_account_id=ig.id, social_profile_id=sp1_ig.id,
            contact_id=c1.id, type="dm", direction="inbound",
            content="Following up here too—we have 6 editors.",
            sentiment_label="positive", sentiment_score=0.6, platform_interaction_id="ix_seed_2",
            occurred_at=now - timedelta(hours=3),
        ),
        Interaction(
            workspace_id=ws.id, social_account_id=ig.id, social_profile_id=sp2_ig.id,
            contact_id=c2.id, type="comment", direction="inbound",
            content="Great breakdown, interested in trying the AI draft studio.",
            sentiment_label="positive", sentiment_score=0.6, platform_interaction_id="ix_seed_3",
            occurred_at=now - timedelta(hours=12),
        ),
    ])

    db.session.add_all([
        Lead(workspace_id=ws.id, contact_id=c1.id, stage_id=stages[2].id, title="Velox Labs — 6 Seat Team", estimated_value=4200, status="open"),
        Lead(workspace_id=ws.id, contact_id=c2.id, stage_id=stages[0].id, title="CraftScale — Studio Plan", estimated_value=1800, status="open"),
        Lead(workspace_id=ws.id, contact_id=c3.id, stage_id=stages[4].id, title="PixelWorks — Annual", estimated_value=6000, status="won"),
    ])

    # 14 days of analytics
    today = date.today()
    for i in range(13, -1, -1):
        d = today - timedelta(days=i)
        db.session.add(
            AnalyticsDaily(
                workspace_id=ws.id,
                metric_date=d,
                impressions=450 + (14 - i) * 65,
                engagements=38 + (14 - i) * 7,
                new_leads=1 + (i % 3 == 0),
                conversions=1 if i in (2, 7) else 0,
                sentiment_avg=0.72,
            )
        )

    db.session.commit()
    seed_extended_demo_data()


def seed_extended_demo_data():
    """Idempotently seed enterprise modules and standard demo user for the existing demo workspace."""
    ws = Workspace.query.first()
    if ws and not User.query.filter_by(email="user@nexora.ai").first():
        std_hash = bcrypt.hashpw(b"user123", bcrypt.gensalt()).decode("utf-8")
        std_user = User(
            name="Riya Verma",
            email="user@nexora.ai",
            password_hash=std_hash,
            email_verified=True,
            email_verified_at=datetime.now(timezone.utc),
        )
        db.session.add(std_user)
        db.session.flush()
        db.session.add(WorkspaceMember(workspace_id=ws.id, user_id=std_user.id, role="editor"))
        db.session.add(UserPreference(user_id=std_user.id, theme="dark", ai_tone="professional"))
        db.session.commit()

    if Company.query.first():
        return

    ws = Workspace.query.first()
    user = User.query.first()
    if not ws or not user:
        return

    now = datetime.now(timezone.utc)
    if not UserPreference.query.filter_by(user_id=user.id).first():
        db.session.add(UserPreference(user_id=user.id, theme="dark", ai_tone="professional"))

    comp1 = Company(
        workspace_id=ws.id, name="Velox Labs", domain="veloxlabs.io",
        industry="SaaS & AI", size="11-50", website="https://veloxlabs.io", owner_id=user.id,
        notes="High-intent B2B SaaS prospect evaluating 6 team seats."
    )
    comp2 = Company(
        workspace_id=ws.id, name="CraftScale", domain="craftscale.co",
        industry="Digital Agency", size="11-50", website="https://craftscale.co", owner_id=user.id,
    )
    comp3 = Company(
        workspace_id=ws.id, name="PixelWorks", domain="pixelworks.in",
        industry="Creative Studio", size="51-200", website="https://pixelworks.in", owner_id=user.id,
    )
    db.session.add_all([comp1, comp2, comp3])
    db.session.flush()

    contacts = Contact.query.filter_by(workspace_id=ws.id).all()
    c1 = contacts[0] if len(contacts) > 0 else None
    c2 = contacts[1] if len(contacts) > 1 else None
    c3 = contacts[2] if len(contacts) > 2 else None
    if c1:
        c1.company_id = comp1.id
        c1.tags = ["vip", "enterprise-trial"]
    if c2:
        c2.company_id = comp2.id
        c2.tags = ["agency", "instagram-lead"]
    if c3:
        c3.company_id = comp3.id
        c3.tags = ["customer", "annual"]

    camp = Campaign(
        workspace_id=ws.id,
        name="Q4 Unified AI Launch",
        description="Cross-channel product launch driving demo requests from LinkedIn and Instagram.",
        objective="lead_generation",
        target_audience="SaaS founders, Marketing Leads, Agencies (10-100 seats)",
        budget=2500.0,
        start_date=date.today() - timedelta(days=10),
        end_date=date.today() + timedelta(days=20),
        status="active",
        owner_id=user.id,
        created_by=user.id,
    )
    db.session.add(camp)
    db.session.flush()

    for p in Post.query.filter_by(workspace_id=ws.id).all():
        if not p.campaign_id:
            p.campaign_id = camp.id
            p.category = "Product Launch"
    for l in Lead.query.filter_by(workspace_id=ws.id).all():
        if not l.campaign_id:
            l.campaign_id = camp.id
            l.source = "linkedin" if "Velox" in l.title else "instagram"

    db.session.add_all([
        Task(
            workspace_id=ws.id, title="Send Velox Labs 6-seat proposal",
            description="Include annual discount & onboarding timeline.",
            status="in_progress", priority="high", due_date=date.today() + timedelta(days=1),
            assigned_to=user.id, created_by=user.id, contact_id=c1.id if c1 else None, campaign_id=camp.id,
        ),
        Task(
            workspace_id=ws.id, title="Follow up with Priya Nair on IG demo",
            description="Share studio walkthrough video.",
            status="todo", priority="medium", due_date=date.today() + timedelta(days=2),
            assigned_to=user.id, created_by=user.id, contact_id=c2.id if c2 else None, campaign_id=camp.id,
        ),
        Task(
            workspace_id=ws.id, title="Review Q4 campaign conversion metrics",
            status="done", priority="low", due_date=date.today() - timedelta(days=1),
            assigned_to=user.id, created_by=user.id, campaign_id=camp.id,
        ),
    ])

    conv1 = Conversation(
        workspace_id=ws.id, contact_id=c1.id if c1 else None, platform="linkedin",
        subject="Team pricing & 6-seat demo inquiry", status="open", priority="high",
        assigned_to=user.id, unread_count=1, tags=["pricing", "hot-lead"],
        sentiment_label="positive", last_message_at=now - timedelta(hours=2),
    )
    conv2 = Conversation(
        workspace_id=ws.id, contact_id=c2.id if c2 else None, platform="instagram",
        subject="AI Draft Studio early access", status="pending", priority="normal",
        assigned_to=user.id, unread_count=0, tags=["product"],
        sentiment_label="positive", last_message_at=now - timedelta(hours=10),
    )
    db.session.add_all([conv1, conv2])
    db.session.flush()

    db.session.add_all([
        Message(
            workspace_id=ws.id, conversation_id=conv1.id, sender_type="customer",
            sender_name="Arjun Mehta",
            body="Love this unified CRM flow! Can you share team pricing and a quick demo for 6 editors?",
            sentiment_label="positive", created_at=now - timedelta(hours=3),
        ),
        Message(
            workspace_id=ws.id, conversation_id=conv1.id, sender_type="agent",
            sender_id=user.id, sender_name=user.name,
            body="Internal note: Arjun has 86 lead score and high buying intent.",
            is_internal_note=True, created_at=now - timedelta(hours=2),
        ),
        Message(
            workspace_id=ws.id, conversation_id=conv2.id, sender_type="customer",
            sender_name="Priya Nair",
            body="Great breakdown, interested in trying the AI draft studio for our agency clients.",
            sentiment_label="positive", created_at=now - timedelta(hours=10),
        ),
    ])

    db.session.add_all([
        SupportTicket(
            workspace_id=ws.id, ticket_code="TKT-1001", contact_id=c3.id if c3 else None,
            subject="Instagram OAuth token refresh question",
            description="How often do we need to re-authenticate our agency Instagram business account?",
            category="integrations", priority="medium", status="open",
            assigned_to=user.id, sla_due_at=now + timedelta(hours=18),
            sentiment_label="neutral", ai_summary="Customer asking about Instagram OAuth token refresh cadence.",
        ),
    ])

    db.session.add_all([
        EmailTemplate(
            workspace_id=ws.id, name="Demo Follow-Up",
            subject="Quick walkthrough & team pricing for {{company}}",
            body_html="<p>Hi {{name}},</p><p>Thanks for reaching out! Here is your custom Nexora AI walkthrough and team pricing.</p>",
            category="sales", created_by=user.id,
        ),
        EmailTemplate(
            workspace_id=ws.id, name="Onboarding Welcome",
            subject="Welcome to Nexora AI!",
            body_html="<p>Hi {{name}},</p><p>Your workspace is ready. Connect your channels and launch your first campaign.</p>",
            category="onboarding", created_by=user.id,
        ),
    ])

    db.session.add(
        AutomationWorkflow(
            workspace_id=ws.id,
            name="High-Score Lead Auto-Followup",
            description="When a lead is created with score >= 75, create a priority follow-up task and notify the team.",
            trigger_type="lead_created",
            condition_config={"min_lead_score": 75},
            actions_config=[
                {"type": "create_task", "title": "Priority follow-up: {{contact_name}}", "priority": "high"},
                {"type": "notify_team", "title": "Hot Lead Alert", "message": "{{contact_name}} entered pipeline with high score."},
            ],
            is_active=True,
            run_count=1,
            last_run_at=now - timedelta(days=1),
            created_by=user.id,
        )
    )

    db.session.add(
        Form(
            workspace_id=ws.id,
            name="Request a Nexora AI Demo",
            slug="request-demo-acme",
            description="Capture inbound demo leads directly into Nexora CRM.",
            fields=[
                {"name": "full_name", "label": "Full Name", "type": "text", "required": True},
                {"name": "email", "label": "Work Email", "type": "email", "required": True},
                {"name": "company", "label": "Company", "type": "text", "required": False},
                {"name": "notes", "label": "What are you looking to automate?", "type": "textarea", "required": False},
            ],
            is_active=True,
            created_by=user.id,
        )
    )

    db.session.add_all([
        Notification(
            workspace_id=ws.id, user_id=user.id, title="Hot Lead: Arjun Mehta (86)",
            message="Arjun Mehta asked for 6-seat team pricing on LinkedIn.",
            type="lead", link="/crm/contacts", is_read=False,
        ),
        Notification(
            workspace_id=ws.id, user_id=user.id, title="Support Ticket TKT-1001",
            message="PixelWorks opened a question about Instagram OAuth refresh.",
            type="ticket", link="/operations/tickets", is_read=False,
        ),
    ])

    db.session.commit()
