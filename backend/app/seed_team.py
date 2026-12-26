"""Demo staff: one login per role, each with their own customers, deals and tickets.

DEMO ONLY. These passwords are public. Delete this file before the app goes online.
"""
from datetime import date, datetime, timedelta, timezone
import bcrypt
from app.extensions import db
from app.models import (
    Company,
    Contact,
    Conversation,
    EmailLog,
    Interaction,
    Lead,
    Message,
    Notification,
    PipelineStage,
    Post,
    SupportTicket,
    Task,
    User,
    UserPreference,
    Workspace,
    WorkspaceMember,
)

DEMO_WORKSPACE_SLUG = "acme-growth-studio"

# key: (name, email, password, role)
DEMO_TEAM = {
    "manager": ("Meera Iyer", "manager@nexora.ai", "manager123", "manager"),
    "sales1": ("Karan Shah", "sales1@nexora.ai", "sales123", "sales_rep"),
    "sales2": ("Neha Joshi", "sales2@nexora.ai", "sales123", "sales_rep"),
    "support": ("Sameer Kulkarni", "support@nexora.ai", "support123", "support_agent"),
    "marketing2": ("Tara Singh", "marketing2@nexora.ai", "marketing123", "editor"),
}
CRM_TEAM = ["manager", "sales1", "sales2", "support"]

# Sample posts that already exist, and who works on them.
EXISTING_POSTS = {
    "Q4 AI Workflow Launch": "riya",
    "Customer Case Study Teaser": "riya",
    "Weekend Product Tip": "tara",
}

# person, title, body, status, days from now
NEW_POSTS = [
    ("riya", "Meet the team", "Say hello to the people who build Nexora AI.", "draft", 0),
    ("tara", "New Year offer", "Start the new year with a smarter CRM. Offer ends soon.", "scheduled", 2),
    ("tara", "Five tips for better follow-ups", "Reply fast, stay polite, and always share the next step.", "draft", 0),
]

# Sample customers that already exist, and who looks after them.
# Rohan Kapoor is left out on purpose: only owner, admin and manager can see him.
EXISTING_CUSTOMERS = {
    "arjun@veloxlabs.io": "sales1",
    "priya@craftscale.co": "sales2",
}

# owner, name, email, company, industry, score, stage, deal title, value, deal stage, task, message, sentiment
NEW_CUSTOMERS = [
    ("sales1", "Neeraj Bansal", "neeraj@brightpath.example", "BrightPath Logistics", "Logistics", 72, "qualified",
     "BrightPath: 10 Seat Plan", 5200, "Proposal", "Send BrightPath price list", "Please share the price for 10 seats.", "positive"),
    ("sales1", "Kavya Menon", "kavya@greenleaf.example", "GreenLeaf Foods", "Food & Retail", 48, "lead",
     "GreenLeaf: Starter Plan", 1500, "New", "Call Kavya about the starter plan", "Can this work for a small shop?", "neutral"),
    ("sales2", "Vikram Desai", "vikram@urbannest.example", "UrbanNest Realty", "Real Estate", 81, "qualified",
     "UrbanNest: Agency Plan", 8400, "Qualified", "Book a demo with UrbanNest", "Your demo looks great. What is the next step?", "positive"),
    ("sales2", "Sneha Pillai", "sneha@cloudkart.example", "CloudKart", "E-commerce", 90, "customer",
     "CloudKart: Yearly Plan", 7000, "Won", "Welcome call with CloudKart", "Thanks, we are happy with the setup.", "positive"),
]

# customer email, subject, description, category, priority, status
SUPPORT_TICKETS = [
    ("sneha@cloudkart.example", "Cannot import product contacts", "The CSV import stops after 20 rows.", "bug", "high", "open"),
    ("rohan@pixelworks.in", "Invoice copy needed", "Please send the invoice for last month.", "billing", "medium", "in_progress"),
    ("vikram@urbannest.example", "How to add a team member", "Where can I invite my colleague?", "general", "low", "resolved"),
]

# customer email, platform, subject, message, unread
SUPPORT_CHATS = [
    ("sneha@cloudkart.example", "instagram", "Import help", "Hi, my contact import is stuck. Can you help?", 1),
    ("neeraj@brightpath.example", "linkedin", "Question about setup time", "How many days does the setup take?", 0),
]


def seed_demo_team():
    """Add the demo staff. Skips anyone who already exists, and only touches the demo workspace."""
    ws = Workspace.query.filter_by(slug=DEMO_WORKSPACE_SLUG).first()
    if not ws:
        return
    now = datetime.now(timezone.utc)

    if not _any_exists(CRM_TEAM):
        staff = {key: _add_person(ws.id, key, now) for key in CRM_TEAM}
        _assign_existing_customers(ws.id, staff)
        _add_customers(ws.id, staff, now)
        db.session.flush()
        _add_support_work(ws.id, staff["support"], now)
        db.session.commit()

    if not _any_exists(["marketing2"]):
        _add_marketing_work(ws.id, _add_person(ws.id, "marketing2", now), now)
        db.session.commit()


def _any_exists(keys):
    emails = [DEMO_TEAM[key][1] for key in keys]
    return User.query.filter(User.email.in_(emails)).first() is not None


def _add_person(ws_id, key, now):
    name, email, password, role = DEMO_TEAM[key]
    user = User(
        name=name,
        email=email,
        password_hash=bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8"),
        email_verified=True,
        email_verified_at=now,
    )
    db.session.add(user)
    db.session.flush()
    db.session.add(WorkspaceMember(workspace_id=ws_id, user_id=user.id, role=role))
    db.session.add(UserPreference(user_id=user.id))
    return user


