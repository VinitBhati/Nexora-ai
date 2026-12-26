"""Unified Social Inbox blueprint: conversations, messages, internal notes, and convert-to-lead."""
from datetime import datetime, timezone
from flask import Blueprint, jsonify, request
from app.extensions import db
from app.models import Contact, Conversation, Lead, Message, PipelineStage, User
from app.services.ai_service import analyze_sentiment, generate_smart_reply
from app.security.decorators import require_permission
from app.security.scope import (
    default_assignee,
    find_visible,
    resolve_assignee,
    resolve_contact_id,
    scoped_query,
)

inbox_bp = Blueprint("inbox", __name__, url_prefix="/api/inbox")


def _serialize_conversation(conv: Conversation, include_messages: bool = False) -> dict:
    data = {
        "id": conv.id,
        "platform": conv.platform,
        "subject": conv.subject,
        "status": conv.status,
        "priority": conv.priority,
        "assigned_to": conv.assigned_to,
        "unread_count": conv.unread_count,
        "tags": conv.tags or [],
        "sentiment_label": conv.sentiment_label,
        "last_message_at": conv.last_message_at.isoformat(),
        "contact": {
            "id": conv.contact.id,
            "full_name": conv.contact.full_name,
            "email": conv.contact.email,
            "company": conv.contact.company,
            "lead_score": conv.contact.lead_score,
        } if conv.contact else None,
        "last_message": conv.messages[-1].body if conv.messages else "",
    }
    if include_messages:
        data["messages"] = [
            {
                "id": m.id,
                "sender_type": m.sender_type,
                "sender_name": m.sender_name,
                "body": m.body,
                "is_internal_note": m.is_internal_note,
                "sentiment_label": m.sentiment_label,
                "created_at": m.created_at.isoformat(),
            }
            for m in conv.messages
        ]
    return data


@inbox_bp.get("/conversations")
@require_permission("inbox.read")
def list_conversations(ws_id, member):
    platform = request.args.get("platform")
    status = request.args.get("status")
    q = (request.args.get("q") or "").strip().lower()

    query = scoped_query(Conversation, ws_id, member)
    if platform:
        query = query.filter_by(platform=platform)
    if status:
        query = query.filter_by(status=status)

    convs = query.order_by(Conversation.last_message_at.desc()).all()
    if q:
        convs = [
            c for c in convs
            if q in (c.subject or "").lower()
            or (c.contact and q in (c.contact.full_name or "").lower())
        ]
    return jsonify({"conversations": [_serialize_conversation(c) for c in convs]})


@inbox_bp.get("/conversations/<int:conv_id>")
@require_permission("inbox.read")
def get_conversation(ws_id, member, conv_id):
    conv = find_visible(Conversation, ws_id, member, conv_id)
    if not conv:
        return jsonify({"error": "Conversation not found"}), 404
    if conv.unread_count > 0:
        conv.unread_count = 0
        db.session.commit()
    return jsonify({"conversation": _serialize_conversation(conv, include_messages=True)})


@inbox_bp.post("/conversations")
@require_permission("inbox.write")
def create_conversation(ws_id, member):
    data = request.get_json(silent=True) or {}
    subject = (data.get("subject") or "").strip() or "New Conversation"
    body = (data.get("body") or "").strip()
    platform = (data.get("platform") or "instagram").lower()
    contact_id = data.get("contact_id")

    sentiment = analyze_sentiment(body) if body else {"label": "neutral"}
    conv = Conversation(
        workspace_id=ws_id,
        contact_id=resolve_contact_id(ws_id, member, contact_id),
        assigned_to=default_assignee(member),
        platform=platform,
        subject=subject,
        status="open",
        priority=data.get("priority") or "normal",
        unread_count=1,
        sentiment_label=sentiment["label"],
        last_message_at=datetime.now(timezone.utc),
    )
    db.session.add(conv)
    db.session.flush()

    if body:
        sender_name = data.get("sender_name") or "Customer"
        db.session.add(
            Message(
                workspace_id=ws_id,
                conversation_id=conv.id,
                sender_type="customer",
                sender_name=sender_name,
                body=body,
                sentiment_label=sentiment["label"],
            )
        )
    db.session.commit()
    return jsonify({"conversation": _serialize_conversation(conv, include_messages=True)}), 201


