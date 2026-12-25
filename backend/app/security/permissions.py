"""Role -> permission table. This is the only place that says what a role may do.

A permission is written as "module.action", for example "contacts.read".
To change what a role can do, change the table here. No route needs editing.
"""

# Everyone who is logged in.
_BASIC = {"dashboard.read", "notifications.read"}

_TASKS = {"tasks.read", "tasks.write"}

_MARKETING = {
    "content.read", "content.write",
    "media.read", "media.write",
    "campaigns.read", "campaigns.write",
    "forms.read", "forms.write",
    "social_accounts.read",
}

_SALES = {
    "contacts.read", "contacts.write",
    "companies.read", "companies.write",
    "leads.read", "leads.write",
    "email.read", "email.send",
    "ai_brain.use", "ai.reply",
}

_SUPPORT = {
    "inbox.read", "inbox.write",
    "tickets.read", "tickets.write",
    "ai.reply",
}

# totals.read = company-wide numbers only, never customer names or details.
_REPORTS = {"analytics.read", "totals.read"}

_MANAGER = _BASIC | _TASKS | _MARKETING | _SALES | _SUPPORT | _REPORTS | {
    "contacts.export",
    "forms.submissions",
    "inbox.convert_lead",
    "email.templates",
    "reports.write",
    "records.assign",
    "members.read",
}

_ADMIN = _MANAGER | {
    "contacts.delete", "companies.delete", "leads.delete", "campaigns.delete",
    "pipeline.manage",
    "social_accounts.manage",
    "automation.read", "automation.manage",
    "members.manage",
    "workspace.manage",
    "audit.read",
}

ROLE_PERMISSIONS = {
    "owner": frozenset(_ADMIN),
    "admin": frozenset(_ADMIN),
    "manager": frozenset(_MANAGER),
    "sales_rep": frozenset(_BASIC | _TASKS | _SALES),
    "support_agent": frozenset(_BASIC | _TASKS | _SUPPORT),
    "editor": frozenset(_BASIC | _TASKS | _MARKETING),
    "analyst": frozenset(_BASIC | _REPORTS),
    "viewer": frozenset(_BASIC | _REPORTS),
}

VALID_ROLES = frozenset(ROLE_PERMISSIONS)
ALL_PERMISSIONS = frozenset().union(*ROLE_PERMISSIONS.values())

# These roles see every row in the company. All other roles see only their own rows.
FULL_DATA_ROLES = frozenset({"owner", "admin", "manager"})


def has_permission(role: str, permission: str) -> bool:
    """An unknown role gets no permissions at all (safe default)."""
    return permission in ROLE_PERMISSIONS.get(role, frozenset())


def permissions_for(role: str) -> list[str]:
    """Sorted list, sent to the frontend after login."""
    return sorted(ROLE_PERMISSIONS.get(role, frozenset()))


def has_full_data_access(role: str) -> bool:
    return role in FULL_DATA_ROLES