def _add_marketing_work(ws_id, tara, now):
    """Share the sample posts between Riya (the first marketing user) and Tara."""
    riya = User.query.filter_by(email="user@nexora.ai").first()
    people = {"riya": riya, "tara": tara}
    for title, key in EXISTING_POSTS.items():
        if people[key]:
            Post.query.filter_by(workspace_id=ws_id, title=title, assigned_to=None).update(
                {"assigned_to": people[key].id}
            )
    for key, title, body, status, days in NEW_POSTS:
        person = people[key]
        if person:
            db.session.add(Post(
                workspace_id=ws_id, created_by=person.id, assigned_to=person.id, title=title, body=body,
                status=status, scheduled_at=now + timedelta(days=days) if status == "scheduled" else None,
            ))
            _add_task(ws_id, person, None, f"Finish the post: {title}", "medium")


def _assign_existing_customers(ws_id, staff):
    """Give a sample customer to a sales person, but never take one that someone already has."""
    for email, key in EXISTING_CUSTOMERS.items():
        contact = Contact.query.filter_by(workspace_id=ws_id, email=email, assigned_to=None).first()
        if not contact:
            continue
        contact.assigned_to = staff[key].id
        Lead.query.filter_by(workspace_id=ws_id, contact_id=contact.id, assigned_to=None).update(
            {"assigned_to": staff[key].id}
        )
        _add_task(ws_id, staff[key], contact, f"Follow up with {contact.full_name}", "high")


def _add_customers(ws_id, staff, now):
    stages = {s.name: s for s in PipelineStage.query.filter_by(workspace_id=ws_id).all()}
    first_stage = min(stages.values(), key=lambda s: s.position, default=None)

    for (key, name, email, company_name, industry, score, lifecycle, deal, value, stage_name,
         task, message, sentiment) in NEW_CUSTOMERS:
        if Contact.query.filter_by(workspace_id=ws_id, email=email).first():
            continue
        seller = staff[key]
        company = Company(workspace_id=ws_id, name=company_name, industry=industry, size="11-50", owner_id=seller.id)
        db.session.add(company)
        db.session.flush()
        contact = Contact(
            workspace_id=ws_id, company_id=company.id, full_name=name, email=email, company=company_name,
            source="web_form", lifecycle_stage=lifecycle, lead_score=score, assigned_to=seller.id,
        )
        db.session.add(contact)
        db.session.flush()
        db.session.add(Interaction(
            workspace_id=ws_id, contact_id=contact.id, type="message", content=message,
            sentiment_label=sentiment, sentiment_score=0.7 if sentiment == "positive" else 0.0,
            occurred_at=now - timedelta(hours=6),
        ))
        stage = stages.get(stage_name) or first_stage
        if stage:
            won = stage.name == "Won"
            db.session.add(Lead(
                workspace_id=ws_id, contact_id=contact.id, stage_id=stage.id, company_id=company.id,
                title=deal, estimated_value=value, probability=100 if won else 40, source="web_form",
                status="won" if won else "open", assigned_to=seller.id,
            ))
        _add_task(ws_id, seller, contact, task, "medium")
        db.session.add(EmailLog(
            workspace_id=ws_id, contact_id=contact.id, to_email=email, subject=f"Hello from {seller.name}",
            body_preview="Thank you for your interest in Nexora AI.", status="sent", sent_by=seller.id,
        ))
        db.session.add(Notification(
            workspace_id=ws_id, user_id=seller.id, title=f"New customer: {name}",
            message=f"{name} from {company_name} is assigned to you.", type="lead", link="/crm/contacts",
        ))


def _add_support_work(ws_id, agent, now):
    def customer(email):
        return Contact.query.filter_by(workspace_id=ws_id, email=email).first()

    next_code = 1001 + SupportTicket.query.filter_by(workspace_id=ws_id).count()
    for email, subject, description, category, priority, status in SUPPORT_TICKETS:
        contact = customer(email)
        db.session.add(SupportTicket(
            workspace_id=ws_id, ticket_code=f"TKT-{next_code}", contact_id=contact.id if contact else None,
            subject=subject, description=description, category=category, priority=priority, status=status,
            assigned_to=agent.id, sla_due_at=now + timedelta(hours=24), sentiment_label="neutral",
            ai_summary=f"[{category.upper()}] {subject}",
        ))
        next_code += 1

    for email, platform, subject, body, unread in SUPPORT_CHATS:
        contact = customer(email)
        chat = Conversation(
            workspace_id=ws_id, contact_id=contact.id if contact else None, platform=platform, subject=subject,
            status="open", priority="normal", assigned_to=agent.id, unread_count=unread,
            sentiment_label="neutral", last_message_at=now - timedelta(hours=1),
        )
        db.session.add(chat)
        db.session.flush()
        db.session.add(Message(
            workspace_id=ws_id, conversation_id=chat.id, sender_type="customer",
            sender_name=contact.full_name if contact else "Customer", body=body, sentiment_label="neutral",
        ))

    _add_task(ws_id, agent, customer("sneha@cloudkart.example"), "Reply to CloudKart about the import problem", "high")


def _add_task(ws_id, user, contact, title, priority):
    db.session.add(Task(
        workspace_id=ws_id, title=title, priority=priority, status="todo", due_date=date.today() + timedelta(days=2),
        assigned_to=user.id, created_by=user.id, contact_id=contact.id if contact else None,
    ))
