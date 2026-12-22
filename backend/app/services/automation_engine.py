"""Marketing & Operations Automation Rule Engine."""
from datetime import date, datetime, timedelta, timezone
from app.extensions import db
from app.models import (
    AutomationWorkflow,
    Contact,
    Lead,
    Notification,
    Task,
    WorkflowExecution,
)


def _matches_conditions(condition_config: dict, payload: dict) -> bool:
    if not condition_config:
        return True
    min_score = condition_config.get("min_lead_score")
    if min_score is not None:
        score = payload.get("lead_score", 0)
        if score < int(min_score):
            return False
    source = condition_config.get("source")
    if source and payload.get("source") != source:
        return False
    priority = condition_config.get("priority")
    if priority and payload.get("priority") != priority:
        return False
    return True


def _render_template(text: str, payload: dict) -> str:
    result = text or ""
    for k, v in payload.items():
        result = result.replace(f"{{{{{k}}}}}", str(v or ""))
    return result


def trigger_workflows(workspace_id: int, trigger_type: str, payload: dict):
    """Evaluate and execute all active workflows matching trigger_type in the workspace."""
    workflows = AutomationWorkflow.query.filter_by(
        workspace_id=workspace_id,
        trigger_type=trigger_type,
        is_active=True,
    ).all()

    now = datetime.now(timezone.utc)
    for wf in workflows:
        if not _matches_conditions(wf.condition_config or {}, payload):
            db.session.add(
                WorkflowExecution(
                    workspace_id=workspace_id,
                    workflow_id=wf.id,
                    status="skipped",
                    trigger_payload=payload,
                    result_summary="Condition thresholds not met.",
                    executed_at=now,
                )
            )
            continue

        actions_taken = []
        try:
            for action in wf.actions_config or []:
                atype = action.get("type")
                if atype == "create_task":
                    title = _render_template(action.get("title") or "Follow up", payload)
                    task = Task(
                        workspace_id=workspace_id,
                        title=title,
                        description=_render_template(action.get("description") or "Auto-created by Nexora Automation", payload),
                        priority=action.get("priority") or "high",
                        status="todo",
                        due_date=date.today() + timedelta(days=int(action.get("due_days", 1))),
                        contact_id=payload.get("contact_id"),
                        lead_id=payload.get("lead_id"),
                        assigned_to=action.get("assigned_to") or payload.get("assigned_to"),
                    )
                    db.session.add(task)
                    actions_taken.append(f"Created task: {title}")

                elif atype == "notify_team":
                    title = _render_template(action.get("title") or wf.name, payload)
                    msg = _render_template(action.get("message") or "Automation triggered.", payload)
                    db.session.add(
                        Notification(
                            workspace_id=workspace_id,
                            title=title,
                            message=msg,
                            type="automation",
                            link="/crm/pipeline",
                        )
                    )
                    actions_taken.append(f"Notified team: {title}")

                elif atype == "assign_owner" and action.get("user_id"):
                    uid = int(action["user_id"])
                    if payload.get("lead_id"):
                        lead = Lead.query.filter_by(id=payload["lead_id"], workspace_id=workspace_id).first()
                        if lead:
                            lead.assigned_to = uid
                    if payload.get("contact_id"):
                        c = Contact.query.filter_by(id=payload["contact_id"], workspace_id=workspace_id).first()
                        if c:
                            c.assigned_to = uid
                    actions_taken.append(f"Assigned owner user #{uid}")

            wf.run_count = (wf.run_count or 0) + 1
            wf.last_run_at = now
            db.session.add(
                WorkflowExecution(
                    workspace_id=workspace_id,
                    workflow_id=wf.id,
                    status="success",
                    trigger_payload=payload,
                    result_summary="; ".join(actions_taken) or "Executed with no side effects.",
                    executed_at=now,
                )
            )
        except Exception as exc:
            db.session.add(
                WorkflowExecution(
                    workspace_id=workspace_id,
                    workflow_id=wf.id,
                    status="failed",
                    trigger_payload=payload,
                    error_message=str(exc),
                    executed_at=now,
                )
            )
