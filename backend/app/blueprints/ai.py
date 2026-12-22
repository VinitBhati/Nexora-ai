"""AI services blueprint: Content Studio, Optimizer, Smart Reply, Lead Scoring, Ticket Triage, and Nexora AI Brain."""
from datetime import date, timedelta
from flask import Blueprint, jsonify, request
from app.extensions import db
from app.models import AIGeneration, Contact, Lead, Notification, Task
from app.services.ai_service import (
    brain_chat,
    generate_post_content,
    generate_smart_reply,
    rewrite_content,
    score_lead_explainable,
    triage_ticket,
)
from app.utils.auth_helpers import require_workspace_role

ai_bp = Blueprint("ai", __name__, url_prefix="/api/ai")


@ai_bp.post("/generate-content")
@require_workspace_role("editor")
def generate_content(ws_id, member):
    data = request.get_json(silent=True) or {}
    prompt = (data.get("prompt") or "").strip()
    tone = data.get("tone") or "professional"
    platform = data.get("platform") or "linkedin"
    if not prompt:
        return jsonify({"error": "Prompt is required"}), 400

    result = generate_post_content(prompt=prompt, tone=tone, platform=platform)
    log = AIGeneration(
        workspace_id=ws_id,
        user_id=member.user_id,
        feature_type="content_gen",
        prompt=prompt,
        output_text=result["content"],
        provider=result["provider"],
        model=result["model"],
        accepted=True,
    )
    db.session.add(log)
    db.session.commit()
    return jsonify(result)


@ai_bp.post("/rewrite")
@require_workspace_role("editor")
def rewrite_post(ws_id, member):
    data = request.get_json(silent=True) or {}
    content = (data.get("content") or "").strip()
    if not content:
        return jsonify({"error": "Content is required"}), 400
    result = rewrite_content(
        content=content,
        instruction=data.get("instruction") or "Make it more engaging",
        platform=data.get("platform") or "linkedin",
        tone=data.get("tone") or "professional",
    )
    db.session.add(
        AIGeneration(
            workspace_id=ws_id,
            user_id=member.user_id,
            feature_type="optimizer",
            prompt=content[:500],
            output_text=result["content"],
            provider=result["provider"],
            model=result["model"],
            accepted=True,
        )
    )
    db.session.commit()
    return jsonify(result)


@ai_bp.post("/smart-reply")
@require_workspace_role("editor")
def smart_reply(ws_id, member):
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    contact_name = data.get("contact_name") or "there"
    if not text:
        return jsonify({"error": "Interaction text is required"}), 400

    result = generate_smart_reply(text, contact_name=contact_name)
    db.session.add(
        AIGeneration(
            workspace_id=ws_id,
            user_id=member.user_id,
            feature_type="smart_reply",
            prompt=text,
            output_text=result["reply"],
            provider=result["provider"],
            model=result.get("model", "nexora-smart-reply-v1"),
            accepted=True,
        )
    )
    db.session.commit()
    return jsonify(result)


@ai_bp.get("/lead-score/<int:contact_id>")
@require_workspace_role("viewer")
def explain_lead_score(ws_id, _member, contact_id):
    c = Contact.query.filter_by(id=contact_id, workspace_id=ws_id).first()
    if not c:
        return jsonify({"error": "Contact not found"}), 404
    leads = Lead.query.filter_by(workspace_id=ws_id, contact_id=c.id).all()
    result = score_lead_explainable(c, c.interactions, leads)
    return jsonify(result)


@ai_bp.post("/ticket-triage")
@require_workspace_role("viewer")
def ai_ticket_triage(_ws_id, _member):
    data = request.get_json(silent=True) or {}
    subject = data.get("subject") or ""
    description = data.get("description") or ""
    if not subject and not description:
        return jsonify({"error": "subject or description required"}), 400
    return jsonify(triage_ticket(subject, description))


@ai_bp.post("/brain/chat")
@require_workspace_role("viewer")
def ai_brain_chat(ws_id, member):
    data = request.get_json(silent=True) or {}
    question = (data.get("question") or "").strip()
    if not question:
        return jsonify({"error": "question is required"}), 400
    result = brain_chat(ws_id, question)
    db.session.add(
        AIGeneration(
            workspace_id=ws_id,
            user_id=member.user_id,
            feature_type="brain_chat",
            prompt=question,
            output_text=result["answer"],
            provider=result["provider"],
            model=result["model"],
            accepted=True,
        )
    )
    db.session.commit()
    return jsonify(result)


@ai_bp.post("/brain/execute")
@require_workspace_role("editor")
def ai_brain_execute(ws_id, member):
    """Execute a confirmed AI-proposed action."""
    data = request.get_json(silent=True) or {}
    action_type = data.get("type")
    payload = data.get("payload") or {}
    if action_type == "create_task":
        title = (payload.get("title") or "AI Follow-Up Task").strip()
        task = Task(
            workspace_id=ws_id,
            title=title,
            description="Created via Nexora AI Brain confirmation.",
            priority=payload.get("priority") or "high",
            status="todo",
            due_date=date.today() + timedelta(days=1),
            assigned_to=member.user_id,
            created_by=member.user_id,
            contact_id=payload.get("contact_id"),
        )
        db.session.add(task)
        db.session.add(
            Notification(
                workspace_id=ws_id,
                user_id=member.user_id,
                title="AI Task Created",
                message=title,
                type="ai",
                link="/operations/tasks",
            )
        )
        db.session.commit()
        return jsonify({"message": f"Task '{title}' created", "task_id": task.id}), 201
    return jsonify({"error": "Unsupported action type"}), 400
