"""Access tests: what each role may open, and which rows it may see."""
import pytest
from app import create_app
from app.config import Config
from app.extensions import db
from app.models import (
    AnalyticsDaily, Company, Contact, Conversation, EmailLog, Interaction, Lead, Notification,
    PipelineStage, Post, SupportTicket, Task, User, WorkspaceMember,
)
from app.security.decorators import require_permission
from app.security.permissions import ROLE_PERMISSIONS, has_permission
from app.services.migration_service import ensure_schema_updates
from datetime import date, datetime, timedelta, timezone
from sqlalchemy import text

ALL_ROLES = sorted(ROLE_PERMISSIONS)


class RbacConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    GROQ_API_KEY = ""


@pytest.fixture()
def app():
    app = create_app(RbacConfig)
    yield app
    with app.app_context():
        db.drop_all()


def _register(client, name):
    data = client.post("/api/auth/register", json={
        "name": name, "email": f"{name}@test.io", "password": "password123",
    }).get_json()
    return data["user"]["id"], data["access_token"], data["workspace"]["id"]


@pytest.fixture()
def team(app):
    """One workspace with a person in every role, plus sample customers."""
    client = app.test_client()
    owner_id, owner_token, ws = _register(client, "owner")
    ids, headers = {"owner": owner_id}, {}
    tokens = {"owner": owner_token}
    for name in [r for r in ALL_ROLES if r != "owner"] + ["sales_two"]:
        ids[name], tokens[name], _ = _register(client, name)
    for name, token in tokens.items():
        headers[name] = {"Authorization": f"Bearer {token}", "X-Workspace-Id": str(ws)}

    with app.app_context():
        for name, uid in ids.items():
            if name != "owner":
                role = "sales_rep" if name == "sales_two" else name
                db.session.add(WorkspaceMember(workspace_id=ws, user_id=uid, role=role))
        stage = PipelineStage.query.filter_by(workspace_id=ws).order_by(PipelineStage.position).first()
        rows = {}
        for key, who in (("mine", "sales_rep"), ("other", "sales_two"), ("nobody", None)):
            uid = ids[who] if who else None
            comp = Company(workspace_id=ws, name=f"{key} company")
            db.session.add(comp)
            db.session.flush()
            c = Contact(workspace_id=ws, full_name=f"{key} customer", email=f"{key}@c.io", company_id=comp.id,
                        assigned_to=uid, lead_score=50 if key == "mine" else 90)
            db.session.add(c)
            db.session.flush()
            lead = Lead(workspace_id=ws, contact_id=c.id, stage_id=stage.id, title=f"{key} deal",
                        estimated_value=100 if key == "mine" else 1000, assigned_to=uid)
            db.session.add_all([lead, Interaction(workspace_id=ws, contact_id=c.id, type="comment", content=f"{key} secret comment", sentiment_label="negative")])
            agent = ids["support_agent"] if key == "mine" else owner_id
            tk = SupportTicket(workspace_id=ws, ticket_code=f"T-{key}", subject=f"{key} ticket", description="d", contact_id=c.id, assigned_to=agent)
            cv = Conversation(workspace_id=ws, subject=f"{key} chat", contact_id=c.id, assigned_to=agent)
            ts = Task(workspace_id=ws, title=f"{key} task", assigned_to=uid or owner_id)
            em = EmailLog(workspace_id=ws, to_email=f"{key}@c.io", subject=f"{key} email", sent_by=uid or owner_id)
            db.session.add_all([tk, cv, ts, em])
            db.session.flush()
            rows[key] = {"contact": c.id, "company": comp.id, "lead": lead.id, "ticket": tk.id, "chat": cv.id, "task": ts.id}
        db.session.add_all([
            Notification(workspace_id=ws, title="Hot Lead Alert", message="other customer is hot"),
            Notification(workspace_id=ws, title="For sales", message="hello", user_id=ids["sales_rep"]),
            AnalyticsDaily(workspace_id=ws, metric_date=date.today(), impressions=500, engagements=40),
        ])
        db.session.commit()
        stage_id = stage.id
    return {"client": client, "h": headers, "ids": ids, "rows": rows, "ws": ws, "stage": stage_id}


# ---------- 1. The rules table ----------

