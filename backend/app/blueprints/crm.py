"""Unified CRM blueprint: contacts, Customer 360, companies, interactions, pipeline stages, and leads."""
import csv
import io
from flask import Blueprint, Response, jsonify, request
from app.extensions import db
from app.models import (
    Campaign,
    Company,
    Contact,
    Conversation,
    EmailLog,
    Interaction,
    Lead,
    PipelineStage,
    SocialProfile,
    SupportTicket,
    Task,
)
from app.services.ai_service import analyze_sentiment, score_lead_explainable
from app.services.automation_engine import trigger_workflows
from app.security.decorators import require_permission
from app.security.scope import (
    default_assignee,
    find_visible,
    resolve_assignee,
    resolve_campaign_id,
    resolve_company_id,
    resolve_stage_id,
    scoped_query,
)
from app.utils.auth_helpers import log_audit_event
from app.utils.parsing import InputError, parse_email, parse_int, parse_number

crm_bp = Blueprint("crm", __name__, url_prefix="/api/crm")


def _serialize_contact(c: Contact, include_interactions: bool = False) -> dict:
    data = {
        "id": c.id,
        "full_name": c.full_name,
        "email": c.email,
        "phone": c.phone,
        "company": c.company,
        "company_id": c.company_id,
        "assigned_to": c.assigned_to,
        "source": c.source,
        "lifecycle_stage": c.lifecycle_stage,
        "lead_score": c.lead_score,
        "sentiment_avg": c.sentiment_avg,
        "tags": c.tags or [],
        "custom_fields": c.custom_fields or {},
        "communication_pref": c.communication_pref or "email",
        "churn_risk": c.churn_risk or "low",
        "notes": c.notes,
        "created_at": c.created_at.isoformat(),
        "social_profiles": [
            {
                "id": sp.id,
                "platform": sp.platform,
                "handle": sp.handle,
                "display_name": sp.display_name,
            }
            for sp in c.social_profiles
        ],
    }
    if include_interactions:
        data["interactions"] = [
            {
                "id": ix.id,
                "type": ix.type,
                "direction": ix.direction,
                "content": ix.content,
                "sentiment_label": ix.sentiment_label,
                "sentiment_score": ix.sentiment_score,
                "platform": ix.social_profile.platform if ix.social_profile else "email",
                "handle": ix.social_profile.handle if ix.social_profile else c.email,
                "occurred_at": ix.occurred_at.isoformat(),
            }
            for ix in c.interactions
        ]
    return data


@crm_bp.get("/contacts")
@require_permission("contacts.read")
def list_contacts(ws_id, member):
    q = (request.args.get("q") or "").strip().lower()
    stage = request.args.get("lifecycle_stage")
    tag = (request.args.get("tag") or "").strip().lower()
    query = scoped_query(Contact, ws_id, member)
    if stage:
        query = query.filter_by(lifecycle_stage=stage)
    contacts = query.order_by(Contact.lead_score.desc(), Contact.created_at.desc()).all()
    if q:
        contacts = [
            c for c in contacts
            if q in (c.full_name or "").lower()
            or q in (c.email or "").lower()
            or q in (c.company or "").lower()
        ]
    if tag:
        contacts = [c for c in contacts if any(tag == str(t).lower() for t in (c.tags or []))]
    return jsonify({"contacts": [_serialize_contact(c) for c in contacts]})


