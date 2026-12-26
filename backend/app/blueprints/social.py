"""Social accounts and post publishing/scheduling blueprint."""
import uuid
from datetime import datetime, timezone
from flask import Blueprint, jsonify, request
from app.extensions import db
from app.models import Post, PostTarget, SocialAccount
from app.services.social_adapter import get_social_adapter
from app.security.decorators import require_permission
from app.security.scope import (
    default_assignee,
    find_visible,
    resolve_assignee,
    resolve_campaign_id,
    scoped_query,
)
from app.utils.auth_helpers import log_audit_event

social_bp = Blueprint("social", __name__, url_prefix="/api/social")


def _serialize_post(post: Post) -> dict:
    return {
        "id": post.id,
        "title": post.title,
        "body": post.body,
        "media_urls": post.media_urls or [],
        "hashtags": post.hashtags or [],
        "campaign_id": post.campaign_id,
        "assigned_to": post.assigned_to,
        "category": post.category,
        "tags": post.tags or [],
        "approval_status": post.approval_status or "approved",
        "version": post.version or 1,
        "error_message": post.error_message,
        "ai_generated": post.ai_generated,
        "status": post.status,
        "scheduled_at": post.scheduled_at.isoformat() if post.scheduled_at else None,
        "published_at": post.published_at.isoformat() if post.published_at else None,
        "created_at": post.created_at.isoformat(),
        "targets": [
            {
                "id": t.id,
                "social_account_id": t.social_account_id,
                "platform": t.social_account.platform if t.social_account else None,
                "account_handle": t.social_account.account_handle if t.social_account else None,
                "status": t.status,
                "metrics": t.metrics_snapshot or {},
            }
            for t in post.targets
        ],
    }


@social_bp.get("/accounts")
@require_permission("social_accounts.read")
def list_accounts(ws_id, _member):
    accounts = SocialAccount.query.filter_by(workspace_id=ws_id).all()
    return jsonify({
        "accounts": [
            {
                "id": a.id,
                "platform": a.platform,
                "account_name": a.account_name,
                "account_handle": a.account_handle,
                "is_mock": a.is_mock,
                "status": a.status,
                "created_at": a.created_at.isoformat(),
            }
            for a in accounts
        ]
    })


@social_bp.post("/accounts/connect-demo")
@require_permission("social_accounts.manage")
def connect_demo_account(ws_id, member):
    data = request.get_json(silent=True) or {}
    platform = (data.get("platform") or "linkedin").lower()
    if platform not in {"instagram", "facebook", "linkedin", "x"}:
        return jsonify({"error": "Platform must be instagram, facebook, linkedin, or x"}), 400

    handle = (data.get("account_handle") or f"@nexora_{platform}").strip()
    name = (data.get("account_name") or f"Nexora {platform.capitalize()} Demo").strip()

    acc = SocialAccount(
        workspace_id=ws_id,
        platform=platform,
        platform_account_id=f"demo_{platform}_{uuid.uuid4().hex[:8]}",
        account_name=name,
        account_handle=handle,
        is_mock=True,
        status="connected",
    )
    db.session.add(acc)
    log_audit_event(ws_id, member.user_id, "social.connected_demo", "social_account", None, {"platform": platform})
    db.session.commit()
    return jsonify({
        "id": acc.id,
        "platform": acc.platform,
        "account_name": acc.account_name,
        "account_handle": acc.account_handle,
        "is_mock": acc.is_mock,
        "status": acc.status,
    }), 201


@social_bp.delete("/accounts/<int:account_id>")
@require_permission("social_accounts.manage")
def disconnect_account(ws_id, member, account_id):
    acc = SocialAccount.query.filter_by(id=account_id, workspace_id=ws_id).first()
    if not acc:
        return jsonify({"error": "Account not found"}), 404
    acc.status = "disconnected"
    log_audit_event(ws_id, member.user_id, "social.disconnected", "social_account", account_id, {})
    db.session.commit()
    return jsonify({"message": "Account disconnected"})


@social_bp.get("/posts")
@require_permission("content.read")
def list_posts(ws_id, member):
    status = request.args.get("status")
    campaign_id = request.args.get("campaign_id")
    query = scoped_query(Post, ws_id, member)
    if status:
        query = query.filter_by(status=status)
    if campaign_id:
        query = query.filter_by(campaign_id=int(campaign_id))
    posts = query.order_by(Post.created_at.desc()).all()
    return jsonify({"posts": [_serialize_post(p) for p in posts]})


