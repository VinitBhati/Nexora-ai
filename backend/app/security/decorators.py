"""Route decorator that checks login, workspace membership and permission."""
from functools import wraps
from flask import jsonify
from flask_jwt_extended import verify_jwt_in_request
from app.models import WorkspaceMember
from app.security.permissions import ALL_PERMISSIONS, has_permission
from app.utils.auth_helpers import get_active_workspace_id, get_current_user_id


def require_permission(permission: str):
    """Allow the request only if the user's role has `permission`.

    The route then receives (ws_id, member, ...) as its first arguments.
    """
    # A spelling mistake stops the app at startup instead of silently blocking users.
    if permission not in ALL_PERMISSIONS:
        raise ValueError(f"Unknown permission: {permission}")

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            user_id = get_current_user_id()
            ws_id = get_active_workspace_id(user_id)
            if not ws_id:
                return jsonify({"error": "No accessible workspace found"}), 403
            member = WorkspaceMember.query.filter_by(workspace_id=ws_id, user_id=user_id).first()
            if not member or not has_permission(member.role, permission):
                return jsonify({"error": "You do not have permission to do this"}), 403
            return fn(ws_id, member, *args, **kwargs)

        # Lets a test confirm that every route is protected.
        wrapper.required_permission = permission
        return wrapper

    return decorator
