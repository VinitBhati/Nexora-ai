# 00. Master Plan — Nexora AI

**Full Title:** Nexora AI: An Integrated AI-Powered Content Publishing and Customer Relationship Management Platform  
**Status:** DRAFT — planning and research phase only. No code written yet. Product name: **Nexora AI** (locked).

> **Note on project history:** This doc supersedes the original "BiG Content Hub" planning docs (`README.md`, `01` through `10`) in this project, per the brief pasted by the user (MCA major project, AI-powered Social Media + CRM + Analytics platform). Those older docs described a different, internally-scoped BiG tool with a different stack (Node/Express/PostgreSQL) and different timeline (30-day internship). They are left in place for reference but are no longer the active plan.

## 1. Project Identity

MCA major project: an AI-powered platform combining Social Media Management, Content Publishing, CRM, Marketing Automation and Business Analytics into one system — intended to be more intelligent and integrated than Hootsuite, Buffer, Zoho Social, HubSpot and Sprout Social, not a clone of any of them.

## 2. Recommended Technology Stack

| Layer | Choice |
|---|---|
| Frontend | React.js, Vite, Tailwind CSS, Framer Motion, Lucide React, Recharts/Chart.js |
| Backend | Python, Flask, Flask-RESTful, SQLAlchemy, Flask-JWT-Extended, Flask-SocketIO (where real-time needed) |
| Database | MySQL; Redis (caching + background job queue) |
| AI/ML | Python, Pandas, NumPy, Scikit-learn, NLP, LLM APIs (Groq/Gemini/OpenAI), Hugging Face models where appropriate |
| Integrations | Meta Graph API (Instagram/Facebook), LinkedIn API, email integration, Cloudinary (media) |
| Deployment | Frontend: Vercel · Backend: Render · Database: managed MySQL · GitHub for version control |

Stack changes must be justified with a technical/practical reason before adoption.

## 3. Competitor Comparison Matrix

| Platform | Core strength | Entry pricing | AI maturity | Biggest gaps (from real user reviews) |
|---|---|---|---|---|
| Hootsuite | Broad multi-network scheduling, approval workflows, unified inbox | $99/user/month | OwlyWriterAI, limited tokens; social listening paid-only; no free plan | Limited features (e.g. Instagram cropping/cover photo), frequent glitches, steep pricing |
| Buffer | Simplicity, clean UI, creator-friendly | Free tier (3 channels); paid from ~$99/user/mo | AI Assistant unlimited on all plans | Lighter on team/approval workflows; no social listening |
| Zoho Social | Lowest cost, easy onboarding | Free plan; Standard $15/mo (or $10/mo annual) | Present but weak; "AI Limitations" a recurring complaint | Missing advanced analytics/integrations, media resizing issues, mobile app weaker than web |
| Sprout Social | Deep analytics, agentic AI (Trellis) | $199/user/month (Standard), scaling to $399+ | Most advanced of the five — Trellis AI analyst | Expensive per-seat pricing, features gated behind tiers, add-ons cost extra |
| HubSpot (Content/Marketing Hub) | True CRM-native personalization, Breeze AI across platform | $20/seat/mo (Starter) to $3,600/mo (Enterprise); social module starts ~$750/mo | Breeze AI layer + dedicated social AI agent | Highest cost by far; heaviest to adopt for a small team |

## 4. Gaps and Opportunity

1. AI and CRM live in separate silos even in the most integrated tool (HubSpot) — social AI and CRM intelligence are adjacent products, not one continuous data flow.
2. Pricing structurally excludes solo founders/small agencies: Sprout and HubSpot priced out of reach; Zoho cheap but AI/analytics-limited; Buffer simple but has no CRM/lead pipeline.
3. "AI" across all five is mostly caption/copy generation — none do lead-scoring, churn prediction, or natural-language analytics across combined social + CRM data.

**Opportunity:** one data model where a social interaction and a CRM contact are the same record, with AI insights computed across both, priced between Zoho Social and Sprout Social.

## 5. AI Differentiators — Build Order

