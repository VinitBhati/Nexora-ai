"""Authentication, workspace authorization, and audit logging helpers."""
from functools import wraps
from flask import jsonify, request
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request
from app.extensions import db
from app.models import AuditEvent, WorkspaceMember


ROLE_RANK = {
    "viewer": 1,
    "analyst": 2,
    "support_agent": 3,
    "sales_rep": 3,
    "editor": 4,
    "manager": 5,
    "admin": 6,
    "owner": 7,
}

VALID_ROLES = set(ROLE_RANK.keys())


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


def require_workspace_role(min_role: str = "viewer"):
    """Decorator ensuring authenticated user belongs to the active workspace with min_role."""

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            user_id = get_current_user_id()
            ws_id = get_active_workspace_id(user_id)
            if not ws_id:
                return jsonify({"error": "No accessible workspace found"}), 403
            member = WorkspaceMember.query.filter_by(workspace_id=ws_id, user_id=user_id).first()
            if not member or ROLE_RANK.get(member.role, 0) < ROLE_RANK.get(min_role, 1):
                return jsonify({"error": f"Requires {min_role} role or higher"}), 403
            return fn(ws_id, member, *args, **kwargs)

        return wrapper

    return decorator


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