@social_bp.post("/posts")
@require_permission("content.write")
def create_post(ws_id, member):
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip() or "Untitled Post"
    body = (data.get("body") or "").strip()
    if not body:
        return jsonify({"error": "Post body is required"}), 400

    target_ids = data.get("target_account_ids") or []
    action = (data.get("action") or "draft").lower()
    scheduled_raw = data.get("scheduled_at")
    scheduled_dt = datetime.fromisoformat(scheduled_raw.replace("Z", "+00:00")) if scheduled_raw else None

    assigned_to = default_assignee(member)
    if data.get("assigned_to"):
        assigned_to = resolve_assignee(ws_id, member, data["assigned_to"], "content.read")

    post = Post(
        workspace_id=ws_id,
        created_by=member.user_id,
        assigned_to=assigned_to,
        campaign_id=resolve_campaign_id(ws_id, data.get("campaign_id")),
        title=title,
        body=body,
        media_urls=data.get("media_urls") or [],
        hashtags=data.get("hashtags") or [],
        category=data.get("category"),
        tags=data.get("tags") or [],
        approval_status=data.get("approval_status") or "approved",
        ai_generated=bool(data.get("ai_generated", False)),
        ai_prompt=data.get("ai_prompt"),
        status="scheduled" if action == "schedule" and scheduled_dt else ("published" if action == "publish" else "draft"),
        scheduled_at=scheduled_dt,
    )
    db.session.add(post)
    db.session.flush()

    for acc_id in target_ids:
        acc = SocialAccount.query.filter_by(id=acc_id, workspace_id=ws_id).first()
        if not acc:
            continue
        target = PostTarget(post_id=post.id, social_account_id=acc.id, status="pending")
        if action == "publish":
            adapter = get_social_adapter(acc.is_mock)
            res = adapter.publish_post(acc.platform, acc.account_handle, post.body, post.media_urls)
            target.platform_post_id = res["platform_post_id"]
            target.status = res["status"]
            target.published_at = res["published_at"]
            target.metrics_snapshot = res["metrics_snapshot"]
        db.session.add(target)

    if action == "publish":
        post.published_at = datetime.now(timezone.utc)

    db.session.commit()
    return jsonify({"post": _serialize_post(post)}), 201


@social_bp.patch("/posts/<int:post_id>")
@require_permission("content.write")
def update_post(ws_id, member, post_id):
    post = find_visible(Post, ws_id, member, post_id)
    if not post:
        return jsonify({"error": "Post not found"}), 404
    data = request.get_json(silent=True) or {}
    for field in ("title", "body", "category", "approval_status", "status"):
        if field in data:
            setattr(post, field, data[field])
    if "hashtags" in data:
        post.hashtags = data["hashtags"] or []
    if "media_urls" in data:
        post.media_urls = data["media_urls"] or []
    if "assigned_to" in data:
        post.assigned_to = resolve_assignee(ws_id, member, data["assigned_to"], "content.read")
    if "campaign_id" in data:
        post.campaign_id = resolve_campaign_id(ws_id, data["campaign_id"])
    if "scheduled_at" in data:
        raw = data["scheduled_at"]
        post.scheduled_at = datetime.fromisoformat(raw.replace("Z", "+00:00")) if raw else None
        if post.scheduled_at and post.status == "draft":
            post.status = "scheduled"
    post.version = (post.version or 1) + 1
    db.session.commit()
    return jsonify({"post": _serialize_post(post)})


@social_bp.delete("/posts/<int:post_id>")
@require_permission("content.write")
def delete_post(ws_id, member, post_id):
    post = find_visible(Post, ws_id, member, post_id)
    if not post:
        return jsonify({"error": "Post not found"}), 404
    db.session.delete(post)
    db.session.commit()
    return jsonify({"message": "Post deleted"})


@social_bp.post("/posts/<int:post_id>/publish")
@require_permission("content.write")
def publish_now(ws_id, member, post_id):
    post = find_visible(Post, ws_id, member, post_id)
    if not post:
        return jsonify({"error": "Post not found"}), 404

    for target in post.targets:
        acc = target.social_account
        if not acc:
            continue
        adapter = get_social_adapter(acc.is_mock)
        res = adapter.publish_post(acc.platform, acc.account_handle, post.body, post.media_urls)
        target.platform_post_id = res["platform_post_id"]
        target.status = res["status"]
        target.published_at = res["published_at"]
        target.metrics_snapshot = res["metrics_snapshot"]

    post.status = "published"
    post.published_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify({"post": _serialize_post(post)})


@social_bp.post("/posts/run-scheduled")
@require_permission("content.write")
def run_scheduled_posts(ws_id, member):
    """Publish the due posts this user can see: editors only their own, managers all."""
    now = datetime.now(timezone.utc)
    due_posts = scoped_query(Post, ws_id, member).filter(Post.status == "scheduled").all()
    published_ids = []
    for post in due_posts:
        sched = post.scheduled_at
        if sched and sched.tzinfo is None:
            sched = sched.replace(tzinfo=timezone.utc)
        if sched and sched <= now:
            for target in post.targets:
                acc = target.social_account
                if acc:
                    adapter = get_social_adapter(acc.is_mock)
                    res = adapter.publish_post(acc.platform, acc.account_handle, post.body, post.media_urls)
                    target.platform_post_id = res["platform_post_id"]
                    target.status = res["status"]
                    target.published_at = res["published_at"]
                    target.metrics_snapshot = res["metrics_snapshot"]
            post.status = "published"
            post.published_at = now
            published_ids.append(post.id)
    db.session.commit()
    return jsonify({"published_count": len(published_ids), "published_ids": published_ids})
