"""Operations blueprint: Tasks, Media Library, Notifications, and Global Search."""
import os
import uuid
from datetime import date
from flask import Blueprint, current_app, jsonify, request, send_from_directory
from werkzeug.utils import secure_filename
from app.extensions import db
from app.models import (
    Campaign,
    Company,
    Contact,
    Conversation,
    Lead,
    MediaAsset,
    Notification,
    Post,
    SupportTicket,
    Task,
)
from app.utils.auth_helpers import require_workspace_role

ops_bp = Blueprint("operations", __name__, url_prefix="/api")

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp", "svg", "mp4", "pdf", "txt", "csv"}


# --- Tasks ---

@ops_bp.get("/tasks")
@require_workspace_role("viewer")
def list_tasks(ws_id, _member):
    status = request.args.get("status")
    query = Task.query.filter_by(workspace_id=ws_id)
    if status:
        query = query.filter_by(status=status)
    tasks = query.order_by(Task.created_at.desc()).all()
    return jsonify({
        "tasks": [
            {
                "id": t.id,
                "title": t.title,
                "description": t.description,
                "status": t.status,
                "priority": t.priority,
                "due_date": t.due_date.isoformat() if t.due_date else None,
                "contact_id": t.contact_id,
                "campaign_id": t.campaign_id,
                "assigned_to": t.assigned_to,
                "created_at": t.created_at.isoformat(),
            }
            for t in tasks
        ]
    })


@ops_bp.post("/tasks")
@require_workspace_role("editor")
def create_task(ws_id, member):
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        return jsonify({"error": "Task title is required"}), 400
    t = Task(
        workspace_id=ws_id,
        title=title,
        description=data.get("description"),
        status=data.get("status") or "todo",
        priority=data.get("priority") or "medium",
        due_date=date.fromisoformat(data["due_date"]) if data.get("due_date") else None,
        assigned_to=data.get("assigned_to") or member.user_id,
        created_by=member.user_id,
        contact_id=int(data["contact_id"]) if data.get("contact_id") else None,
        campaign_id=int(data["campaign_id"]) if data.get("campaign_id") else None,
    )
    db.session.add(t)
    db.session.commit()
    return jsonify({"task": {"id": t.id, "title": t.title, "status": t.status, "priority": t.priority}}), 201


@ops_bp.patch("/tasks/<int:task_id>")
@require_workspace_role("editor")
def update_task(ws_id, _member, task_id):
    t = Task.query.filter_by(id=task_id, workspace_id=ws_id).first()
    if not t:
        return jsonify({"error": "Task not found"}), 404
    data = request.get_json(silent=True) or {}
    for field in ("title", "description", "status", "priority", "assigned_to"):
        if field in data:
            setattr(t, field, data[field])
    if "due_date" in data:
        t.due_date = date.fromisoformat(data["due_date"]) if data["due_date"] else None
    db.session.commit()
    return jsonify({"task": {"id": t.id, "title": t.title, "status": t.status, "priority": t.priority}})


@ops_bp.delete("/tasks/<int:task_id>")
@require_workspace_role("editor")
def delete_task(ws_id, _member, task_id):
    t = Task.query.filter_by(id=task_id, workspace_id=ws_id).first()
    if not t:
        return jsonify({"error": "Task not found"}), 404
    db.session.delete(t)
    db.session.commit()
    return jsonify({"message": "Task deleted"})


# --- Media Library ---

@ops_bp.get("/media")
@require_workspace_role("viewer")
def list_media(ws_id, _member):
    folder = request.args.get("folder")
    query = MediaAsset.query.filter_by(workspace_id=ws_id)
    if folder:
        query = query.filter_by(folder=folder)
    assets = query.order_by(MediaAsset.created_at.desc()).all()
    return jsonify({
        "assets": [
            {
                "id": a.id,
                "filename": a.filename,
                "original_name": a.original_name,
                "mime_type": a.mime_type,
                "size_bytes": a.size_bytes,
                "folder": a.folder,
                "tags": a.tags or [],
                "url": a.url,
                "created_at": a.created_at.isoformat(),
            }
            for a in assets
        ]
    })


@ops_bp.post("/media/upload")
@require_workspace_role("editor")
def upload_media(ws_id, member):
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400
    file = request.files["file"]
    if not file.filename:
        return jsonify({"error": "Empty filename"}), 400
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        return jsonify({"error": f"File type .{ext} is not allowed"}), 400

    upload_dir = os.path.join(current_app.config["UPLOAD_FOLDER"], str(ws_id))
    os.makedirs(upload_dir, exist_ok=True)
    safe_orig = secure_filename(file.filename)
    stored_name = f"{uuid.uuid4().hex[:10]}_{safe_orig}"
    file_path = os.path.join(upload_dir, stored_name)
    file.save(file_path)
    size_bytes = os.path.getsize(file_path)

    asset = MediaAsset(
        workspace_id=ws_id,
        filename=stored_name,
        original_name=safe_orig,
        mime_type=file.mimetype or "application/octet-stream",
        size_bytes=size_bytes,
        folder=request.form.get("folder") or "General",
        tags=[],
        url=f"/api/media/files/{ws_id}/{stored_name}",
        uploaded_by=member.user_id,
    )
    db.session.add(asset)
    db.session.commit()
    return jsonify({
        "asset": {
            "id": asset.id,
            "original_name": asset.original_name,
            "mime_type": asset.mime_type,
            "size_bytes": asset.size_bytes,
            "folder": asset.folder,
            "url": asset.url,
        }
    }), 201