@inbox_bp.post("/conversations/<int:conv_id>/messages")
@require_permission("inbox.write")
def send_message(ws_id, member, conv_id):
    conv = find_visible(Conversation, ws_id, member, conv_id)
    if not conv:
        return jsonify({"error": "Conversation not found"}), 404
    data = request.get_json(silent=True) or {}
    body = (data.get("body") or "").strip()
    if not body:
        return jsonify({"error": "Message body is required"}), 400

    user = User.query.get(member.user_id)
    is_internal = bool(data.get("is_internal_note", False))
    msg = Message(
        workspace_id=ws_id,
        conversation_id=conv.id,
        sender_type="agent",
        sender_id=member.user_id,
        sender_name=user.name if user else "Agent",
        body=body,
        is_internal_note=is_internal,
    )
    conv.last_message_at = datetime.now(timezone.utc)
    conv.unread_count = 0
    db.session.add(msg)
    db.session.commit()
    return jsonify({"conversation": _serialize_conversation(conv, include_messages=True)}), 201


@inbox_bp.patch("/conversations/<int:conv_id>")
@require_permission("inbox.write")
def update_conversation(ws_id, member, conv_id):
    conv = find_visible(Conversation, ws_id, member, conv_id)
    if not conv:
        return jsonify({"error": "Conversation not found"}), 404
    data = request.get_json(silent=True) or {}
    if "assigned_to" in data:
        conv.assigned_to = resolve_assignee(ws_id, member, data["assigned_to"], "inbox.read")
    for field in ("status", "priority", "tags"):
        if field in data:
            setattr(conv, field, data[field])
    db.session.commit()
    return jsonify({"conversation": _serialize_conversation(conv, include_messages=True)})


@inbox_bp.post("/conversations/<int:conv_id>/ai-suggest")
@require_permission("inbox.write")
def ai_suggest_reply(ws_id, member, conv_id):
    conv = find_visible(Conversation, ws_id, member, conv_id)
    if not conv:
        return jsonify({"error": "Conversation not found"}), 404
    customer_msgs = [m for m in conv.messages if m.sender_type == "customer" and not m.is_internal_note]
    last_text = customer_msgs[-1].body if customer_msgs else conv.subject
    name = conv.contact.full_name if conv.contact else "there"
    return jsonify(generate_smart_reply(last_text, contact_name=name))


@inbox_bp.post("/conversations/<int:conv_id>/convert-lead")
@require_permission("inbox.convert_lead")
def convert_to_lead(ws_id, member, conv_id):
    conv = find_visible(Conversation, ws_id, member, conv_id)
    if not conv:
        return jsonify({"error": "Conversation not found"}), 404

    contact = conv.contact
    if not contact:
        contact = Contact(
            workspace_id=ws_id,
            full_name=conv.subject[:80] or "Social Prospect",
            source=conv.platform,
            lifecycle_stage="lead",
            lead_score=55,
        )
        db.session.add(contact)
        db.session.flush()
        conv.contact_id = contact.id

    stage = PipelineStage.query.filter_by(workspace_id=ws_id).order_by(PipelineStage.position.asc()).first()
    if not stage:
        return jsonify({"error": "No pipeline stages configured"}), 400

    lead = Lead(
        workspace_id=ws_id,
        contact_id=contact.id,
        stage_id=stage.id,
        title=f"{contact.full_name} — {conv.platform.capitalize()} Inquiry",
        estimated_value=1500.0,
        source=conv.platform,
        assigned_to=contact.assigned_to or member.user_id,
        status="open",
    )
    db.session.add(lead)
    db.session.commit()
    return jsonify({"lead_id": lead.id, "contact_id": contact.id}), 201
