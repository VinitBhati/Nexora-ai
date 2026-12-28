"""Auth, email verification, password reset, workspace management, and user preferences blueprint."""
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
import bcrypt
from flask import Blueprint, current_app, jsonify, request
from flask_jwt_extended import create_access_token, get_jwt, jwt_required
from app.extensions import db
from app.models import (
    AuditEvent,
    PipelineStage,
    User,
    UserPreference,
    Workspace,
    WorkspaceInvitation,
    WorkspaceMember,
)
from app.security.decorators import require_permission
from app.security.permissions import VALID_ROLES, has_permission, permissions_for
from app.security.tokens import password_mark
from app.services.email_service import (
    send_email,
    send_password_reset_email,
    send_verification_email,
    send_workspace_invite_email,
)
from app.utils.auth_helpers import (
    get_current_user_id,
    log_audit_event,
)
from app.utils.parsing import parse_email

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

DEFAULT_STAGES = [
    ("New", 0, "#6366F1"),
    ("Contacted", 1, "#3B82F6"),
    ("Qualified", 2, "#8B5CF6"),
    ("Proposal", 3, "#F59E0B"),
    ("Won", 4, "#10B981"),
]


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _slugify(name: str) -> str:
    base = "".join(c.lower() if c.isalnum() else "-" for c in name).strip("-") or "workspace"
    return f"{base}-{secrets.token_hex(3)}"


def _seed_default_stages(workspace_id: int):
    for name, pos, color in DEFAULT_STAGES:
        db.session.add(PipelineStage(workspace_id=workspace_id, name=name, position=pos, color=color))


def _find_invite(raw_token):
    """Return (invitation, None) for a usable invite link, or (None, error response)."""
    inv = None
    if raw_token and isinstance(raw_token, str):
        inv = WorkspaceInvitation.query.filter_by(token_hash=_hash_token(raw_token), status="pending").first()
    if not inv:
        return None, (jsonify({"error": "This invitation is not valid or was already used"}), 404)
    exp = inv.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        inv.status = "expired"
        db.session.commit()
        return None, (jsonify({"error": "This invitation has expired. Please ask for a new one."}), 410)
    return inv, None


def _tell_inviter(inv):
    inviter = db.session.get(User, inv.invited_by)
    if inviter:
        send_email(inviter.email, "Workspace invitation accepted", f"<p>{inv.email} joined your workspace.</p>")


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = parse_email(data.get("email"))
    password = data.get("password") or ""
    workspace_name = (data.get("workspace_name") or f"{name}'s Workspace").strip()

    if not name or not email or len(password) < 6:
        return jsonify({"error": "Name, valid email, and password (min 6 chars) are required"}), 400

    # Someone who registers from an invite link joins that company instead of getting a new one.
    inv = None
    if data.get("invite_token"):
        inv, error = _find_invite(data["invite_token"])
        if error:
            return error
        if inv.email != email:
            return jsonify({"error": "This invitation is for a different email address"}), 403

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Email already registered"}), 409

    pw_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    user = User(name=name, email=email, password_hash=pw_hash, email_verified=False)
    db.session.add(user)
    db.session.flush()

    if inv:
        ws, role = db.session.get(Workspace, inv.workspace_id), inv.role
        inv.status = "accepted"
    else:
        ws, role = Workspace(name=workspace_name, slug=_slugify(workspace_name), owner_id=user.id), "owner"
        db.session.add(ws)
        db.session.flush()
        _seed_default_stages(ws.id)
        log_audit_event(ws.id, user.id, "workspace.created", "workspace", ws.id, {"name": ws.name})

    db.session.add(WorkspaceMember(workspace_id=ws.id, user_id=user.id, role=role))
    db.session.add(UserPreference(user_id=user.id))
    db.session.commit()
    if inv:
        _tell_inviter(inv)

    verify_token = create_access_token(identity=str(user.id), additional_claims={"purpose": "verify"})
    send_verification_email(user.email, verify_token)

    access_token = create_access_token(identity=str(user.id))
    return jsonify({
        "access_token": access_token,
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "email_verified": user.email_verified,
        },
        "workspace": {"id": ws.id, "name": ws.name, "role": role, "permissions": permissions_for(role)},
    }), 201


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    user = User.query.filter_by(email=email).first()
    if not user or not bcrypt.checkpw(password.encode("utf-8"), user.password_hash.encode("utf-8")):
        return jsonify({"error": "Invalid email or password"}), 401
    if not user.is_active:
        return jsonify({"error": "Account is deactivated"}), 403

    memberships = (
        db.session.query(WorkspaceMember, Workspace)
        .join(Workspace, WorkspaceMember.workspace_id == Workspace.id)
        .filter(WorkspaceMember.user_id == user.id)
        .all()
    )
    workspaces = [
        {
            "id": ws.id,
            "name": ws.name,
            "role": m.role,
            "permissions": permissions_for(m.role),
            "industry": ws.industry,
            "brand_color": ws.brand_color,
            "plan": ws.plan,
        }
        for m, ws in memberships
    ]
    access_token = create_access_token(identity=str(user.id))
    return jsonify({
        "access_token": access_token,
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "email_verified": user.email_verified,
        },
        "workspaces": workspaces,
    })