# Which roles may open which page data. This is the approved access table.
MANAGERS = {"owner", "admin", "manager"}
PAGE_ACCESS = {
    "/api/analytics/overview": set(ALL_ROLES),
    "/api/notifications": set(ALL_ROLES),
    "/api/tasks": MANAGERS | {"sales_rep", "support_agent", "editor"},
    "/api/crm/contacts": MANAGERS | {"sales_rep"},
    "/api/crm/companies": MANAGERS | {"sales_rep"},
    "/api/crm/pipeline": MANAGERS | {"sales_rep"},
    "/api/email/logs": MANAGERS | {"sales_rep"},
    "/api/email/templates": MANAGERS | {"sales_rep"},
    "/api/crm/contacts/export": MANAGERS,
    "/api/inbox/conversations": MANAGERS | {"support_agent"},
    "/api/tickets": MANAGERS | {"support_agent"},
    "/api/social/posts": MANAGERS | {"editor"},
    "/api/social/accounts": MANAGERS | {"editor"},
    "/api/media": MANAGERS | {"editor"},
    "/api/campaigns": MANAGERS | {"editor"},
    "/api/forms": MANAGERS | {"editor"},
    "/api/analytics/modules": MANAGERS | {"analyst", "viewer"},
    "/api/analytics/reports": MANAGERS | {"analyst", "viewer"},
    "/api/analytics/export": MANAGERS | {"analyst", "viewer"},
    "/api/automation/workflows": {"owner", "admin"},
    "/api/auth/audit-logs": {"owner", "admin"},
    "/api/auth/workspace/members": MANAGERS,
}


def test_each_role_opens_only_its_own_pages(team):
    for path, allowed in PAGE_ACCESS.items():
        for role in ALL_ROLES:
            status = team["client"].get(path, headers=team["h"][role]).status_code
            assert status == (200 if role in allowed else 403), f"{role} -> {path} gave {status}"


# Routes that are open on purpose: public ones, or a user's own account.
OPEN_ROUTES = {
    "/api/health",
    "/api/auth/register", "/api/auth/login", "/api/auth/forgot-password",
    "/api/auth/reset-options", "/api/auth/demo-reset-password",
    "/api/auth/me", "/api/auth/profile", "/api/auth/change-password", "/api/auth/preferences",
    "/api/auth/verify-email", "/api/auth/resend-verification", "/api/auth/reset-password",
    "/api/auth/workspaces", "/api/auth/workspace/accept-invite", "/api/auth/workspace/invite-info",
    "/api/forms/public/<slug>/submit",
}


def test_every_route_has_a_permission(app):
    """Fails if someone adds a new route and forgets to protect it."""
    unprotected = {
        rule.rule for rule in app.url_map.iter_rules()
        if rule.rule.startswith("/api") and not hasattr(app.view_functions[rule.endpoint], "required_permission")
    }
    assert unprotected == OPEN_ROUTES


def test_wrong_permission_name_and_unknown_role():
    with pytest.raises(ValueError):
        require_permission("contacts.raed")
    assert has_permission("hacker", "contacts.read") is False


# ---------- 2. Only my rows ----------

def _names(items, key):
    return {i[key] for i in items}


def test_sales_rep_sees_only_own_records(team):
    get = lambda p: team["client"].get(p, headers=team["h"]["sales_rep"]).get_json()
    assert _names(get("/api/crm/contacts")["contacts"], "full_name") == {"mine customer"}
    assert _names(get("/api/crm/companies")["companies"], "name") == {"mine company"}
    assert _names(get("/api/crm/pipeline")["leads"], "title") == {"mine deal"}
    assert _names(get("/api/tasks")["tasks"], "title") == {"mine task"}
    assert _names(get("/api/email/logs")["logs"], "subject") == {"mine email"}


def test_support_agent_sees_only_own_records(team):
    get = lambda p: team["client"].get(p, headers=team["h"]["support_agent"]).get_json()
    assert _names(get("/api/tickets")["tickets"], "subject") == {"mine ticket"}
    assert _names(get("/api/inbox/conversations")["conversations"], "subject") == {"mine chat"}


@pytest.mark.parametrize("role", sorted(MANAGERS))
def test_managers_see_everything(team, role):
    get = lambda p: team["client"].get(p, headers=team["h"][role]).get_json()
    assert len(get("/api/crm/contacts")["contacts"]) == 3
    assert len(get("/api/crm/pipeline")["leads"]) == 3
    assert len(get("/api/tickets")["tickets"]) == 3


