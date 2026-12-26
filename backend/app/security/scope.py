"""Row-level access: decides WHICH records a user can see or link to.

Owner, admin and manager see all rows of their workspace.
Everyone else sees only rows assigned to them.
"""
from sqlalchemy import or_, select
from app.models import (
    Campaign,
    Company,
    Contact,
    Conversation,
    EmailLog,
    Interaction,
    Lead,
    Notification,
    PipelineStage,
    Post,
    SupportTicket,
    Task,
    WorkspaceMember,
)
from app.security.permissions import has_full_data_access, has_permission


class AccessError(Exception):
    """Raised when a user points to a record they may not use. Becomes a JSON error."""

    def __init__(self, message: str, status_code: int = 404):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _own_contact_ids(user_id):
    return select(Contact.id).where(Contact.assigned_to == user_id)


# For each model: how to recognise "my" rows.
OWN_ROW_RULES = {
    Contact: lambda uid: Contact.assigned_to == uid,
    Lead: lambda uid: Lead.assigned_to == uid,
    Task: lambda uid: Task.assigned_to == uid,
    Conversation: lambda uid: Conversation.assigned_to == uid,
    SupportTicket: lambda uid: SupportTicket.assigned_to == uid,
    Post: lambda uid: Post.assigned_to == uid,
    EmailLog: lambda uid: EmailLog.sent_by == uid,
    Interaction: lambda uid: Interaction.contact_id.in_(_own_contact_ids(uid)),
    # A company is "mine" if I added it, or if one of my customers works there.
    Company: lambda uid: or_(
        Company.owner_id == uid,
        Company.id.in_(select(Contact.company_id).where(Contact.assigned_to == uid, Contact.company_id.isnot(None))),
    ),
}


# Campaigns are shared by the whole marketing team, so they have no "my rows" rule.
TEAM_SHARED_MODELS = frozenset({Campaign})


def scoped_query(model, ws_id: int, member: WorkspaceMember):
    """Start every list or lookup from here, so nobody forgets the filter."""
    query = model.query.filter(model.workspace_id == ws_id)
    if has_full_data_access(member.role) or model in TEAM_SHARED_MODELS:
        return query
    return query.filter(OWN_ROW_RULES[model](member.user_id))


def find_visible(model, ws_id: int, member: WorkspaceMember, record_id):
    """Return one record, or None if it does not exist OR the user may not see it.

    Both cases look the same to the user (404), so nobody can guess hidden records.
    """
    return scoped_query(model, ws_id, member).filter(model.id == record_id).first()


def visible_rows(model, ws_id: int, member: WorkspaceMember, permission: str) -> list:
    """Rows for reports and dashboards.

    - has the module permission: rows they may see
    - has only totals.read: all rows, and the caller must return counts only
    - otherwise: nothing
    """
    if has_permission(member.role, permission):
        return scoped_query(model, ws_id, member).all()
    if has_permission(member.role, "totals.read"):
        return model.query.filter_by(workspace_id=ws_id).all()
    return []


def notifications_query(ws_id: int, member: WorkspaceMember):
    """My own notifications. Team-wide ones can name any customer, so only full-access roles get them."""
    query = Notification.query.filter(Notification.workspace_id == ws_id)
    if has_full_data_access(member.role):
        return query.filter(or_(Notification.user_id == member.user_id, Notification.user_id.is_(None)))
    return query.filter(Notification.user_id == member.user_id)


# --- Checks for ids that arrive in a request body ---

def _to_id(raw, label: str) -> int:
    try:
        return int(raw)
    except (TypeError, ValueError):
        raise AccessError(f"{label} is not valid", 400)


def resolve_contact_id(ws_id: int, member: WorkspaceMember, raw) -> int | None:
    """Check a contact_id before linking it to a ticket, task, email or chat."""
    if not raw:
        return None
    contact_id = _to_id(raw, "contact_id")
    if has_full_data_access(member.role) or has_permission(member.role, "contacts.read"):
        allowed = find_visible(Contact, ws_id, member, contact_id) is not None
    else:
        # Support has no customer list, but may link a customer they already serve.
        allowed = any(
            scoped_query(model, ws_id, member).filter(model.contact_id == contact_id).first()
            for model in (SupportTicket, Conversation)
        )
    if not allowed:
        raise AccessError("Contact not found")
    return contact_id


def resolve_company_id(ws_id: int, member: WorkspaceMember, raw) -> int | None:
    if not raw:
        return None
    company_id = _to_id(raw, "company_id")
    if not find_visible(Company, ws_id, member, company_id):
        raise AccessError("Company not found")
    return company_id


def _resolve_in_workspace(model, ws_id: int, raw, label: str, name: str) -> int | None:
    if not raw:
        return None
    record_id = _to_id(raw, label)
    if not model.query.filter_by(id=record_id, workspace_id=ws_id).first():
        raise AccessError(f"{name} not found")
    return record_id


def resolve_campaign_id(ws_id: int, raw) -> int | None:
    return _resolve_in_workspace(Campaign, ws_id, raw, "campaign_id", "Campaign")


def resolve_stage_id(ws_id: int, raw) -> int | None:
    return _resolve_in_workspace(PipelineStage, ws_id, raw, "stage_id", "Pipeline stage")


def default_assignee(member: WorkspaceMember) -> int | None:
    """New records of a normal user belong to that user, or they could not see them again.
    A manager's new record stays unassigned until they choose someone."""
    return None if has_full_data_access(member.role) else member.user_id


def resolve_assignee(ws_id: int, member: WorkspaceMember, raw, needs: str) -> int | None:
    """Check who a record is being given to. Only full-access roles can give work to others.

    `needs` is the permission that opens this kind of record, for example "tickets.read".
    Without it the new person could not see the work they were given.
    """
    if not has_permission(member.role, "records.assign"):
        if raw is not None and _to_id(raw, "assigned_to") == member.user_id:
            return member.user_id
        raise AccessError("You cannot assign records to other people", 403)
    if not raw:
        return None
    user_id = _to_id(raw, "assigned_to")
    person = WorkspaceMember.query.filter_by(workspace_id=ws_id, user_id=user_id).first()
    if not person:
        raise AccessError("This person is not a member of the workspace")
    if not has_permission(person.role, needs):
        raise AccessError("This person's role cannot open this kind of record", 400)
    return user_id
