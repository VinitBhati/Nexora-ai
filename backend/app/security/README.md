# Access control

Every protected request passes two checks.

1. **May this role do this?** `@require_permission("contacts.read")` in `decorators.py` looks up the table in `permissions.py`. If not allowed: **403**.
2. **Which rows may this user see?** `scoped_query()` and `find_visible()` in `scope.py`. Owner, admin and manager see all rows of their workspace. Everyone else sees only rows assigned to them. A hidden record gives **404**, the same as a record that does not exist.

## Links sent by email

`tokens.py` makes sure a reset or verify link works only on its own route, never as a login. A reset link works once, for 1 hour. An invite link works once, for 7 days, and only for the invited email. Without a mail server the links are printed in the backend terminal.

**Before deploy:** remove `DEMO_PASSWORD_RESET=1` from `.env`. It lets anyone change a password with just the email, so it is only for a demo on your own computer.

## Who can open what

| Role | Modules | Rows |
|---|---|---|
| owner, admin | Everything, including delete, automation, members and audit log | All |
| manager | Everything except delete of CRM records, automation, integrations setup, member management and audit log | All |
| sales_rep | Contacts, companies, pipeline, email, AI Brain, tasks | Own |
| support_agent | Inbox, tickets, tasks | Own |
| editor | Posts, media, campaigns, forms, tasks | Posts, calendar and tasks: own. Campaigns, media and forms: shared |
| analyst, viewer | Analytics | Totals only, no customer names |

Every role also has the dashboard and its own notifications.

## Common changes

- **Change what a role can do:** edit `permissions.py` only.
- **Add a new route:** put `@require_permission("module.action")` under the route line. `test_every_route_has_a_permission` fails if you forget.
- **List records:** use `scoped_query(Model, ws_id, member)`, not `Model.query`.
- **Give a record to someone:** use `resolve_assignee(..., needs="tickets.read")`. Only owner, admin and manager can do it, and only to a person whose role can open that record. On screen, use `components/AssignSelect.jsx` with `lib/useTeam.js`.
- **Accept an id from the request:** use the matching `resolve_..._id()` helper, so nobody can link a hidden record.

## Run the tests

    cd backend
    python -m pytest -q