def test_changing_the_id_does_not_open_other_records(team):
    c, h, other = team["client"], team["h"], team["rows"]["other"]
    sales, support = h["sales_rep"], h["support_agent"]
    calls = [
        (c.get, f"/api/crm/contacts/{other['contact']}", None, sales),
        (c.get, f"/api/crm/contacts/{other['contact']}/360", None, sales),
        (c.get, f"/api/ai/lead-score/{other['contact']}", None, sales),
        (c.patch, f"/api/crm/contacts/{other['contact']}", {"notes": "x"}, sales),
        (c.post, f"/api/crm/contacts/{other['contact']}/interactions", {"content": "x"}, sales),
        (c.patch, f"/api/crm/leads/{other['lead']}", {"title": "x"}, sales),
        (c.patch, f"/api/crm/leads/{other['lead']}/stage", {"stage_id": team["stage"]}, sales),
        (c.patch, f"/api/tasks/{other['task']}", {"title": "x"}, sales),
        (c.delete, f"/api/tasks/{other['task']}", None, sales),
        (c.get, f"/api/tickets/{other['ticket']}", None, support),
        (c.patch, f"/api/tickets/{other['ticket']}", {"status": "closed"}, support),
        (c.post, f"/api/tickets/{other['ticket']}/comments", {"body": "x"}, support),
        (c.get, f"/api/inbox/conversations/{other['chat']}", None, support),
        (c.post, f"/api/inbox/conversations/{other['chat']}/messages", {"body": "x"}, support),
        (c.post, f"/api/inbox/conversations/{other['chat']}/ai-suggest", {}, support),
    ]
    for method, path, body, headers in calls:
        kwargs = {"json": body} if body is not None else {}
        assert method(path, headers=headers, **kwargs).status_code == 404, path


def test_linking_a_hidden_customer_is_refused(team):
    c, h, rows = team["client"], team["h"], team["rows"]
    hidden = rows["other"]["contact"]
    lead = {"contact_id": hidden, "stage_id": team["stage"], "title": "t"}
    assert c.post("/api/crm/leads", json=lead, headers=h["sales_rep"]).status_code == 404
    assert c.post("/api/tasks", json={"title": "t", "contact_id": hidden}, headers=h["sales_rep"]).status_code == 404
    ticket = {"subject": "s", "description": "d", "contact_id": hidden}
    assert c.post("/api/tickets", json=ticket, headers=h["support_agent"]).status_code == 404
    assert c.post("/api/inbox/conversations", json={"contact_id": hidden}, headers=h["support_agent"]).status_code == 404
    # A customer they already serve is fine.
    ticket["contact_id"] = rows["mine"]["contact"]
    assert c.post("/api/tickets", json=ticket, headers=h["support_agent"]).status_code == 201


def test_customer_of_another_company_cannot_be_linked(team):
    """An owner of company B must not reach a customer of company A by id."""
    c = team["client"]
    _, token, ws_b = _register(c, "stranger")
    h = {"Authorization": f"Bearer {token}", "X-Workspace-Id": str(ws_b)}
    foreign = team["rows"]["mine"]["contact"]
    assert c.post("/api/tickets", json={"subject": "s", "description": "d", "contact_id": foreign}, headers=h).status_code == 404
    assert c.post("/api/inbox/conversations", json={"contact_id": foreign}, headers=h).status_code == 404
    assert c.post("/api/tasks", json={"title": "t", "contact_id": foreign}, headers=h).status_code == 404


# ---------- 3. Search, AI, dashboard and notifications ----------

def test_search_and_ai_brain_follow_the_same_rules(team):
    c, h = team["client"], team["h"]
    found = c.get("/api/search?q=customer", headers=h["sales_rep"]).get_json()["results"]
    assert _names(found, "title") == {"mine customer"}
    assert c.get("/api/search?q=customer", headers=h["viewer"]).get_json()["results"] == []
    assert _names(c.get("/api/search?q=other", headers=h["support_agent"]).get_json()["results"], "title") == set()

    ask = lambda role, q: c.post("/api/ai/brain/chat", json={"question": q}, headers=h[role])
    answer = ask("sales_rep", "Which leads should I contact today?").get_json()["answer"]
    assert "mine customer" in answer and "other customer" not in answer and "nobody customer" not in answer
    assert "other" not in ask("sales_rep", "Show negative feedback").get_json()["answer"]
    assert "do not have access" in ask("sales_rep", "Best campaign?").get_json()["answer"]
    assert "other customer" in ask("manager", "Which leads should I contact today?").get_json()["answer"]
    assert ask("editor", "Which leads?").status_code == 403


