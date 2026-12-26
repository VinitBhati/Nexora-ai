"""The demo logins must show different data for each person."""
import pytest
from app import create_app
from app.config import Config
from app.extensions import db
from app.models import Contact, User
from app.seed import seed_demo_data
from app.seed_team import DEMO_TEAM, seed_demo_team


class DemoConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"


@pytest.fixture()
def app():
    app = create_app(DemoConfig)
    with app.app_context():
        seed_demo_data()
        seed_demo_team()
    yield app
    with app.app_context():
        db.drop_all()


def _login(app, email, password):
    client = app.test_client()
    data = client.post("/api/auth/login", json={"email": email, "password": password}).get_json()
    headers = {"Authorization": f"Bearer {data['access_token']}", "X-Workspace-Id": str(data["workspaces"][0]["id"])}
    return lambda path: client.get(f"/api{path}", headers=headers).get_json()


def _demo(app, key):
    _, email, password, _ = DEMO_TEAM[key]
    return _login(app, email, password)


def _customers(get):
    return {c["full_name"] for c in get("/crm/contacts")["contacts"]}


def test_two_sales_people_see_different_customers(app):
    one, two = _demo(app, "sales1"), _demo(app, "sales2")
    assert _customers(one) == {"Arjun Mehta", "Neeraj Bansal", "Kavya Menon"}
    assert _customers(two) == {"Priya Nair", "Vikram Desai", "Sneha Pillai"}
    assert one("/analytics/overview")["kpis"]["pipeline_value"] == 4200 + 5200 + 1500
    assert two("/analytics/overview")["kpis"]["pipeline_value"] == 1800 + 8400
    assert len(one("/tasks")["tasks"]) == len(two("/tasks")["tasks"]) == 3


def test_manager_sees_everyone_and_support_sees_own_work(app):
    assert len(_customers(_demo(app, "manager"))) == 7
    support = _demo(app, "support")
    assert len(support("/tickets")["tickets"]) == 3
    assert len(support("/inbox/conversations")["conversations"]) == 2


def test_running_the_seed_again_changes_nothing(app):
    with app.app_context():
        before = (User.query.count(), Contact.query.count())
        seed_demo_data()
        seed_demo_team()
        assert (User.query.count(), Contact.query.count()) == before


def test_customer_who_already_has_an_owner_is_not_moved():
    app = create_app(DemoConfig)
    with app.app_context():
        seed_demo_data()
        arjun = Contact.query.filter_by(email="arjun@veloxlabs.io").first()
        owner = User.query.filter_by(email="demo@nexora.ai").first()
        arjun.assigned_to = owner.id
        db.session.commit()
        seed_demo_team()
        assert Contact.query.filter_by(email="arjun@veloxlabs.io").first().assigned_to == owner.id
        db.drop_all()


def test_member_list_says_who_can_open_what(app):
    members = _demo(app, "manager")("/auth/workspace/members")["members"]
    roles = lambda permission: {m["role"] for m in members if permission in m["permissions"]}
    assert roles("contacts.read") == {"owner", "manager", "sales_rep"}
    assert roles("content.read") == {"owner", "manager", "editor"}
    assert roles("tickets.read") == {"owner", "manager", "support_agent"}


def test_two_marketing_people_have_different_posts_and_calendar(app):
    titles = lambda get: {p["title"] for p in get("/social/posts")["posts"]}
    riya, tara = _login(app, "user@nexora.ai", "user123"), _demo(app, "marketing2")
    assert titles(riya) == {"Q4 AI Workflow Launch", "Customer Case Study Teaser", "Meet the team"}
    assert titles(tara) == {"Weekend Product Tip", "New Year offer", "Five tips for better follow-ups"}
    assert titles(_demo(app, "manager")) == titles(riya) | titles(tara)
    upcoming = {p["title"] for p in riya("/analytics/overview")["upcoming_posts"]}
    assert upcoming == {"Customer Case Study Teaser"}


def test_new_demo_person_is_added_when_the_others_exist():
    app = create_app(DemoConfig)
    with app.app_context():
        seed_demo_data()
        seed_demo_team()
        User.query.filter_by(email="marketing2@nexora.ai").update({"email": "gone@nexora.ai"})
        db.session.commit()
        before = User.query.count()
        seed_demo_team()
        assert User.query.count() == before + 1
        db.drop_all()
