"""Customer Support & Ticketing blueprint with AI classification and reply drafting."""
import secrets
from datetime import datetime, timedelta, timezone
from flask import Blueprint, jsonify, request
from app.extensions import db
from app.models import SupportTicket, TicketComment, User
from app.services.ai_service import triage_ticket
from app.security.decorators import require_permission
from app.security.scope import find_visible, resolve_assignee, resolve_contact_id, scoped_query

tickets_bp = Blueprint("tickets", __name__, url_prefix="/api/tickets")


def _serialize_ticket(t: SupportTicket, include_comments: bool = False) -> dict:
    data = {
        "id": t.id,
        "ticket_code": t.ticket_code,
        "contact_id": t.contact_id,
        "contact_name": t.contact.full_name if t.contact else None,
        "subject": t.subject,
        "description": t.description,
        "category": t.category,
        "priority": t.priority,
        "status": t.status,
        "assigned_to": t.assigned_to,
        "sla_due_at": t.sla_due_at.isoformat() if t.sla_due_at else None,
        "resolution_notes": t.resolution_notes,
        "ai_summary": t.ai_summary,
        "sentiment_label": t.sentiment_label,
        "created_at": t.created_at.isoformat(),
    }
    if include_comments:
        data["comments"] = [
            {
                "id": cm.id,
                "author_name": cm.author_name,
                "body": cm.body,
                "is_internal": cm.is_internal,
                "created_at": cm.created_at.isoformat(),
            }
            for cm in t.comments
        ]
    return data


@tickets_bp.get("")
@require_permission("tickets.read")
def list_tickets(ws_id, member):
    status = request.args.get("status")
    priority = request.args.get("priority")
    query = scoped_query(SupportTicket, ws_id, member)
    if status:
        query = query.filter_by(status=status)
    if priority:
        query = query.filter_by(priority=priority)
    tickets = query.order_by(SupportTicket.created_at.desc()).all()
    return jsonify({"tickets": [_serialize_ticket(t) for t in tickets]})


@tickets_bp.post("")
@require_permission("tickets.write")
def create_ticket(ws_id, member):
    data = request.get_json(silent=True) or {}
    subject = (data.get("subject") or "").strip()
    description = (data.get("description") or "").strip()
    if not subject or not description:
        return jsonify({"error": "Subject and description are required"}), 400

    ai_info = triage_ticket(subject, description)
    count = SupportTicket.query.filter_by(workspace_id=ws_id).count()
    code = f"TKT-{1001 + count}"

    t = SupportTicket(
        workspace_id=ws_id,
        ticket_code=code,
        contact_id=resolve_contact_id(ws_id, member, data.get("contact_id")),
        subject=subject,
        description=description,
        category=data.get("category") or ai_info["category"],
        priority=data.get("priority") or ai_info["priority"],
        status="open",
        assigned_to=member.user_id,
        sla_due_at=datetime.now(timezone.utc) + timedelta(hours=24),
        ai_summary=ai_info["ai_summary"],
        sentiment_label=ai_info["sentiment_label"],
    )
    db.session.add(t)
    db.session.commit()
    return jsonify({"ticket": _serialize_ticket(t, include_comments=True), "ai_draft_reply": ai_info["draft_reply"]}), 201


@tickets_bp.get("/<int:ticket_id>")
@require_permission("tickets.read")
def get_ticket(ws_id, member, ticket_id):
    t = find_visible(SupportTicket, ws_id, member, ticket_id)
    if not t:
        return jsonify({"error": "Ticket not found"}), 404
    return jsonify({"ticket": _serialize_ticket(t, include_comments=True)})


@tickets_bp.patch("/<int:ticket_id>")
@require_permission("tickets.write")
def update_ticket(ws_id, member, ticket_id):
    t = find_visible(SupportTicket, ws_id, member, ticket_id)
    if not t:
        return jsonify({"error": "Ticket not found"}), 404
    data = request.get_json(silent=True) or {}
    if "assigned_to" in data:
        t.assigned_to = resolve_assignee(ws_id, member, data["assigned_to"], "tickets.read")
    for field in ("status", "priority", "category", "resolution_notes"):
        if field in data:
            setattr(t, field, data[field])
    db.session.commit()
    return jsonify({"ticket": _serialize_ticket(t, include_comments=True)})


@tickets_bp.post("/<int:ticket_id>/comments")
@require_permission("tickets.write")
def add_comment(ws_id, member, ticket_id):
    t = find_visible(SupportTicket, ws_id, member, ticket_id)
    if not t:
        return jsonify({"error": "Ticket not found"}), 404
    data = request.get_json(silent=True) or {}
    body = (data.get("body") or "").strip()
    if not body:
        return jsonify({"error": "Comment body is required"}), 400
    user = User.query.get(member.user_id)
    cm = TicketComment(
        workspace_id=ws_id,
        ticket_id=t.id,
        author_id=member.user_id,
        author_name=user.name if user else "Agent",
        body=body,
        is_internal=bool(data.get("is_internal", False)),
    )
    db.session.add(cm)
    db.session.commit()
    return jsonify({"ticket": _serialize_ticket(t, include_comments=True)}), 201
