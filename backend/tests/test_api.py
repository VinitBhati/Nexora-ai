"""Comprehensive API, RBAC, workspace isolation, and cross-module integration tests for Nexora AI."""
import pytest
from app import create_app
from app.config import Config
from app.extensions import db


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"


@pytest.fixture()
def client():
    app = create_app(TestConfig)
    with app.test_client() as client:
        yield client
    with app.app_context():
        db.drop_all()


def _register_user(client, name, email, workspace_name):
    res = client.post("/api/auth/register", json={
        "name": name,
        "email": email,
        "password": "password123",
        "workspace_name": workspace_name,
    })
    assert res.status_code == 201
    data = res.get_json()
    return {
        "token": data["access_token"],
        "workspace_id": data["workspace"]["id"],
        "headers": {
            "Authorization": f"Bearer {data['access_token']}",
            "X-Workspace-Id": str(data["workspace"]["id"]),
        },
    }


def test_health(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.get_json()["status"] == "ok"


def test_full_mvp_flow(client):
    auth = _register_user(client, "Test User", "test@nexora.ai", "Test Studio")
    headers = auth["headers"]

    acc = client.post("/api/social/accounts/connect-demo", json={"platform": "linkedin"}, headers=headers)
    assert acc.status_code == 201
    acc_id = acc.get_json()["id"]

    ai_res = client.post("/api/ai/generate-content", json={
        "prompt": "Nexora AI launch",
        "tone": "professional",
        "platform": "linkedin",
    }, headers=headers)
    assert ai_res.status_code == 200
    ai_data = ai_res.get_json()
    assert "content" in ai_data and len(ai_data["hashtags"]) > 0

    post_res = client.post("/api/social/posts", json={
        "title": "Launch Post",
        "body": ai_data["content"],
        "hashtags": ai_data["hashtags"],
        "ai_generated": True,
        "target_account_ids": [acc_id],
        "action": "publish",
    }, headers=headers)
    assert post_res.status_code == 201
    assert post_res.get_json()["post"]["status"] == "published"

    c_res = client.post("/api/crm/contacts", json={
        "full_name": "Maya Singh",
        "email": "maya@example.com",
        "social_platform": "linkedin",
        "social_handle": "/in/mayasingh",
    }, headers=headers)
    assert c_res.status_code == 201
    c_id = c_res.get_json()["contact"]["id"]

    ix_res = client.post(f"/api/crm/contacts/{c_id}/interactions", json={
        "type": "comment",
        "content": "Love this! Interested in team pricing.",
    }, headers=headers)
    assert ix_res.status_code == 201
    assert ix_res.get_json()["contact"]["lead_score"] > 20

    ov = client.get("/api/analytics/overview", headers=headers)
    assert ov.status_code == 200
    assert ov.get_json()["kpis"]["published_posts"] == 1
    assert ov.get_json()["kpis"]["contacts_count"] == 1


def test_workspace_isolation(client):
    user_a = _register_user(client, "Alice", "alice@nexora.ai", "Alice Studio")
    user_b = _register_user(client, "Bob", "bob@nexora.ai", "Bob Studio")

    c_res = client.post("/api/crm/contacts", json={"full_name": "Secret Lead"}, headers=user_a["headers"])
    assert c_res.status_code == 201

    # Bob tries to access Alice's workspace via header -> 403
    forbidden = client.get(
        "/api/crm/contacts",
        headers={
            "Authorization": f"Bearer {user_b['token']}",
            "X-Workspace-Id": str(user_a["workspace_id"]),
        },
    )
    assert forbidden.status_code == 403

    # Bob's own workspace has 0 contacts
    bob_contacts = client.get("/api/crm/contacts", headers=user_b["headers"])
    assert bob_contacts.status_code == 200
    assert len(bob_contacts.get_json()["contacts"]) == 0


def test_enterprise_modules_and_automation(client):
    auth = _register_user(client, "Admin User", "admin@nexora.ai", "Enterprise Co")
    headers = auth["headers"]

    # 1. Create Company & Contact & Customer 360
    comp = client.post("/api/crm/companies", json={"name": "Velox Labs", "industry": "SaaS"}, headers=headers)
    assert comp.status_code == 201

    contact = client.post("/api/crm/contacts", json={
        "full_name": "Arjun Mehta",
        "email": "arjun@veloxlabs.io",
        "company": "Velox Labs",
        "lead_score": 85,
    }, headers=headers)
    assert contact.status_code == 201
    c_id = contact.get_json()["contact"]["id"]

    # 2. Create Automation Workflow (lead_created -> create_task)
    wf = client.post("/api/automation/workflows", json={
        "name": "Hot Lead Task",
        "trigger_type": "lead_created",
        "condition_config": {"min_lead_score": 70},
        "actions_config": [{"type": "create_task", "title": "Call {{contact_name}}", "priority": "high"}],
    }, headers=headers)
    assert wf.status_code == 201

    # 3. Create Campaign & Lead -> triggers Automation!
    camp = client.post("/api/campaigns", json={"name": "Q4 Launch", "budget": 1000}, headers=headers)
    assert camp.status_code == 201
    camp_id = camp.get_json()["campaign"]["id"]

    pipe = client.get("/api/crm/pipeline", headers=headers).get_json()
    stage_id = pipe["stages"][0]["id"]
    lead = client.post("/api/crm/leads", json={
        "contact_id": c_id,
        "stage_id": stage_id,
        "campaign_id": camp_id,
        "title": "Velox 10-Seat Deal",
        "estimated_value": 5000,
    }, headers=headers)
    assert lead.status_code == 201

    tasks = client.get("/api/tasks", headers=headers).get_json()["tasks"]
    assert any("Call Arjun Mehta" in t["title"] for t in tasks)

    # 4. Customer 360
    c360 = client.get(f"/api/crm/contacts/{c_id}/360", headers=headers)
    assert c360.status_code == 200
    assert len(c360.get_json()["leads"]) == 1
    assert "next_best_action" in c360.get_json()["ai_intelligence"]

    # 5. Unified Inbox + Convert to Lead
    conv = client.post("/api/inbox/conversations", json={
        "platform": "instagram",
        "subject": "DM about pricing",
        "body": "Hi, can you share pricing?",
    }, headers=headers)
    assert conv.status_code == 201
    conv_id = conv.get_json()["conversation"]["id"]
    conv_lead = client.post(f"/api/inbox/conversations/{conv_id}/convert-lead", headers=headers)
    assert conv_lead.status_code == 201

    # 6. Support Ticket + AI Triage
    tk = client.post("/api/tickets", json={
        "subject": "OAuth token issue",
        "description": "Our Instagram token failed to refresh today, urgent!",
    }, headers=headers)
    assert tk.status_code == 201
    assert tk.get_json()["ticket"]["category"] == "integrations"
    assert tk.get_json()["ticket"]["priority"] == "high"

    # 7. Public Lead Capture Form
    form = client.post("/api/forms", json={"name": "Demo Request"}, headers=headers)
    assert form.status_code == 201
    slug = form.get_json()["form"]["slug"]
    sub = client.post(f"/api/forms/public/{slug}/submit", json={
        "full_name": "Web Prospect",
        "email": "web@prospect.io",
        "company": "Prospect Inc",
    })
    assert sub.status_code == 201

    # 8. Nexora AI Brain + Global Search + Module Analytics
    brain = client.post("/api/ai/brain/chat", json={"question": "Which leads should I contact today?"}, headers=headers)
    assert brain.status_code == 200
    assert "Arjun Mehta" in brain.get_json()["answer"]

    search = client.get("/api/search?q=Velox", headers=headers)
    assert search.status_code == 200
    assert len(search.get_json()["results"]) >= 2

    mod_analytics = client.get("/api/analytics/modules", headers=headers)
    assert mod_analytics.status_code == 200
    assert mod_analytics.get_json()["support"]["total"] == 1
