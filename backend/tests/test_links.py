"""Tests for the links we send by email: password reset and team invitations."""
from datetime import datetime, timedelta, timezone
import pytest
from flask_jwt_extended import create_access_token
from app import create_app
from app.blueprints import auth
from app.config import Config
from app.extensions import db
from app.models import User, Workspace, WorkspaceInvitation, WorkspaceMember


class LinksConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"


@pytest.fixture()
def app():
    app = create_app(LinksConfig)
    yield app
    with app.app_context():
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def register(client, name, **extra):
    return client.post("/api/auth/register", json={
        "name": name, "email": f"{name}@test.io", "password": "password123", **extra})


def login(client, name, password):
    return client.post("/api/auth/login", json={"email": f"{name}@test.io", "password": password})


@pytest.fixture()
def reset_link(client, monkeypatch):
    """Registers "asha" and returns a function that asks for a reset link."""
    register(client, "asha")
    sent = []
    monkeypatch.setattr(auth, "send_password_reset_email", lambda email, token: sent.append(token))

    def ask():
        client.post("/api/auth/forgot-password", json={"email": "asha@test.io"})
        return sent[-1]
    return ask


@pytest.fixture()
def invite(client):
    """Returns a function that invites an email as the owner and gives back the link token."""
    owner = bearer(register(client, "owner").get_json()["access_token"])

    def send(email, role="sales_rep"):
        res = client.post("/api/auth/workspace/invite", headers=owner, json={"email": email, "role": role})
        return res.get_json()["invite_token"]
    return send


# ---------- Password reset ----------

def test_reset_link_changes_the_password_only_once(client, reset_link):
    first, second = reset_link(), reset_link()
    send = lambda token, pw: client.post("/api/auth/reset-password", headers=bearer(token), json={"password": pw})
    assert send(first, "123").status_code == 400
    assert send(first, "new-password").status_code == 200
    assert login(client, "asha", "password123").status_code == 401
    assert login(client, "asha", "new-password").status_code == 200
    assert send(first, "again-password").status_code == 410
    assert send(second, "again-password").status_code == 410  # the older unused link stops too


def test_links_cannot_be_used_as_a_login(app, client, reset_link):
    with app.app_context():
        verify = create_access_token(identity="1", additional_claims={"purpose": "verify"})
        unknown = create_access_token(identity="1", additional_claims={"purpose": "other"})
    for token in (reset_link(), verify, unknown):
        for path in ("/api/auth/me", "/api/crm/contacts"):
            assert client.get(path, headers=bearer(token)).status_code == 401
    assert client.post("/api/auth/verify-email", headers=bearer(reset_link())).status_code == 401
    assert client.post("/api/auth/verify-email", headers=bearer(verify)).status_code == 200


def test_login_and_expired_link_cannot_reset(app, client, reset_link):
    token = login(client, "asha", "password123").get_json()["access_token"]
    assert client.post("/api/auth/reset-password", headers=bearer(token), json={"password": "hacked123"}).status_code == 403
    with app.app_context():
        old = create_access_token(identity="1", additional_claims={"purpose": "reset"}, expires_delta=timedelta(seconds=-5))
    res = client.post("/api/auth/reset-password", headers=bearer(old), json={"password": "hacked123"})
    assert res.status_code == 401 and "expired" in res.get_json()["error"]


def test_demo_reset_is_off_unless_the_setting_is_on(app, client):
    register(client, "asha")
    send = lambda email, pw: client.post("/api/auth/demo-reset-password", json={"email": email, "password": pw}).status_code
    mode = lambda: client.get("/api/auth/reset-options").get_json()["demo_reset"]
    assert mode() is False and send("asha@test.io", "new-password") == 404
    assert login(client, "asha", "password123").status_code == 200

    app.config["DEMO_PASSWORD_RESET"] = True
    assert mode() is True
    assert send("nobody@test.io", "new-password") == 404
    assert send("asha@test.io", "123") == 400
    assert send(" Asha@Test.io ", "new-password") == 200
    assert login(client, "asha", "password123").status_code == 401
    assert login(client, "asha", "new-password").status_code == 200


# ---------- Invitations ----------

def test_new_person_joins_the_company_without_an_extra_one(app, client, invite):
    token = invite("ravi@test.io")
    info = client.post("/api/auth/workspace/invite-info", json={"token": token}).get_json()
    assert (info["email"], info["role"], info["has_account"]) == ("ravi@test.io", "sales_rep", False)
    assert register(client, "thief", invite_token=token).status_code == 403

    res = register(client, "ravi", invite_token=token)
    assert res.status_code == 201 and res.get_json()["workspace"]["role"] == "sales_rep"
    spaces = login(client, "ravi", "password123").get_json()["workspaces"]
    assert [w["role"] for w in spaces] == ["sales_rep"]
    with app.app_context():
        assert Workspace.query.count() == 1 and User.query.filter_by(email="thief@test.io").first() is None
    assert register(client, "ravi2", invite_token=token).status_code == 404  # used links stop working


def test_existing_person_joins_only_with_the_invited_email(app, client, invite):
    ravi = register(client, "ravi").get_json()
    thief = register(client, "thief").get_json()
    token = invite("ravi@test.io")
    accept = lambda who: client.post("/api/auth/workspace/accept-invite", headers=bearer(who["access_token"]), json={"token": token})
    assert accept(thief).status_code == 403
    assert accept(ravi).status_code == 200
    assert accept(ravi).status_code == 404
    with app.app_context():
        team = WorkspaceMember.query.filter_by(workspace_id=1).all()
        assert {(m.user_id, m.role) for m in team} == {(1, "owner"), (ravi["user"]["id"], "sales_rep")}


def test_old_expired_and_wrong_invites_are_refused(app, client, invite):
    info = lambda token: client.post("/api/auth/workspace/invite-info", json={"token": token}).status_code
    first, second = invite("ravi@test.io", "admin"), invite("ravi@test.io", "viewer")
    assert (info(first), info(second)) == (404, 200)
    for bad in ("", None, 5, ["x"], "wrong"):
        assert info(bad) == 404
    with app.app_context():
        WorkspaceInvitation.query.update({"expires_at": datetime.now(timezone.utc) - timedelta(days=1)})
        db.session.commit()
    assert info(second) == 410


def test_link_is_shown_in_the_terminal_without_a_mail_server(client, invite, caplog):
    token = invite("ravi@test.io")
    shown = [r.getMessage() for r in caplog.records if r.levelname == "WARNING"]
    assert any(f"/accept-invite?token={token}" in m and "<a" not in m for m in shown)