def test_dashboard_numbers_match_the_role(team):
    get = lambda role: team["client"].get("/api/analytics/overview", headers=team["h"][role])
    sales = get("sales_rep").get_json()
    assert (sales["kpis"]["contacts_count"], sales["kpis"]["pipeline_value"]) == (1, 100)
    assert "other" not in get("sales_rep").get_data(as_text=True)
    # Totals, but no customer names.
    for role in ("analyst", "viewer"):
        data = get(role)
        assert data.get_json()["kpis"]["contacts_count"] == 3
        assert "customer" not in data.get_data(as_text=True) and "secret" not in data.get_data(as_text=True)
    support = get("support_agent").get_json()
    assert (support["kpis"]["open_tickets"], support["kpis"]["pipeline_value"]) == (1, 0)
    editor = get("editor").get_json()
    assert (editor["kpis"]["total_impressions"], editor["kpis"]["contacts_count"]) == (500, 0)
    assert get("owner").get_json()["kpis"]["pipeline_value"] == 2100


def test_notifications_are_personal(team):
    c, h = team["client"], team["h"]
    titles = lambda role: _names(c.get("/api/notifications", headers=h[role]).get_json()["notifications"], "title")
    assert titles("sales_rep") == {"For sales"}
    assert titles("viewer") == set()
    assert titles("owner") == {"Hot Lead Alert"}
    c.post("/api/notifications/read-all", headers=h["viewer"])
    assert c.get("/api/notifications", headers=h["sales_rep"]).get_json()["unread_count"] == 1


# ---------- 4. Giving work to people ----------

def test_new_records_belong_to_the_user_who_made_them(team):
    c, h, ids = team["client"], team["h"], team["ids"]
    made = c.post("/api/crm/contacts", json={"full_name": "New one"}, headers=h["sales_rep"]).get_json()["contact"]
    assert made["assigned_to"] == ids["sales_rep"]
    c.post("/api/crm/contacts/import", json={"contacts": [{"full_name": "Imported"}]}, headers=h["sales_rep"])
    seen = _names(c.get("/api/crm/contacts", headers=h["sales_rep"]).get_json()["contacts"], "full_name")
    assert seen == {"mine customer", "New one", "Imported"}
    chat = c.post("/api/inbox/conversations", json={"subject": "hi"}, headers=h["support_agent"]).get_json()["conversation"]
    assert c.get(f"/api/inbox/conversations/{chat['id']}", headers=h["support_agent"]).status_code == 200


def test_only_managers_can_give_records_to_others(team):
    c, h, ids, rows = team["client"], team["h"], team["ids"], team["rows"]
    mine = rows["mine"]
    for role, path in (("sales_rep", f"/api/crm/contacts/{mine['contact']}"), ("sales_rep", f"/api/crm/leads/{mine['lead']}"),
                       ("sales_rep", f"/api/tasks/{mine['task']}"), ("support_agent", f"/api/tickets/{mine['ticket']}"),
                       ("support_agent", f"/api/inbox/conversations/{mine['chat']}")):
        for target in (ids["owner"], None):
            assert c.patch(path, json={"assigned_to": target}, headers=h[role]).status_code == 403, path

    # A manager gives an unassigned customer to a sales rep: the customer AND the open deal appear.
    url = f"/api/crm/contacts/{rows['nobody']['contact']}"
    assert c.patch(url, json={"assigned_to": ids["sales_rep"]}, headers=h["manager"]).status_code == 200
    deals = c.get("/api/crm/pipeline", headers=h["sales_rep"]).get_json()["leads"]
    assert _names(deals, "title") == {"mine deal", "nobody deal"}
    # Not to a person outside the company.
    assert c.patch(url, json={"assigned_to": 99999}, headers=h["manager"]).status_code == 404


def test_delete_is_only_for_owner_and_admin(team):
    c, h, rows = team["client"], team["h"], team["rows"]["mine"]
    for role in ("manager", "sales_rep", "editor", "viewer"):
        assert c.delete(f"/api/crm/leads/{rows['lead']}", headers=h[role]).status_code == 403
        assert c.delete(f"/api/crm/contacts/{rows['contact']}", headers=h[role]).status_code == 403
    assert c.delete(f"/api/crm/leads/{rows['lead']}", headers=h["admin"]).status_code == 200


def test_login_returns_the_permission_list(team):
    res = team["client"].get("/api/auth/me", headers=team["h"]["sales_rep"]).get_json()
    shared = next(w for w in res["workspaces"] if w["id"] == team["ws"])
    assert "contacts.read" in shared["permissions"] and "contacts.export" not in shared["permissions"]


# ---------- 5. Posts and the calendar (the calendar uses the same list) ----------

@pytest.fixture()
def posts(app, team):
    past = datetime.now(timezone.utc) - timedelta(hours=1)
    with app.app_context():
        made = {}
        for key, uid in (("mine", team["ids"]["editor"]), ("other", team["ids"]["admin"]), ("nobody", None)):
            post = Post(workspace_id=team["ws"], created_by=team["ids"]["owner"], assigned_to=uid, title=f"{key} post",
                        body="b", status="scheduled", scheduled_at=past)
            db.session.add(post)
            db.session.flush()
            made[key] = post.id
        db.session.commit()
    return made


