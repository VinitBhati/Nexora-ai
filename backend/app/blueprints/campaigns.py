"""Marketing Campaigns blueprint: CRUD, linked posts & leads, budget & ROI metrics."""
from flask import Blueprint, jsonify, request
from app.extensions import db
from app.models import Campaign, Lead, Post
from app.security.decorators import require_permission
from app.utils.parsing import parse_date, parse_number

campaigns_bp = Blueprint("campaigns", __name__, url_prefix="/api/campaigns")


def _serialize_campaign(c: Campaign) -> dict:
    posts = Post.query.filter_by(workspace_id=c.workspace_id, campaign_id=c.id).all()
    leads = Lead.query.filter_by(workspace_id=c.workspace_id, campaign_id=c.id).all()
    won = [l for l in leads if l.status == "won"]
    pipeline_value = sum((l.estimated_value or 0) for l in leads)
    won_value = sum((l.estimated_value or 0) for l in won)
    budget = c.budget or 0.0
    roi = round(((won_value - budget) / budget * 100), 1) if budget > 0 else None
    return {
        "id": c.id,
        "name": c.name,
        "description": c.description,
        "objective": c.objective or "lead_generation",
        "target_audience": c.target_audience,
        "budget": budget,
        "start_date": c.start_date.isoformat() if c.start_date else None,
        "end_date": c.end_date.isoformat() if c.end_date else None,
        "status": c.status,
        "posts_count": len(posts),
        "leads_count": len(leads),
        "won_count": len(won),
        "pipeline_value": round(pipeline_value, 2),
        "won_value": round(won_value, 2),
        "roi_pct": roi,
        "created_at": c.created_at.isoformat(),
    }


@campaigns_bp.get("")
@require_permission("campaigns.read")
def list_campaigns(ws_id, _member):
    campaigns = Campaign.query.filter_by(workspace_id=ws_id).order_by(Campaign.created_at.desc()).all()
    return jsonify({"campaigns": [_serialize_campaign(c) for c in campaigns]})


@campaigns_bp.post("")
@require_permission("campaigns.write")
def create_campaign(ws_id, member):
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify({"error": "Campaign name is required"}), 400
    start_date = parse_date(data.get("start_date"), "Start date")
    end_date = parse_date(data.get("end_date"), "End date")
    if start_date and end_date and end_date < start_date:
        return jsonify({"error": "End date cannot be before the start date"}), 400
    c = Campaign(
        workspace_id=ws_id,
        name=name,
        description=data.get("description"),
        objective=data.get("objective") or "lead_generation",
        target_audience=data.get("target_audience"),
        budget=parse_number(data.get("budget"), "Budget"),
        start_date=start_date,
        end_date=end_date,
        status=data.get("status") or "active",
        owner_id=member.user_id,
        created_by=member.user_id,
    )
    db.session.add(c)
    db.session.commit()
    return jsonify({"campaign": _serialize_campaign(c)}), 201


@campaigns_bp.patch("/<int:campaign_id>")
@require_permission("campaigns.write")
def update_campaign(ws_id, _member, campaign_id):
    c = Campaign.query.filter_by(id=campaign_id, workspace_id=ws_id).first()
    if not c:
        return jsonify({"error": "Campaign not found"}), 404
    data = request.get_json(silent=True) or {}
    for field in ("name", "description", "objective", "target_audience", "status"):
        if field in data:
            setattr(c, field, data[field])
    if "budget" in data:
        c.budget = parse_number(data["budget"], "Budget")
    db.session.commit()
    return jsonify({"campaign": _serialize_campaign(c)})


@campaigns_bp.delete("/<int:campaign_id>")
@require_permission("campaigns.delete")
def delete_campaign(ws_id, _member, campaign_id):
    c = Campaign.query.filter_by(id=campaign_id, workspace_id=ws_id).first()
    if not c:
        return jsonify({"error": "Campaign not found"}), 404
    db.session.delete(c)
    db.session.commit()
    return jsonify({"message": "Campaign deleted"})