@crm_bp.post("/contacts")
@require_permission("contacts.write")
def create_contact(ws_id, member):
    data = request.get_json(silent=True) or {}
    full_name = (data.get("full_name") or "").strip()
    if not full_name:
        return jsonify({"error": "full_name is required"}), 400

    email = parse_email(data.get("email"))
    if email and Contact.query.filter_by(workspace_id=ws_id, email=email).first():
        return jsonify({"error": f"Duplicate contact with email {email} already exists"}), 409

    company_name = (data.get("company") or "").strip() or None
    company_id = resolve_company_id(ws_id, member, data.get("company_id"))
    if company_name and not company_id:
        comp = Company.query.filter_by(workspace_id=ws_id, name=company_name).first()
        if comp:
            company_id = comp.id

    assigned_to = default_assignee(member)
    if data.get("assigned_to"):
        assigned_to = resolve_assignee(ws_id, member, data["assigned_to"], "contacts.read")

    contact = Contact(
        workspace_id=ws_id,
        assigned_to=assigned_to,
        company_id=company_id,
        full_name=full_name,
        email=email,
        phone=data.get("phone"),
        company=company_name,
        source=data.get("source") or "manual",
        lifecycle_stage=data.get("lifecycle_stage") or "lead",
        lead_score=parse_int(data.get("lead_score") or 20, "Lead score", high=100),
        tags=data.get("tags") or [],
        custom_fields=data.get("custom_fields") or {},
        communication_pref=data.get("communication_pref") or "email",
        notes=data.get("notes"),
    )
    db.session.add(contact)
    db.session.flush()

    handle = (data.get("social_handle") or "").strip()
    platform = (data.get("social_platform") or "").strip().lower()
    if handle and platform in {"instagram", "facebook", "linkedin", "x"}:
        db.session.add(
            SocialProfile(
                workspace_id=ws_id,
                contact_id=contact.id,
                platform=platform,
                platform_user_id=f"manual_{platform}_{contact.id}",
                handle=handle,
                display_name=full_name,
            )
        )

    log_audit_event(ws_id, member.user_id, "contact.created", "contact", contact.id, {"name": full_name})
    db.session.commit()
    return jsonify({"contact": _serialize_contact(contact, include_interactions=True)}), 201


@crm_bp.get("/contacts/<int:contact_id>")
@require_permission("contacts.read")
def get_contact(ws_id, member, contact_id):
    c = find_visible(Contact, ws_id, member, contact_id)
    if not c:
        return jsonify({"error": "Contact not found"}), 404
    return jsonify({"contact": _serialize_contact(c, include_interactions=True)})


@crm_bp.patch("/contacts/<int:contact_id>")
@require_permission("contacts.write")
def update_contact(ws_id, member, contact_id):
    c = find_visible(Contact, ws_id, member, contact_id)
    if not c:
        return jsonify({"error": "Contact not found"}), 404
    data = request.get_json(silent=True) or {}
    for field in ("full_name", "phone", "company", "source", "lifecycle_stage", "notes", "communication_pref", "churn_risk"):
        if field in data:
            setattr(c, field, data[field])
    if "email" in data:
        c.email = parse_email(data["email"])
    if "lead_score" in data:
        c.lead_score = parse_int(data["lead_score"], "Lead score", high=100)
    if "tags" in data:
        c.tags = data["tags"] or []
    if "custom_fields" in data:
        c.custom_fields = data["custom_fields"] or {}
    if "company_id" in data:
        c.company_id = resolve_company_id(ws_id, member, data["company_id"])
    if "assigned_to" in data:
        c.assigned_to = resolve_assignee(ws_id, member, data["assigned_to"], "contacts.read")
        # Open deals move together with the customer, so the new person sees both.
        Lead.query.filter_by(workspace_id=ws_id, contact_id=c.id, status="open").update({"assigned_to": c.assigned_to})
    log_audit_event(ws_id, member.user_id, "contact.updated", "contact", c.id, {})
    db.session.commit()
    return jsonify({"contact": _serialize_contact(c, include_interactions=True)})


@crm_bp.delete("/contacts/<int:contact_id>")
@require_permission("contacts.delete")
def delete_contact(ws_id, member, contact_id):
    c = find_visible(Contact, ws_id, member, contact_id)
    if not c:
        return jsonify({"error": "Contact not found"}), 404
    Lead.query.filter_by(contact_id=c.id, workspace_id=ws_id).delete()
    db.session.delete(c)
    log_audit_event(ws_id, member.user_id, "contact.deleted", "contact", contact_id, {})
    db.session.commit()
    return jsonify({"message": "Contact deleted"})


