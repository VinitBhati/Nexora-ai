# Nexora AI

A web app where a small business manages its **marketing, customers, sales and support** in one place, with an AI assistant.

One company = one **workspace**. Each person in the company gets a role, and sees only the pages and records that role needs.

## What it does

| Area | Features |
|---|---|
| Marketing | Write posts with AI help, calendar, media library, campaigns, lead forms |
| Sales (CRM) | Customers, companies, deals pipeline, email |
| Support | Inbox, tickets, tasks |
| Management | Dashboard, analytics, automation, team and roles, audit log |
| AI | AI Brain answers questions using only the data the user may see |

## Built with

- **Frontend:** React 19, Vite, Tailwind CSS
- **Backend:** Python, Flask, SQLAlchemy, JWT login
- **Database:** SQLite on your computer (made automatically), or MySQL

## Run it on your computer

You need **Python 3.10+** and **Node.js 20+**. Open two terminals in the project folder.

**Terminal 1: backend** (http://127.0.0.1:5000)

```
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

On Mac or Linux, use `source .venv/bin/activate` in place of the third line.

**Terminal 2: frontend** (http://localhost:5173)

```
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173**. The first start creates the database and the sample data.

**Demo logins** for each role are at the bottom of [`backend/requirements.txt`](backend/requirements.txt).

## Roles

| Role | Can use | Sees |
|---|---|---|
| Owner, Admin | Everything | All records |
| Manager | Everything except deleting customers, deals, companies and campaigns, automation, integrations, team management and the audit log | All records |
| Sales Rep | Customers, companies, deals, email, AI Brain, tasks | Own records |
| Support Agent | Inbox, tickets, tasks | Own records |
| Editor (marketing) | Posts, calendar, media, campaigns, forms, tasks | Own posts and tasks. Campaigns, media and forms are shared |
| Analyst, Viewer | Analytics | Totals only, no customer names |

Two checks run on the backend for every protected request:

1. **Role:** may this role do this?
2. **Record:** is this record assigned to this user?

More details: [`backend/app/security/README.md`](backend/app/security/README.md)

## Settings

The app runs without any settings. To change something, copy `backend/.env.example` to `backend/.env`. **Never commit `.env`.**

| Setting | Use |
|---|---|
| `GROQ_API_KEY` | Real AI answers. When empty, the app uses built-in sample answers |
| `SMTP_HOST`, `SMTP_USER`, `SMTP_PASS` | Send real emails. When empty, email links are printed in the backend terminal |
| `DATABASE_URL` | Use MySQL in place of SQLite |
| `FLASK_DEBUG=1` | Restart by itself when code changes. Only while coding |
| `DEMO_PASSWORD_RESET=1` | Change a password with just the email. **Only for a demo on your own computer** |

## Tests

```
cd backend
python -m pytest
```

## Folders

```
backend/app/blueprints/   API routes, one file per module
backend/app/security/     roles, permissions and record access
backend/app/services/     AI, email, automation, database updates
backend/app/models.py     database tables
backend/tests/            automatic tests
frontend/src/pages/       one file per screen
frontend/src/components/  shared parts of the screens
```

## What is not ready yet

- Posts are not sent to the real Instagram, Facebook or LinkedIn. They run in demo mode.
- Before going online: delete the demo logins, set your own secret keys, add a mail server, limit wrong login tries, and load long lists in pages.