def _post_titles(team, role, status=None):
    url = "/api/social/posts" + (f"?status={status}" if status else "")
    return _names(team["client"].get(url, headers=team["h"][role]).get_json()["posts"], "title")


def test_editor_works_only_on_own_posts(team, posts):
    c, h = team["client"], team["h"]["editor"]
    assert _post_titles(team, "editor") == {"mine post"}
    assert _post_titles(team, "manager") == {"mine post", "other post", "nobody post"}
    url = f"/api/social/posts/{posts['other']}"
    assert c.patch(url, json={"title": "x"}, headers=h).status_code == 404
    assert c.post(f"{url}/publish", headers=h).status_code == 404
    assert c.delete(url, headers=h).status_code == 404
    found = c.get("/api/search?q=post", headers=h).get_json()["results"]
    assert _names(found, "title") == {"mine post"}


def test_run_scheduled_publishes_only_visible_posts(team, posts):
    run = lambda role: team["client"].post("/api/social/posts/run-scheduled", headers=team["h"][role]).get_json()
    assert run("editor")["published_ids"] == [posts["mine"]]
    assert _post_titles(team, "manager", "scheduled") == {"other post", "nobody post"}
    assert run("manager")["published_count"] == 2


def test_giving_a_post_to_someone(team, posts):
    c, h, ids = team["client"], team["h"], team["ids"]
    url = f"/api/social/posts/{posts['nobody']}"
    assert c.patch(url, json={"assigned_to": ids["editor"]}, headers=h["manager"]).status_code == 200
    assert _post_titles(team, "editor") == {"mine post", "nobody post"}
    assert c.patch(url, json={"assigned_to": ids["owner"]}, headers=h["editor"]).status_code == 403
    new = lambda role, **extra: c.post("/api/social/posts", json={"title": f"new by {role}", "body": "b", **extra}, headers=h[role])
    assert new("editor").get_json()["post"]["assigned_to"] == ids["editor"]
    assert new("manager").get_json()["post"]["assigned_to"] is None
    assert new("manager", assigned_to=ids["editor"]).get_json()["post"]["assigned_to"] == ids["editor"]
    assert new("editor", assigned_to=ids["owner"]).status_code == 403


def test_work_is_only_given_to_people_who_can_open_it(team, posts):
    c, h, ids, mine = team["client"], team["h"]["manager"], team["ids"], team["rows"]["mine"]
    cases = [
        (f"/api/social/posts/{posts['mine']}", "editor", "sales_rep"),
        (f"/api/crm/contacts/{mine['contact']}", "sales_rep", "support_agent"),
        (f"/api/crm/leads/{mine['lead']}", "sales_rep", "editor"),
        (f"/api/tickets/{mine['ticket']}", "support_agent", "sales_rep"),
        (f"/api/inbox/conversations/{mine['chat']}", "support_agent", "editor"),
        (f"/api/tasks/{mine['task']}", "editor", "viewer"),
    ]
    for path, right, wrong in cases:
        assert c.patch(path, json={"assigned_to": ids[wrong]}, headers=h).status_code == 400, path
        assert c.patch(path, json={"assigned_to": ids[right]}, headers=h).status_code == 200, path


def test_old_database_gets_the_new_post_column():
    app = create_app(RbacConfig)
    client = app.test_client()
    owner_id, _, ws = _register(client, "old_owner")
    editor_id, _, _ = _register(client, "old_editor")
    with app.app_context():
        db.session.add(WorkspaceMember(workspace_id=ws, user_id=editor_id, role="editor"))
        for uid, title in ((owner_id, "by owner"), (editor_id, "by editor")):
            db.session.add(Post(workspace_id=ws, created_by=uid, title=title, body="b"))
        db.session.commit()
        db.session.execute(text("DROP INDEX ix_posts_assigned_to"))
        db.session.execute(text("CREATE TABLE p2 AS SELECT * FROM posts"))
        cols = [r[1] for r in db.session.execute(text("PRAGMA table_info(p2)")) if r[1] != "assigned_to"]
        db.session.execute(text("DROP TABLE posts"))
        db.session.execute(text(f"CREATE TABLE posts AS SELECT {', '.join(cols)} FROM p2"))
        db.session.commit()
        ensure_schema_updates()
        owners = {p.title: p.assigned_to for p in Post.query.all()}
        assert owners == {"by owner": None, "by editor": editor_id}
