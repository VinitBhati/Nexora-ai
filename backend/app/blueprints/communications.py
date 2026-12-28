"""Email Center and Lead Capture Forms blueprint."""
import secrets
from flask import Blueprint, jsonify, request
from app.extensions import db
from app.models import Contact, EmailLog, EmailTemplate, Form, FormSubmission, Lead, PipelineStage
from app.services.automation_engine import trigger_workflows
from app.services.email_service import send_email
from app.security.decorators import require_permission
from app.security.scope import resolve_contact_id, scoped_query
from app.utils.parsing import parse_email, parse_int

comm_bp = Blueprint("communications", __name__, url_prefix="/api")


def _slugify(name: str) -> str:
    base = "".join(c.lower() if c.isalnum() else "-" for c in name).strip("-") or "form"
    return f"{base}-{secrets.token_hex(3)}"


@comm_bp.get("/email/templates")
@require_permission("email.read")
def list_templates(ws_id, _member):
    items = EmailTemplate.query.filter_by(workspace_id=ws_id).order_by(EmailTemplate.created_at.desc()).all()
    return jsonify({
        "templates": [
            {
                "id": t.id,
                "name": t.name,
                "subject": t.subject,
                "body_html": t.body_html,
                "category": t.category,
                "created_at": t.created_at.isoformat(),
            }
            for t in items
        ]
    })


@comm_bp.post("/email/templates")
@require_permission("email.templates")
def create_template(ws_id, member):
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    subject = (data.get("subject") or "").strip()
    body_html = (data.get("body_html") or "").strip()
    if not name or not subject or not body_html:
        return jsonify({"error": "name, subject, and body_html are required"}), 400
    t = EmailTemplate(
        workspace_id=ws_id,
        name=name,
        subject=subject,
        body_html=body_html,
        category=data.get("category") or "outreach",
        created_by=member.user_id,
    )
    db.session.add(t)
    db.session.commit()
    return jsonify({"template": {"id": t.id, "name": t.name, "subject": t.subject}}), 201


@comm_bp.get("/email/logs")
@require_permission("email.read")
def list_email_logs(ws_id, member):
    logs = scoped_query(EmailLog, ws_id, member).order_by(EmailLog.created_at.desc()).limit(50).all()
    return jsonify({
        "logs": [
            {
                "id": l.id,
                "to_email": l.to_email,
                "subject": l.subject,
                "body_preview": l.body_preview,
                "status": l.status,
                "contact_id": l.contact_id,
                "created_at": l.created_at.isoformat(),
            }
            for l in logs
        ]
    })


@comm_bp.post("/email/send")
@require_permission("email.send")
def send_crm_email(ws_id, member):
    data = request.get_json(silent=True) or {}
    to_email = parse_email(data.get("to_email"))
    subject = (data.get("subject") or "").strip()
    body_html = (data.get("body_html") or "").strip()
    if not to_email or not subject or not body_html:
        return jsonify({"error": "to_email, subject, and body_html are required"}), 400

    contact_id = resolve_contact_id(ws_id, member, data.get("contact_id"))
    ok = send_email(to_email, subject, body_html)
    log = EmailLog(
        workspace_id=ws_id,
        contact_id=contact_id,
        template_id=parse_int(data.get("template_id"), "Template", default=None),
        to_email=to_email,
        subject=subject,
        body_preview=body_html[:300],
        status="sent" if ok else "failed",
        sent_by=member.user_id,
    )
    db.session.add(log)
    db.session.commit()
    return jsonify({"id": log.id, "status": log.status}), 201


# --- Lead Capture Forms ---

@comm_bp.get("/forms")
@require_permission("forms.read")
def list_forms(ws_id, _member):
    forms = Form.query.filter_by(workspace_id=ws_id).order_by(Form.created_at.desc()).all()
    return jsonify({
        "forms": [
            {
                "id": f.id,
                "name": f.name,
                "slug": f.slug,
                "description": f.description,
                "fields": f.fields or [],
                "is_active": f.is_active,
                "submission_count": f.submission_count,
                "created_at": f.created_at.isoformat(),
            }
            for f in forms
        ]
    })


@comm_bp.post("/forms")
@require_permission("forms.write")
def create_form(ws_id, member):
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify({"error": "Form name is required"}), 400
    f = Form(
        workspace_id=ws_id,
        name=name,
        slug=_slugify(name),
        description=data.get("description"),
        fields=data.get("fields") or [
            {"name": "full_name", "label": "Full Name", "type": "text", "required": True},
            {"name": "email", "label": "Email", "type": "email", "required": True},
            {"name": "company", "label": "Company", "type": "text", "required": False},
        ],
        is_active=True,
        created_by=member.user_id,
    )
    db.session.add(f)
    db.session.commit()
    return jsonify({"form": {"id": f.id, "name": f.name, "slug": f.slug, "fields": f.fields}}), 201


@comm_bp.get("/forms/<int:form_id>/submissions")
@require_permission("forms.submissions")
def list_form_submissions(ws_id, _member, form_id):
    subs = FormSubmission.query.filter_by(workspace_id=ws_id, form_id=form_id).order_by(FormSubmission.created_at.desc()).all()
    return jsonify({
        "submissions": [
            {"id": s.id, "contact_id": s.contact_id, "data": s.data, "created_at": s.created_at.isoformat()}
            for s in subs
        ]
    })


@comm_bp.post("/forms/public/<slug>/submit")
def submit_public_form(slug):
    """Public form submission endpoint: creates/updates CRM Contact + Lead + FormSubmission."""
    f = Form.query.filter_by(slug=slug, is_active=True).first()
    if not f:
        return jsonify({"error": "Form not found or inactive"}), 404
    data = request.get_json(silent=True) or {}
    full_name = (data.get("full_name") or data.get("name") or "Web Lead").strip()
    email = parse_email(data.get("email"))

    contact = Contact.query.filter_by(workspace_id=f.workspace_id, email=email).first() if email else None
    if not contact:
        contact = Contact(
            workspace_id=f.workspace_id,
            full_name=full_name,
            email=email,
            company=data.get("company"),
            source="web_form",
            lifecycle_stage="lead",
            lead_score=45,
            notes=data.get("notes"),
        )
        db.session.add(contact)
        db.session.flush()

    stage = PipelineStage.query.filter_by(workspace_id=f.workspace_id).order_by(PipelineStage.position.asc()).first()
    lead_id = None
    if stage:
        lead = Lead(
            workspace_id=f.workspace_id,
            contact_id=contact.id,
            stage_id=stage.id,
            title=f"{full_name} — {f.name}",
            estimated_value=1000.0,
            source="web_form",
            assigned_to=contact.assigned_to,
            status="open",
        )
        db.session.add(lead)
        db.session.flush()
        lead_id = lead.id

    sub = FormSubmission(workspace_id=f.workspace_id, form_id=f.id, contact_id=contact.id, data=data)
    f.submission_count = (f.submission_count or 0) + 1
    db.session.add(sub)
    trigger_workflows(
        f.workspace_id,
        "lead_created",
        {"contact_id": contact.id, "contact_name": contact.full_name, "lead_id": lead_id, "lead_score": contact.lead_score, "source": "web_form", "assigned_to": contact.assigned_to},
    )
    db.session.commit()
    return jsonify({"message": "Thank you! Your submission has been received.", "submission_id": sub.id}), 201