@auth_bp.get("/me")
@jwt_required()
def me():
    user_id = get_current_user_id()
    user = User.query.get(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404
    memberships = (
        db.session.query(WorkspaceMember, Workspace)
        .join(Workspace, WorkspaceMember.workspace_id == Workspace.id)
        .filter(WorkspaceMember.user_id == user.id)
        .all()
    )
    return jsonify({
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "email_verified": user.email_verified,
        },
        "workspaces": [
            {
                "id": ws.id,
                "name": ws.name,
                "role": m.role,
                "permissions": permissions_for(m.role),
                "industry": ws.industry,
                "timezone": ws.timezone,
                "brand_color": ws.brand_color,
                "plan": ws.plan,
            }
            for m, ws in memberships
        ],
    })


@auth_bp.patch("/profile")
@jwt_required()
def update_profile():
    user = User.query.get(get_current_user_id())
    if not user:
        return jsonify({"error": "User not found"}), 404
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    if name:
        user.name = name
    db.session.commit()
    return jsonify({
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "email_verified": user.email_verified,
        }
    })


@auth_bp.post("/change-password")
@jwt_required()
def change_password():
    user = User.query.get(get_current_user_id())
    if not user:
        return jsonify({"error": "User not found"}), 404
    data = request.get_json(silent=True) or {}
    current_pw = data.get("current_password") or ""
    new_pw = data.get("new_password") or ""
    if not bcrypt.checkpw(current_pw.encode("utf-8"), user.password_hash.encode("utf-8")):
        return jsonify({"error": "Current password is incorrect"}), 400
    if len(new_pw) < 6:
        return jsonify({"error": "New password must be at least 6 characters"}), 400
    user.password_hash = bcrypt.hashpw(new_pw.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    db.session.commit()
    return jsonify({"message": "Password changed successfully"})


@auth_bp.get("/preferences")
@jwt_required()
def get_preferences():
    user_id = get_current_user_id()
    pref = UserPreference.query.filter_by(user_id=user_id).first()
    if not pref:
        pref = UserPreference(user_id=user_id)
        db.session.add(pref)
        db.session.commit()
    return jsonify({
        "theme": pref.theme,
        "dashboard_layout": pref.dashboard_layout or {},
        "ai_tone": pref.ai_tone,
        "notifications_enabled": pref.notifications_enabled,
    })


@auth_bp.put("/preferences")
@jwt_required()
def update_preferences():
    user_id = get_current_user_id()
    pref = UserPreference.query.filter_by(user_id=user_id).first()
    if not pref:
        pref = UserPreference(user_id=user_id)
        db.session.add(pref)
    data = request.get_json(silent=True) or {}
    if data.get("theme") in {"light", "dark", "system"}:
        pref.theme = data["theme"]
    if "dashboard_layout" in data and isinstance(data["dashboard_layout"], dict):
        pref.dashboard_layout = data["dashboard_layout"]
    if data.get("ai_tone"):
        pref.ai_tone = data["ai_tone"]
    if "notifications_enabled" in data:
        pref.notifications_enabled = bool(data["notifications_enabled"])
    db.session.commit()
    return jsonify({
        "theme": pref.theme,
        "dashboard_layout": pref.dashboard_layout or {},
        "ai_tone": pref.ai_tone,
        "notifications_enabled": pref.notifications_enabled,
    })


@auth_bp.post("/verify-email")
@jwt_required()
def verify_email():
    claims = get_jwt()
    purpose = claims.get("purpose")
    if purpose not in (None, "verify"):
        return jsonify({"error": "Invalid token purpose"}), 403
    user = User.query.get(get_current_user_id())
    if not user:
        return jsonify({"error": "User not found"}), 404
    user.email_verified = True
    user.email_verified_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify({"message": "Email verified", "email_verified": True})


@auth_bp.post("/resend-verification")
@jwt_required()
def resend_verification():
    user = User.query.get(get_current_user_id())
    if not user:
        return jsonify({"error": "User not found"}), 404
    token = create_access_token(identity=str(user.id), additional_claims={"purpose": "verify"})
    send_verification_email(user.email, token)
    return jsonify({"message": "Verification email sent"})


@auth_bp.get("/reset-options")
def reset_options():
    """Tells the login page which "Forgot password" form to show."""
    return jsonify({"demo_reset": bool(current_app.config.get("DEMO_PASSWORD_RESET"))})


@auth_bp.post("/demo-reset-password")
def demo_reset_password():
    """DEMO ONLY: set a new password with just the email. Works only if DEMO_PASSWORD_RESET=1."""
    if not current_app.config.get("DEMO_PASSWORD_RESET"):
        return jsonify({"error": "Not available"}), 404
    data = request.get_json(silent=True) or {}
    email = str(data.get("email") or "").strip().lower()
    new_pw = str(data.get("password") or "")
    user = User.query.filter_by(email=email).first()
    if not user:
        return jsonify({"error": "No account found with this email"}), 404
    if len(new_pw) < 6:
        return jsonify({"error": "Password must be at least 6 characters"}), 400
    user.password_hash = bcrypt.hashpw(new_pw.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    db.session.commit()
    return jsonify({"message": "Password updated. You can sign in now."})


@auth_bp.post("/forgot-password")
def forgot_password():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    user = User.query.filter_by(email=email).first()
    if user:
        token = create_access_token(
            identity=str(user.id),
            additional_claims={"purpose": "reset", "pw": password_mark(user)},
            expires_delta=timedelta(hours=1),
        )
        send_password_reset_email(user.email, token)
    return jsonify({"message": "If the email exists, a reset link has been sent"})


@auth_bp.post("/reset-password")
@jwt_required()
def reset_password():
    claims = get_jwt()
    if claims.get("purpose") != "reset":
        return jsonify({"error": "Invalid reset token"}), 403
    user = User.query.get(get_current_user_id())
    if not user:
        return jsonify({"error": "User not found"}), 404
    if claims.get("pw") != password_mark(user):
        return jsonify({"error": "This link was already used. Please ask for a new one."}), 410
    data = request.get_json(silent=True) or {}
    new_pw = data.get("password") or ""
    if len(new_pw) < 6:
        return jsonify({"error": "Password must be at least 6 characters"}), 400
    user.password_hash = bcrypt.hashpw(new_pw.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    db.session.commit()
    return jsonify({"message": "Password updated"})


@auth_bp.post("/workspaces")
@jwt_required()
def create_workspace():
    user_id = get_current_user_id()
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify({"error": "Workspace name is required"}), 400
    ws = Workspace(
        name=name,
        slug=_slugify(name),
        owner_id=user_id,
        industry=data.get("industry"),
        timezone=data.get("timezone") or "UTC",
        brand_color=data.get("brand_color") or "#6366F1",
    )
    db.session.add(ws)
    db.session.flush()
    db.session.add(WorkspaceMember(workspace_id=ws.id, user_id=user_id, role="owner"))
    _seed_default_stages(ws.id)
    log_audit_event(ws.id, user_id, "workspace.created", "workspace", ws.id, {"name": ws.name})
    db.session.commit()
    return jsonify({
        "workspace": {
            "id": ws.id,
            "name": ws.name,
            "role": "owner",
            "permissions": permissions_for("owner"),
            "industry": ws.industry,
            "timezone": ws.timezone,
            "brand_color": ws.brand_color,
        }
    }), 201


@auth_bp.patch("/workspace")
@require_permission("workspace.manage")
def update_workspace(ws_id, member):
    ws = Workspace.query.get(ws_id)
    if not ws:
        return jsonify({"error": "Workspace not found"}), 404
    data = request.get_json(silent=True) or {}
    for field in ("name", "industry", "timezone", "brand_color", "logo_url"):
        if field in data and data[field] is not None:
            setattr(ws, field, str(data[field]).strip())
    log_audit_event(ws_id, member.user_id, "workspace.updated", "workspace", ws_id, data)
    db.session.commit()
    return jsonify({
        "workspace": {
            "id": ws.id,
            "name": ws.name,
            "industry": ws.industry,
            "timezone": ws.timezone,
            "brand_color": ws.brand_color,
            "plan": ws.plan,
        }
    })


@auth_bp.get("/workspace/members")
@require_permission("members.read")
def list_workspace_members(ws_id, member):
    rows = (
        db.session.query(WorkspaceMember, User)
        .join(User, WorkspaceMember.user_id == User.id)
        .filter(WorkspaceMember.workspace_id == ws_id)
        .all()
    )
    # Managers need the member list to assign work, but only admins handle invitations.
    invites = []
    if has_permission(member.role, "members.manage"):
        invites = WorkspaceInvitation.query.filter_by(workspace_id=ws_id, status="pending").all()
    return jsonify({
        "members": [
            {
                "id": m.id,
                "user_id": u.id,
                "name": u.name,
                "email": u.email,
                "role": m.role,
                # The "Assigned to" list uses this to offer only people who can open the record.
                "permissions": permissions_for(m.role),
            }
            for m, u in rows
        ],
        "invitations": [
            {
                "id": inv.id,
                "email": inv.email,
                "role": inv.role,
                "status": inv.status,
                "expires_at": inv.expires_at.isoformat(),
            }
            for inv in invites
        ],
    })


@auth_bp.post("/workspace/invite")
@require_permission("members.manage")
def invite_member(ws_id, member):
    data = request.get_json(silent=True) or {}
    email = parse_email(data.get("email"))
    role = data.get("role") or "editor"
    if not email or role not in (VALID_ROLES - {"owner"}):
        return jsonify({"error": "Valid email and role required"}), 400

    # Only the newest link works. An older link could still give the old role.
    WorkspaceInvitation.query.filter_by(workspace_id=ws_id, email=email, status="pending").update({"status": "replaced"})

    raw_token = secrets.token_urlsafe(24)
    inv = WorkspaceInvitation(
        workspace_id=ws_id,
        email=email,
        role=role,
        token_hash=_hash_token(raw_token),
        invited_by=member.user_id,
        status="pending",
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
    )
    db.session.add(inv)
    log_audit_event(ws_id, member.user_id, "member.invited", "invitation", None, {"email": email, "role": role})
    db.session.commit()

    ws = Workspace.query.get(ws_id)
    send_workspace_invite_email(email, ws.name if ws else "Nexora AI", role, raw_token)
    return jsonify({"id": inv.id, "email": inv.email, "role": inv.role, "invite_token": raw_token}), 201


@auth_bp.patch("/workspace/members/<int:member_id>")
@require_permission("members.manage")
def update_member_role(ws_id, current_member, member_id):
    target = WorkspaceMember.query.filter_by(id=member_id, workspace_id=ws_id).first()
    if not target:
        return jsonify({"error": "Member not found"}), 404
    if target.role == "owner":
        return jsonify({"error": "Cannot change workspace owner role"}), 400
    data = request.get_json(silent=True) or {}
    role = data.get("role")
    if role not in (VALID_ROLES - {"owner"}):
        return jsonify({"error": "Invalid role"}), 400
    target.role = role
    log_audit_event(ws_id, current_member.user_id, "member.role_updated", "member", target.id, {"role": role})
    db.session.commit()
    return jsonify({"id": target.id, "role": target.role})


@auth_bp.delete("/workspace/members/<int:member_id>")
@require_permission("members.manage")
def remove_member(ws_id, current_member, member_id):
    target = WorkspaceMember.query.filter_by(id=member_id, workspace_id=ws_id).first()
    if not target:
        return jsonify({"error": "Member not found"}), 404
    if target.role == "owner":
        return jsonify({"error": "Cannot remove workspace owner"}), 400
    db.session.delete(target)
    log_audit_event(ws_id, current_member.user_id, "member.removed", "member", member_id, {})
    db.session.commit()
    return jsonify({"message": "Member removed"})


@auth_bp.post("/workspace/invite-info")
def invite_info():
    """What the Accept Invite page shows before login. Only someone who has the link can ask."""
    data = request.get_json(silent=True) or {}
    inv, error = _find_invite(data.get("token"))
    if error:
        return error
    ws = db.session.get(Workspace, inv.workspace_id)
    return jsonify({
        "email": inv.email,
        "role": inv.role,
        "workspace_name": ws.name,
        "has_account": User.query.filter_by(email=inv.email).first() is not None,
    })


@auth_bp.post("/workspace/accept-invite")
@jwt_required()
def accept_invite():
    data = request.get_json(silent=True) or {}
    inv, error = _find_invite(data.get("token"))
    if error:
        return error

    user = db.session.get(User, get_current_user_id())
    if not user or user.email != inv.email:
        return jsonify({"error": "This invitation is for a different email address"}), 403

    existing = WorkspaceMember.query.filter_by(workspace_id=inv.workspace_id, user_id=user.id).first()
    if not existing:
        db.session.add(WorkspaceMember(workspace_id=inv.workspace_id, user_id=user.id, role=inv.role))
    inv.status = "accepted"
    db.session.commit()

    if not existing:
        _tell_inviter(inv)
    return jsonify({"message": "Invitation accepted", "workspace_id": inv.workspace_id})


@auth_bp.get("/audit-logs")
@require_permission("audit.read")
def get_audit_logs(ws_id, _member):
    events = (
        AuditEvent.query.filter_by(workspace_id=ws_id)
        .order_by(AuditEvent.created_at.desc())
        .limit(100)
        .all()
    )
    return jsonify({
        "events": [
            {
                "id": ev.id,
                "user_id": ev.user_id,
                "action": ev.action,
                "entity_type": ev.entity_type,
                "entity_id": ev.entity_id,
                "details": ev.details or {},
                "created_at": ev.created_at.isoformat(),
            }
            for ev in events
        ]
    })
