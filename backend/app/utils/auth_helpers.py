"""Current user, active workspace, and audit logging helpers."""
from flask import request
from flask_jwt_extended import get_jwt_identity
from app.extensions import db
from app.models import AuditEvent, WorkspaceMember


def get_current_user_id() -> int:
    return int(get_jwt_identity())


def get_active_workspace_id(user_id: int) -> int | None:
    """Resolve workspace_id from header X-Workspace-Id, query param, or first membership."""
    raw = request.headers.get("X-Workspace-Id") or request.args.get("workspace_id")
    if raw:
        try:
            ws_id = int(raw)
            member = WorkspaceMember.query.filter_by(workspace_id=ws_id, user_id=user_id).first()
            return ws_id if member else None
        except ValueError:
            return None
    first = WorkspaceMember.query.filter_by(user_id=user_id).first()
    return first.workspace_id if first else None


def log_audit_event(
    workspace_id: int,
    user_id: int | None,
    action: str,
    entity_type: str,
    entity_id: int | str | None = None,
    details: dict | None = None,
):
    """Record a workspace audit event without breaking the caller if logging fails."""
    try:
        ev = AuditEvent(
            workspace_id=workspace_id,
            user_id=user_id,
            action=action,
            entity_type=entity_type,
            entity_id=str(entity_id) if entity_id is not None else None,
            details=details or {},
        )
        db.session.add(ev)
    except Exception:
        pass