@crm_bp.get("/contacts/<int:contact_id>/360")
@require_permission("contacts.read")
def get_contact_360(ws_id, member, contact_id):
    c = find_visible(Contact, ws_id, member, contact_id)
    if not c:
        return jsonify({"error": "Contact not found"}), 404

    # The user may see this customer, so they get the customer's full history,
    # including work done by other team members.
    leads = Lead.query.filter_by(workspace_id=ws_id, contact_id=c.id).all()
    conversations = Conversation.query.filter_by(workspace_id=ws_id, contact_id=c.id).order_by(Conversation.last_message_at.desc()).all()
    tickets = SupportTicket.query.filter_by(workspace_id=ws_id, contact_id=c.id).order_by(SupportTicket.created_at.desc()).all()
    tasks = Task.query.filter_by(workspace_id=ws_id, contact_id=c.id).order_by(Task.created_at.desc()).all()
    emails = EmailLog.query.filter_by(workspace_id=ws_id, contact_id=c.id).order_by(EmailLog.created_at.desc()).all()
    company = Company.query.filter_by(id=c.company_id, workspace_id=ws_id).first() if c.company_id else None

    ai_intel = score_lead_explainable(c, c.interactions, leads)

    return jsonify({
        "contact": _serialize_contact(c, include_interactions=True),
        "company": {
            "id": company.id,
            "name": company.name,
            "industry": company.industry,
            "size": company.size,
            "website": company.website,
        } if company else None,
        "leads": [
            {
                "id": l.id,
                "title": l.title,
                "estimated_value": l.estimated_value,
                "status": l.status,
                "stage_name": l.stage.name if l.stage else None,
                "created_at": l.created_at.isoformat(),
            }
            for l in leads
        ],
        "conversations": [
            {
                "id": conv.id,
                "platform": conv.platform,
                "subject": conv.subject,
                "status": conv.status,
                "last_message_at": conv.last_message_at.isoformat(),
            }
            for conv in conversations
        ],
        "tickets": [
            {
                "id": tk.id,
                "ticket_code": tk.ticket_code,
                "subject": tk.subject,
                "status": tk.status,
                "priority": tk.priority,
            }
            for tk in tickets
        ],
        "tasks": [
            {
                "id": t.id,
                "title": t.title,
                "status": t.status,
                "priority": t.priority,
                "due_date": t.due_date.isoformat() if t.due_date else None,
            }
            for t in tasks
        ],
        "emails": [
            {
                "id": e.id,
                "subject": e.subject,
                "status": e.status,
                "created_at": e.created_at.isoformat(),
            }
            for e in emails
        ],
        "ai_intelligence": ai_intel,
    })


@crm_bp.get("/contacts/export")
@require_permission("contacts.export")
def export_contacts_csv(ws_id, member):
    contacts = scoped_query(Contact, ws_id, member).order_by(Contact.created_at.desc()).all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["id", "full_name", "email", "phone", "company", "source", "lifecycle_stage", "lead_score"])
    for c in contacts:
        writer.writerow([c.id, c.full_name, c.email or "", c.phone or "", c.company or "", c.source, c.lifecycle_stage, c.lead_score])
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=nexora_contacts.csv"},
    )


@crm_bp.post("/contacts/import")
@require_permission("contacts.write")
def import_contacts(ws_id, member):
    data = request.get_json(silent=True) or {}
    rows = data.get("contacts") or []
    created = 0
    skipped = 0
    for row in rows:
        name = (row.get("full_name") or "").strip()
        try:
            email = parse_email(row.get("email"))
            lead_score = parse_int(row.get("lead_score") or 25, "Lead score", high=100)
        except InputError:  # one bad row must not stop the whole import
            skipped += 1
            continue
        if not name:
            skipped += 1
            continue
        if email and Contact.query.filter_by(workspace_id=ws_id, email=email).first():
            skipped += 1
            continue
        db.session.add(
            Contact(
                workspace_id=ws_id,
                assigned_to=default_assignee(member),
                full_name=name,
                email=email,
                phone=row.get("phone"),
                company=row.get("company"),
                source=row.get("source") or "import",
                lifecycle_stage=row.get("lifecycle_stage") or "lead",
                lead_score=lead_score,
            )
        )
        created += 1
    db.session.commit()
    return jsonify({"created": created, "skipped": skipped}), 201


