"""Analytics, Command Center, Multi-Module Reports, and CSV Export blueprint."""
import csv
import io
from datetime import date, timedelta
from flask import Blueprint, Response, jsonify, request
from app.extensions import db
from app.models import (
    AnalyticsDaily,
    AutomationWorkflow,
    Campaign,
    Contact,
    Conversation,
    Interaction,
    Lead,
    Post,
    Report,
    SupportTicket,
    Task,
)
from app.security.decorators import require_permission
from app.security.permissions import has_permission
from app.security.scope import scoped_query, visible_rows
from app.utils.parsing import parse_int

analytics_bp = Blueprint("analytics", __name__, url_prefix="/api/analytics")


def _build_summary(role, open_leads, pipeline_value, qualified, top_contact, pending_tasks, unread, open_tickets) -> str:
    """One short text for the dashboard, using only the parts this role works with."""
    totals = has_permission(role, "totals.read")
    parts = []
    if totals or has_permission(role, "leads.read"):
        parts.append(
            f"You have {open_leads} active opportunities worth ${pipeline_value:,.0f} and {qualified} qualified leads."
        )
    if top_contact:
        parts.append(f"Top priority contact: {top_contact.full_name} (score {top_contact.lead_score}/100).")
    if has_permission(role, "tickets.read") and not has_permission(role, "leads.read"):
        parts.append(f"You have {open_tickets} open support ticket(s).")
    if totals or has_permission(role, "inbox.read"):
        parts.append(f"{pending_tasks} pending task(s) and {unread} unread inbox message(s) need attention.")
    else:
        parts.append(f"{pending_tasks} pending task(s) need attention.")
    return " ".join(parts)


@analytics_bp.get("/overview")
@require_permission("dashboard.read")
def overview(ws_id, member):
    """Dashboard. Numbers cover only what this user may see.

    Customer names and messages need "contacts.read". Analysts and viewers get totals only.
    """
    can_see_customers = has_permission(member.role, "contacts.read")
    can_see_content = has_permission(member.role, "content.read")

    days = parse_int(request.args.get("days"), "Days", default=14, low=1, high=3650)
    platform_filter = (request.args.get("platform") or "").strip().lower()
    campaign_id = parse_int(request.args.get("campaign_id"), "Campaign", default=None)

    cutoff = date.today() - timedelta(days=max(1, days - 1))

    posts_all = visible_rows(Post, ws_id, member, "content.read")
    all_leads = visible_rows(Lead, ws_id, member, "leads.read")
    if campaign_id:
        posts_all = [p for p in posts_all if p.campaign_id == campaign_id]
        all_leads = [l for l in all_leads if l.campaign_id == campaign_id]

    if platform_filter:
        posts_all = [
            p for p in posts_all
            if any(t.social_account and t.social_account.platform == platform_filter for t in p.targets)
        ]

    scheduled_count = sum(1 for p in posts_all if p.status == "scheduled")
    published_count = sum(1 for p in posts_all if p.status == "published")

    contacts = visible_rows(Contact, ws_id, member, "contacts.read")
    contacts_count = len(contacts)
    qualified_count = sum(1 for c in contacts if c.lifecycle_stage == "qualified")
    open_leads = [l for l in all_leads if l.status == "open"]
    won_leads = [l for l in all_leads if l.status == "won"]
    pipeline_value = sum((l.estimated_value or 0) for l in open_leads)
    won_revenue = sum((l.estimated_value or 0) for l in won_leads)

    daily = []
    if can_see_content or has_permission(member.role, "totals.read"):
        daily = (
            AnalyticsDaily.query.filter(
                AnalyticsDaily.workspace_id == ws_id,
                AnalyticsDaily.metric_date >= cutoff,
            )
            .order_by(AnalyticsDaily.metric_date.asc())
            .all()
        )
    total_engagements = sum(d.engagements for d in daily)
    total_impressions = sum(d.impressions for d in daily)

    interactions = visible_rows(Interaction, ws_id, member, "contacts.read")
    recent_interactions = []
    if can_see_customers:
        recent_interactions = sorted(interactions, key=lambda ix: ix.occurred_at, reverse=True)[:6]

    upcoming_posts = []
    if can_see_content:
        upcoming_posts = (
            scoped_query(Post, ws_id, member)
            .filter(Post.status == "scheduled")
            .order_by(Post.scheduled_at.asc())
            .limit(5)
            .all()
        )

    tickets = visible_rows(SupportTicket, ws_id, member, "tickets.read")
    tasks = visible_rows(Task, ws_id, member, "tasks.read")
    conversations = visible_rows(Conversation, ws_id, member, "inbox.read")
    open_tickets = sum(1 for t in tickets if t.status in ("open", "in_progress"))
    pending_tasks = sum(1 for t in tasks if t.status != "done")
    unread_conversations = sum((c.unread_count or 0) for c in conversations)

    top_contact = max(contacts, key=lambda c: c.lead_score or 0, default=None) if can_see_customers else None
    ai_summary = _build_summary(
        member.role, len(open_leads), pipeline_value, qualified_count, top_contact,
        pending_tasks, unread_conversations, open_tickets,
    )

    conversion_rate = round((len(won_leads) / len(all_leads) * 100), 1) if all_leads else 0.0

    return jsonify({
        "kpis": {
            "scheduled_posts": scheduled_count,
            "published_posts": published_count,
            "total_impressions": total_impressions,
            "total_engagements": total_engagements,
            "active_leads": len(open_leads),
            "contacts_count": contacts_count,
            "qualified_leads": qualified_count,
            "won_leads": len(won_leads),
            "won_revenue": round(won_revenue, 2),
            "pipeline_value": round(pipeline_value, 2),
            "conversion_rate": conversion_rate,
            "open_tickets": open_tickets,
            "pending_tasks": pending_tasks,
            "unread_conversations": unread_conversations,
        },
        "ai_summary": ai_summary,
        "daily_trend": [
            {
                "date": d.metric_date.isoformat(),
                "impressions": d.impressions,
                "engagements": d.engagements,
                "new_leads": d.new_leads,
                "conversions": d.conversions,
            }
            for d in daily
        ],
        "recent_signals": [
            {
                "id": ix.id,
                "type": ix.type,
                "content": ix.content,
                "sentiment_label": ix.sentiment_label,
                "contact_id": ix.contact_id,
                "contact_name": ix.contact.full_name if ix.contact else "Unknown",
                "lead_score": ix.contact.lead_score if ix.contact else 0,
                "platform": ix.social_profile.platform if ix.social_profile else "social",
                "handle": ix.social_profile.handle if ix.social_profile else "",
                "occurred_at": ix.occurred_at.isoformat(),
            }
            for ix in recent_interactions
        ],
        "upcoming_posts": [
            {
                "id": p.id,
                "title": p.title,
                "ai_generated": p.ai_generated,
                "scheduled_at": p.scheduled_at.isoformat() if p.scheduled_at else None,
                "platforms": [t.social_account.platform for t in p.targets if t.social_account],
            }
            for p in upcoming_posts
        ],
        "funnel": [
            {"stage": "Interactions", "count": len(interactions)},
            {"stage": "Contacts", "count": contacts_count},
            {"stage": "Active Leads", "count": len(all_leads)},
            {"stage": "Won", "count": len(won_leads)},
        ],
    })