| Tier | Feature | Why realistic |
|---|---|---|
| Build first | Smart Content Generator, AI Content Optimizer, Smart Reply Assistant | Pure LLM-API calls, no training data needed |
| Build second | Smart Lead Scoring, Sentiment Intelligence | Needs own CRM+engagement data; classical ML (scikit-learn) is enough |
| Build third | Predictive Engagement, Churn Prediction, Intelligent Scheduling | Needs weeks of real/demo interaction history before output is meaningful — must be labeled clearly as based on seed data |
| Stretch | AI Marketing Assistant (conversational), Natural Language Analytics | Scope narrowly (fixed question set) rather than open-ended chat |

## 6. Feature List — MVP / Advanced / Future

| Tier | Modules |
|---|---|
| MVP | Auth + roles + workspaces · Social account connect (Meta Graph API, LinkedIn) · Post create/schedule/publish + calendar · Basic CRM (contacts, leads, pipeline stages) · Core dashboard (counts, engagement) · Smart Content Generator + hashtag suggestions |
| Advanced | Unified inbox/communication center · Lead scoring · Sentiment analysis · Campaign management · Advanced analytics/reports + CSV/PDF export · Approval workflow |
| Future | Churn prediction · Predictive engagement · Conversational AI assistant · Natural-language analytics · Image generation · Additional platform integrations (TikTok, X, etc.) |

## 7. Proposed System Architecture

```
Browser (React + Vite + Tailwind + Framer Motion)
        |  HTTPS /api
        v
Flask REST API (blueprints: auth, social, crm, campaigns, analytics, ai)
        |
        +-- MySQL (SQLAlchemy ORM) — users, accounts, posts, contacts, leads, campaigns
        +-- Redis — job queue for scheduled publishing + caching dashboard aggregates
        +-- AI service layer (provider-neutral: Groq/Gemini + scikit-learn models)
        +-- Integration adapters — Meta Graph API, LinkedIn API, Cloudinary (media)
```

- Background jobs (Celery or cron + Redis queue) for scheduled publishing.
- Modular Flask blueprints, one per domain, each with its own models/schemas.
- Security baseline: JWT, bcrypt password hashing, env vars for secrets, rate limiting on public/AI endpoints, no hardcoded API keys.

## 8. Product Naming — Locked

- **Selected Name:** **Nexora AI** (*Nexora AI: An Integrated AI-Powered Content Publishing and Customer Relationship Management Platform*)
- **Rationale:** Connection point between content and customers.

## 9. Branding Direction

Dark-mode-first dashboard (Linear/Stripe/Notion inspiration), one accent color used sparingly for primary actions and to visually distinguish AI-generated content from user-authored content, generous white space, no heavy gradients, charts/data density carrying the visual weight rather than decoration.

## 10. Open Decisions / Next Steps

- [x] Finalize product name → **Nexora AI**
- [x] Decide real vs demo-data strategy per integration → **Hybrid:** Mock/Demo adapter by default + optional live Meta Graph API / LinkedIn OAuth; **MVP Email scope:** email verification on registration, password reset, workspace member invitations, and invite acceptance/notifications
- [x] Define ER diagram and database schema (Phase 3 of roadmap) → see `01-database-design-and-er.md`
- [x] UI/UX wireframes for dashboard, content studio, CRM, analytics (Phase 4) → see `02-ui-ux-and-wireframes.md`
- [ ] Confirm MVP scope sign-off before any code is written (per development rules: plan first, no code until approved)

## 11. Development Roadmap (phase order — do not skip ahead)

1. Requirement analysis and competitor research — **done, this doc**
2. Feature prioritization and system architecture — **done, this doc**
3. Database design and ER diagram — **done, see `01-database-design-and-er.md`**
4. UI/UX planning and dashboard design — **done, see `02-ui-ux-and-wireframes.md`**
5. Frontend development
6. Backend development and API integration
7. Authentication and CRM implementation
8. Content publishing and scheduling
9. AI integration and machine learning features
10. Analytics and reporting
11. Testing, security, and optimization
12. Deployment and documentation
13. Final demonstration and MCA project presentation