@ops_bp.get("/media/files/<int:ws_id>/<path:filename>")
def serve_media_file(ws_id, filename):
    upload_dir = os.path.join(current_app.config["UPLOAD_FOLDER"], str(ws_id))
    return send_from_directory(upload_dir, filename)


@ops_bp.delete("/media/<int:asset_id>")
@require_workspace_role("editor")
def delete_media(ws_id, _member, asset_id):
    asset = MediaAsset.query.filter_by(id=asset_id, workspace_id=ws_id).first()
    if not asset:
        return jsonify({"error": "Asset not found"}), 404
    file_path = os.path.join(current_app.config["UPLOAD_FOLDER"], str(ws_id), asset.filename)
    if os.path.exists(file_path):
        os.remove(file_path)
    db.session.delete(asset)
    db.session.commit()
    return jsonify({"message": "Asset deleted"})


# --- Notifications ---

@ops_bp.get("/notifications")
@require_workspace_role("viewer")
def list_notifications(ws_id, _member):
    items = (
        Notification.query.filter_by(workspace_id=ws_id)
        .order_by(Notification.created_at.desc())
        .limit(20)
        .all()
    )
    return jsonify({
        "notifications": [
            {
                "id": n.id,
                "title": n.title,
                "message": n.message,
                "type": n.type,
                "link": n.link,
                "is_read": n.is_read,
                "created_at": n.created_at.isoformat(),
            }
            for n in items
        ],
        "unread_count": sum(1 for n in items if not n.is_read),
    })


@ops_bp.post("/notifications/read-all")
@require_workspace_role("viewer")
def mark_all_notifications_read(ws_id, _member):
    Notification.query.filter_by(workspace_id=ws_id, is_read=False).update({"is_read": True})
    db.session.commit()
    return jsonify({"message": "All notifications marked as read"})


# --- Global Search (Ctrl+K) ---

@ops_bp.get("/search")
@require_workspace_role("viewer")
def global_search(ws_id, _member):
    q = (request.args.get("q") or "").strip().lower()
    if not q:
        return jsonify({"results": []})

    results = []
    for c in Contact.query.filter_by(workspace_id=ws_id).all():
        if q in (c.full_name or "").lower() or q in (c.email or "").lower() or q in (c.company or "").lower():
            results.append({"type": "contact", "id": c.id, "title": c.full_name, "subtitle": c.company or c.email or "Contact", "link": "/crm/contacts"})
    for l in Lead.query.filter_by(workspace_id=ws_id).all():
        if q in (l.title or "").lower():
            results.append({"type": "lead", "id": l.id, "title": l.title, "subtitle": f"${l.estimated_value or 0:,.0f} · {l.status}", "link": "/crm/pipeline"})
    for p in Post.query.filter_by(workspace_id=ws_id).all():
        if q in (p.title or "").lower() or q in (p.body or "").lower():
            results.append({"type": "post", "id": p.id, "title": p.title, "subtitle": f"Post · {p.status}", "link": "/studio"})
    for camp in Campaign.query.filter_by(workspace_id=ws_id).all():
        if q in (camp.name or "").lower():
            results.append({"type": "campaign", "id": camp.id, "title": camp.name, "subtitle": f"Campaign · {camp.status}", "link": "/marketing/campaigns"})
    for tk in SupportTicket.query.filter_by(workspace_id=ws_id).all():
        if q in (tk.subject or "").lower() or q in (tk.ticket_code or "").lower():
            results.append({"type": "ticket", "id": tk.id, "title": f"{tk.ticket_code}: {tk.subject}", "subtitle": f"Ticket · {tk.status}", "link": "/operations/tickets"})
    for t in Task.query.filter_by(workspace_id=ws_id).all():
        if q in (t.title or "").lower():
            results.append({"type": "task", "id": t.id, "title": t.title, "subtitle": f"Task · {t.status}", "link": "/operations/tasks"})
    for conv in Conversation.query.filter_by(workspace_id=ws_id).all():
        if q in (conv.subject or "").lower():
            results.append({"type": "conversation", "id": conv.id, "title": conv.subject, "subtitle": f"Inbox · {conv.platform}", "link": "/marketing/inbox"})
    for comp in Company.query.filter_by(workspace_id=ws_id).all():
        if q in (comp.name or "").lower():
            results.append({"type": "company", "id": comp.id, "title": comp.name, "subtitle": comp.industry or "Company", "link": "/crm/companies"})

    return jsonify({"results": results[:20]})