@crm_bp.post("/contacts/<int:contact_id>/interactions")
@require_permission("contacts.write")
def add_interaction(ws_id, member, contact_id):
    c = find_visible(Contact, ws_id, member, contact_id)
    if not c:
        return jsonify({"error": "Contact not found"}), 404

    data = request.get_json(silent=True) or {}
    content = (data.get("content") or "").strip()
    if not content:
        return jsonify({"error": "Interaction content is required"}), 400

    sentiment = analyze_sentiment(content)
    sp = c.social_profiles[0] if c.social_profiles else None

    ix = Interaction(
        workspace_id=ws_id,
        contact_id=c.id,
        social_profile_id=sp.id if sp else None,
        type=data.get("type") or "comment",
        direction=data.get("direction") or "inbound",
        content=content,
        sentiment_label=sentiment["label"],
        sentiment_score=sentiment["score"],
    )
    db.session.add(ix)

    delta = 12 if sentiment["label"] == "positive" else (5 if sentiment["label"] == "neutral" else 2)
    c.lead_score = min(100, (c.lead_score or 0) + delta)
    scores = [i.sentiment_score for i in c.interactions if i.sentiment_score is not None] + [sentiment["score"]]
    c.sentiment_avg = round(sum(scores) / len(scores), 2)

    db.session.commit()
    return jsonify({"contact": _serialize_contact(c, include_interactions=True)}), 201


@crm_bp.get("/companies")
@require_permission("companies.read")
def list_companies(ws_id, member):
    companies = scoped_query(Company, ws_id, member).order_by(Company.name.asc()).all()
    results = []
    for comp in companies:
        cnt = scoped_query(Contact, ws_id, member).filter(Contact.company_id == comp.id).count()
        results.append({
            "id": comp.id,
            "name": comp.name,
            "domain": comp.domain,
            "industry": comp.industry,
            "size": comp.size,
            "phone": comp.phone,
            "website": comp.website,
            "notes": comp.notes,
            "contacts_count": cnt,
            "created_at": comp.created_at.isoformat(),
        })
    return jsonify({"companies": results})


@crm_bp.post("/companies")
@require_permission("companies.write")
def create_company(ws_id, member):
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify({"error": "Company name is required"}), 400
    comp = Company(
        workspace_id=ws_id,
        name=name,
        domain=data.get("domain"),
        industry=data.get("industry"),
        size=data.get("size"),
        phone=data.get("phone"),
        website=data.get("website"),
        owner_id=member.user_id,
        notes=data.get("notes"),
    )
    db.session.add(comp)
    db.session.commit()
    return jsonify({"company": {"id": comp.id, "name": comp.name, "industry": comp.industry}}), 201


@crm_bp.delete("/companies/<int:company_id>")
@require_permission("companies.delete")
def delete_company(ws_id, member, company_id):
    comp = find_visible(Company, ws_id, member, company_id)
    if not comp:
        return jsonify({"error": "Company not found"}), 404
    db.session.delete(comp)
    db.session.commit()
    return jsonify({"message": "Company deleted"})


@crm_bp.get("/pipeline")
@require_permission("leads.read")
def get_pipeline(ws_id, member):
    stages = PipelineStage.query.filter_by(workspace_id=ws_id).order_by(PipelineStage.position.asc()).all()
    leads = scoped_query(Lead, ws_id, member).order_by(Lead.created_at.desc()).all()
    campaigns = {c.id: c.name for c in Campaign.query.filter_by(workspace_id=ws_id).all()}
    return jsonify({
        "stages": [
            {"id": s.id, "name": s.name, "position": s.position, "color": s.color}
            for s in stages
        ],
        "leads": [
            {
                "id": l.id,
                "title": l.title,
                "stage_id": l.stage_id,
                "estimated_value": l.estimated_value,
                "probability": l.probability or 25,
                "source": l.source or "manual",
                "campaign_id": l.campaign_id,
                "campaign_name": campaigns.get(l.campaign_id),
                "expected_close_date": l.expected_close_date.isoformat() if l.expected_close_date else None,
                "status": l.status,
                "assigned_to": l.assigned_to,
                "notes": l.notes,
                "contact": {
                    "id": l.contact.id,
                    "full_name": l.contact.full_name,
                    "company": l.contact.company,
                    "lead_score": l.contact.lead_score,
                    "platforms": [sp.platform for sp in l.contact.social_profiles],
                } if l.contact else None,
            }
            for l in leads
        ],
    })


@crm_bp.post("/pipeline/stages")
@require_permission("pipeline.manage")
def create_stage(ws_id, member):
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify({"error": "Stage name is required"}), 400
    max_pos = db.session.query(db.func.max(PipelineStage.position)).filter_by(workspace_id=ws_id).scalar()
    stage = PipelineStage(
        workspace_id=ws_id,
        name=name,
        position=(max_pos or 0) + 1,
        color=data.get("color") or "#6366F1",
    )
    db.session.add(stage)
    db.session.commit()
    return jsonify({"stage": {"id": stage.id, "name": stage.name, "position": stage.position, "color": stage.color}}), 201


