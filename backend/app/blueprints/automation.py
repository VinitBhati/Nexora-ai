"""Marketing Automation Workflows blueprint."""
from flask import Blueprint, jsonify, request
from app.extensions import db
from app.models import AutomationWorkflow, WorkflowExecution
from app.services.automation_engine import trigger_workflows
from app.security.decorators import require_permission

automation_bp = Blueprint("automation", __name__, url_prefix="/api/automation")


def _serialize_workflow(w: AutomationWorkflow) -> dict:
    return {
        "id": w.id,
        "name": w.name,
        "description": w.description,
        "trigger_type": w.trigger_type,
        "condition_config": w.condition_config or {},
        "actions_config": w.actions_config or [],
        "is_active": w.is_active,
        "run_count": w.run_count,
        "last_run_at": w.last_run_at.isoformat() if w.last_run_at else None,
        "created_at": w.created_at.isoformat(),
    }


@automation_bp.get("/workflows")
@require_permission("automation.read")
def list_workflows(ws_id, _member):
    items = AutomationWorkflow.query.filter_by(workspace_id=ws_id).order_by(AutomationWorkflow.created_at.desc()).all()
    logs = WorkflowExecution.query.filter_by(workspace_id=ws_id).order_by(WorkflowExecution.executed_at.desc()).limit(30).all()
    return jsonify({
        "workflows": [_serialize_workflow(w) for w in items],
        "executions": [
            {
                "id": ex.id,
                "workflow_id": ex.workflow_id,
                "status": ex.status,
                "result_summary": ex.result_summary,
                "error_message": ex.error_message,
                "executed_at": ex.executed_at.isoformat(),
            }
            for ex in logs
        ],
    })


@automation_bp.post("/workflows")
@require_permission("automation.manage")
def create_workflow(ws_id, member):
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    trigger_type = (data.get("trigger_type") or "").strip()
    if not name or not trigger_type:
        return jsonify({"error": "name and trigger_type are required"}), 400

    wf = AutomationWorkflow(
        workspace_id=ws_id,
        name=name,
        description=data.get("description"),
        trigger_type=trigger_type,
        condition_config=data.get("condition_config") or {},
        actions_config=data.get("actions_config") or [],
        is_active=bool(data.get("is_active", True)),
        created_by=member.user_id,
    )
    db.session.add(wf)
    db.session.commit()
    return jsonify({"workflow": _serialize_workflow(wf)}), 201


@automation_bp.patch("/workflows/<int:wf_id>/toggle")
@require_permission("automation.manage")
def toggle_workflow(ws_id, _member, wf_id):
    wf = AutomationWorkflow.query.filter_by(id=wf_id, workspace_id=ws_id).first()
    if not wf:
        return jsonify({"error": "Workflow not found"}), 404
    wf.is_active = not wf.is_active
    db.session.commit()
    return jsonify({"workflow": _serialize_workflow(wf)})


@automation_bp.post("/workflows/<int:wf_id>/test")
@require_permission("automation.manage")
def test_workflow(ws_id, member, wf_id):
    wf = AutomationWorkflow.query.filter_by(id=wf_id, workspace_id=ws_id).first()
    if not wf:
        return jsonify({"error": "Workflow not found"}), 404
    trigger_workflows(
        ws_id,
        wf.trigger_type,
        {"contact_name": "Sample Lead", "lead_score": 85, "source": "test_run", "assigned_to": member.user_id},
    )
    db.session.commit()
    return jsonify({"message": "Test execution completed"})


@automation_bp.delete("/workflows/<int:wf_id>")
@require_permission("automation.manage")
def delete_workflow(ws_id, _member, wf_id):
    wf = AutomationWorkflow.query.filter_by(id=wf_id, workspace_id=ws_id).first()
    if not wf:
        return jsonify({"error": "Workflow not found"}), 404
    WorkflowExecution.query.filter_by(workflow_id=wf.id, workspace_id=ws_id).delete()
    db.session.delete(wf)
    db.session.commit()
    return jsonify({"message": "Workflow deleted"})