@analytics_bp.get("/modules")
@require_permission("analytics.read")
def module_analytics(ws_id, _member):
    campaigns = Campaign.query.filter_by(workspace_id=ws_id).all()
    leads = Lead.query.filter_by(workspace_id=ws_id).all()
    tickets = SupportTicket.query.filter_by(workspace_id=ws_id).all()
    workflows = AutomationWorkflow.query.filter_by(workspace_id=ws_id).all()
    tasks = Task.query.filter_by(workspace_id=ws_id).all()

    campaign_rows = []
    for c in campaigns:
        c_leads = [l for l in leads if l.campaign_id == c.id]
        val = sum((l.estimated_value or 0) for l in c_leads)
        roi = round(((val - (c.budget or 0)) / c.budget * 100), 1) if (c.budget or 0) > 0 else None
        campaign_rows.append({
            "id": c.id,
            "name": c.name,
            "status": c.status,
            "budget": c.budget or 0,
            "leads": len(c_leads),
            "pipeline_value": round(val, 2),
            "roi_pct": roi,
        })

    return jsonify({
        "campaigns": campaign_rows,
        "support": {
            "total": len(tickets),
            "open": sum(1 for t in tickets if t.status in ("open", "in_progress")),
            "resolved": sum(1 for t in tickets if t.status in ("resolved", "closed")),
        },
        "tasks": {
            "total": len(tasks),
            "done": sum(1 for t in tasks if t.status == "done"),
            "pending": sum(1 for t in tasks if t.status != "done"),
        },
        "automation": {
            "total_workflows": len(workflows),
            "active_workflows": sum(1 for w in workflows if w.is_active),
            "total_runs": sum((w.run_count or 0) for w in workflows),
        },
    })


@analytics_bp.get("/export")
@require_permission("analytics.read")
def export_analytics_csv(ws_id, _member):
    daily = AnalyticsDaily.query.filter_by(workspace_id=ws_id).order_by(AnalyticsDaily.metric_date.asc()).all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["date", "impressions", "engagements", "new_leads", "conversions", "sentiment_avg"])
    for d in daily:
        writer.writerow([d.metric_date.isoformat(), d.impressions, d.engagements, d.new_leads, d.conversions, d.sentiment_avg or ""])
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=nexora_analytics.csv"},
    )


@analytics_bp.get("/reports")
@require_permission("analytics.read")
def list_reports(ws_id, _member):
    reports = Report.query.filter_by(workspace_id=ws_id).order_by(Report.created_at.desc()).all()
    return jsonify({
        "reports": [
            {"id": r.id, "name": r.name, "module": r.module, "config": r.config or {}, "created_at": r.created_at.isoformat()}
            for r in reports
        ]
    })


@analytics_bp.post("/reports")
@require_permission("reports.write")
def save_report(ws_id, member):
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify({"error": "Report name is required"}), 400
    r = Report(
        workspace_id=ws_id,
        name=name,
        module=data.get("module") or "overview",
        config=data.get("config") or {},
        created_by=member.user_id,
    )
    db.session.add(r)
    db.session.commit()
    return jsonify({"report": {"id": r.id, "name": r.name, "module": r.module}}), 201