@crm_bp.post("/leads")
@require_permission("leads.write")
def create_lead(ws_id, member):
    data = request.get_json(silent=True) or {}
    contact_id = data.get("contact_id")
    stage_id = data.get("stage_id")
    title = (data.get("title") or "").strip()
    if not contact_id or not stage_id or not title:
        return jsonify({"error": "contact_id, stage_id, and title are required"}), 400

    contact = find_visible(Contact, ws_id, member, parse_int(contact_id, "Customer"))
    if not contact:
        return jsonify({"error": "Contact not found"}), 404

    # The deal goes to the person who looks after this customer.
    if data.get("assigned_to"):
        assigned_to = resolve_assignee(ws_id, member, data["assigned_to"], "leads.read")
    else:
        assigned_to = contact.assigned_to or member.user_id

    lead = Lead(
        workspace_id=ws_id,
        contact_id=contact.id,
        stage_id=resolve_stage_id(ws_id, stage_id),
        campaign_id=resolve_campaign_id(ws_id, data.get("campaign_id")),
        title=title,
        estimated_value=parse_number(data.get("estimated_value"), "Deal value"),
        probability=parse_int(data.get("probability") or 25, "Probability", high=100),
        source=data.get("source") or contact.source or "manual",
        assigned_to=assigned_to,
        notes=data.get("notes"),
        status="open",
    )
    db.session.add(lead)
    db.session.flush()

    trigger_workflows(
        ws_id,
        "lead_created",
        {
            "lead_id": lead.id,
            "contact_id": contact.id,
            "contact_name": contact.full_name,
            "lead_score": contact.lead_score,
            "source": lead.source,
            "assigned_to": assigned_to,
        },
    )
    db.session.commit()
    return jsonify({"id": lead.id, "title": lead.title, "stage_id": lead.stage_id}), 201


@crm_bp.patch("/leads/<int:lead_id>/stage")
@require_permission("leads.write")
def move_lead_stage(ws_id, member, lead_id):
    lead = find_visible(Lead, ws_id, member, lead_id)
    if not lead:
        return jsonify({"error": "Lead not found"}), 404
    data = request.get_json(silent=True) or {}
    stage_id = data.get("stage_id")
    stage = PipelineStage.query.filter_by(id=stage_id, workspace_id=ws_id).first()
    if not stage:
        return jsonify({"error": "Target stage not found"}), 404
    lead.stage_id = stage.id
    if stage.name.lower() == "won":
        lead.status = "won"
        lead.probability = 100
    elif stage.name.lower() == "lost":
        lead.status = "lost"
        lead.probability = 0
    db.session.commit()
    return jsonify({"id": lead.id, "stage_id": lead.stage_id, "status": lead.status})


@crm_bp.patch("/leads/<int:lead_id>")
@require_permission("leads.write")
def update_lead(ws_id, member, lead_id):
    lead = find_visible(Lead, ws_id, member, lead_id)
    if not lead:
        return jsonify({"error": "Lead not found"}), 404
    data = request.get_json(silent=True) or {}
    for field in ("title", "status", "notes", "source"):
        if field in data:
            setattr(lead, field, data[field])
    if "estimated_value" in data:
        lead.estimated_value = parse_number(data["estimated_value"], "Deal value")
    if "probability" in data:
        lead.probability = parse_int(data["probability"] or 25, "Probability", high=100)
    if "assigned_to" in data:
        lead.assigned_to = resolve_assignee(ws_id, member, data["assigned_to"], "leads.read")
    db.session.commit()
    return jsonify({"id": lead.id, "title": lead.title, "status": lead.status})


@crm_bp.delete("/leads/<int:lead_id>")
@require_permission("leads.delete")
def delete_lead(ws_id, member, lead_id):
    lead = find_visible(Lead, ws_id, member, lead_id)
    if not lead:
        return jsonify({"error": "Lead not found"}), 404
    db.session.delete(lead)
    db.session.commit()
    return jsonify({"message": "Lead deleted"})
