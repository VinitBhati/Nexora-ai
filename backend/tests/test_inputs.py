"""Wrong dates, numbers and emails must give a clear 400 message, never a server error."""
import pytest
from app import create_app
from app.config import Config
from app.extensions import db


class InputsConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"


@pytest.fixture()
def call():
    """Returns a function that sends a request as the owner."""
    app = create_app(InputsConfig)
    client = app.test_client()
    data = client.post("/api/auth/register", json={
        "name": "Asha", "email": "asha@test.io", "password": "password123"}).get_json()
    headers = {"Authorization": f"Bearer {data['access_token']}", "X-Workspace-Id": str(data["workspace"]["id"])}
    yield lambda method, path, json=None: client.open("/api" + path, method=method, headers=headers, json=json)
    with app.app_context():
        db.drop_all()


@pytest.fixture()
def deal(call):
    contact = call("POST", "/crm/contacts", {"full_name": "Ravi", "email": "Ravi@Shop.in"}).get_json()["contact"]
    stage = call("GET", "/crm/pipeline").get_json()["stages"][0]["id"]
    return {"contact_id": contact["id"], "stage_id": stage, "title": "Website"}


def refused(res, word):
    return res.status_code == 400 and word in res.get_json()["error"]


@pytest.mark.parametrize("value", ["abc", -500, "nan", "inf", [1], 10**12])
def test_wrong_amounts(call, deal, value):
    assert refused(call("POST", "/crm/leads", {**deal, "estimated_value": value}), "Deal value")
    assert refused(call("POST", "/campaigns", {"name": "Diwali", "budget": value}), "Budget")


def test_good_and_empty_amounts(call, deal):
    for value in (0, "", None, "2500", 99.5):
        assert call("POST", "/crm/leads", {**deal, "estimated_value": value}).status_code == 201
    lead = call("GET", "/crm/pipeline").get_json()["leads"][0]["id"]
    assert refused(call("PATCH", f"/crm/leads/{lead}", {"estimated_value": -1}), "Deal value")
    assert refused(call("PATCH", f"/crm/leads/{lead}", {"probability": 150}), "Probability")


@pytest.mark.parametrize("value", ["32-13-2026", "2026-02-30", 5])
def test_wrong_dates(call, value):
    assert refused(call("POST", "/tasks", {"title": "Call", "due_date": value}), "Due date")
    assert refused(call("POST", "/campaigns", {"name": "Diwali", "start_date": value}), "Start date")
    assert refused(call("POST", "/social/posts", {"body": "Hi", "action": "schedule", "scheduled_at": value}), "Schedule time")


def test_good_dates(call):
    assert call("POST", "/tasks", {"title": "Call", "due_date": "2026-12-31"}).status_code == 201
    assert call("POST", "/tasks", {"title": "Call", "due_date": ""}).status_code == 201
    assert call("POST", "/social/posts", {"body": "Hi", "action": "schedule", "scheduled_at": "2027-01-05T10:30:00.000Z"}).status_code == 201
    assert refused(call("POST", "/campaigns", {"name": "X", "start_date": "2026-12-31", "end_date": "2026-12-01"}), "End date")


@pytest.mark.parametrize("value", ["zzz", "a@b", "a b@shop.in", "a@shop.", "@shop.in", "a@@shop.in", 7])
def test_wrong_emails(call, deal, value):
    assert refused(call("POST", "/crm/contacts", {"full_name": "B", "email": value}), "email")
    assert refused(call("PATCH", f"/crm/contacts/{deal['contact_id']}", {"email": value}), "email")
    assert refused(call("POST", "/auth/register", {"name": "B", "email": value, "password": "password123"}), "email")
    assert refused(call("POST", "/auth/workspace/invite", {"email": value, "role": "editor"}), "email")
    assert refused(call("POST", "/email/send", {"to_email": value, "subject": "Hi", "body_html": "Hi"}), "email")


def test_customer_without_email_and_saved_in_small_letters(call, deal):
    assert call("POST", "/crm/contacts", {"full_name": "No email"}).status_code == 201
    saved = call("GET", f"/crm/contacts/{deal['contact_id']}").get_json()["contact"]
    assert saved["email"] == "ravi@shop.in"


def test_import_skips_only_the_bad_rows(call):
    rows = [{"full_name": "Good", "email": "good@shop.in"}, {"full_name": "Bad", "email": "zzz"}, {"full_name": "Bad 2", "lead_score": "x"}]
    assert call("POST", "/crm/contacts/import", {"contacts": rows}).get_json() == {"created": 1, "skipped": 2}


def test_wrong_filters_in_the_address(call):
    assert refused(call("GET", "/analytics/overview?days=abc"), "Days")
    assert refused(call("GET", "/social/posts?campaign_id=abc"), "Campaign")
    assert call("GET", "/analytics/overview?days=30").status_code == 200
