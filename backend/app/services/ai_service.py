"""Provider-neutral AI service: content studio, sentiment, lead scoring, ticket triage, and Nexora AI Brain."""
import json
import urllib.request
from datetime import datetime, timedelta, timezone
from flask import current_app
from app.models import (
    AnalyticsDaily,
    Campaign,
    Contact,
    Conversation,
    Interaction,
    Lead,
    Post,
    SupportTicket,
    Task,
    WorkspaceMember,
)
from app.security.permissions import has_permission
from app.security.scope import scoped_query, visible_rows


POSITIVE_WORDS = {
    "love", "great", "awesome", "pricing", "interested", "amazing",
    "demo", "thanks", "helpful", "best", "excited", "good", "fast",
}
NEGATIVE_WORDS = {
    "bad", "broken", "slow", "expensive", "hate", "issue",
    "bug", "worst", "disappointed", "refund", "problem", "error", "unhappy",
}


def _call_groq_chat(system_prompt: str, user_prompt: str, json_mode: bool = False) -> tuple[str, str] | None:
    """Call Groq OpenAI-compatible chat completions endpoint if GROQ_API_KEY is configured."""
    api_key = current_app.config.get("GROQ_API_KEY")
    if not api_key:
        return None
    url = "https://api.groq.com/openai/v1/chat/completions"
    payload = {
        "model": "llama-3.3-70b-versatile",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.5,
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"], "groq/llama-3.3-70b"
    except Exception:
        return None


def _build_local_draft(prompt: str, tone: str, platform: str) -> tuple[str, list[str]]:
    topic = prompt.strip() or "our latest product update"
    tone_prefix = {
        "professional": "Here is how teams are streamlining workflows with",
        "casual": "Big news! We've been working on",
        "bold": "Stop juggling disconnected tools. Meet",
        "educational": "3 practical takeaways on",
    }.get(tone.lower(), "Introducing")

    platform_cta = {
        "linkedin": "What's your team's biggest bottleneck right now? Share below.",
        "instagram": "Save this for later and drop a comment if you want early access!",
        "facebook": "Tell us what you think in the comments!",
        "x": "Reply with your thoughts — we're sharing early access links today.",
    }.get(platform.lower(), "Let us know your thoughts below.")

    draft = (
        f"{tone_prefix} {topic}.\n\n"
        "Unified content publishing meets real-time CRM intelligence—so every comment and DM turns into measurable pipeline.\n\n"
        f"{platform_cta}"
    )
    words = [w.strip("#.,!?").capitalize() for w in topic.split() if len(w) > 3][:3]
    base_tags = [f"#{w}" for w in words] + ["#NexoraAI", "#AIMarketing", "#SocialCRM"]
    seen = set()
    hashtags = [t for t in base_tags if not (t.lower() in seen or seen.add(t.lower()))][:6]
    return draft, hashtags


def generate_post_content(prompt: str, tone: str = "professional", platform: str = "linkedin") -> dict:
    """Generate post copy + hashtags using configured LLM provider or local fallback."""
    system = (
        "You are Nexora AI's marketing assistant. Return ONLY valid JSON with keys "
        "'content' (string) and 'hashtags' (array of 4-6 hashtag strings starting with #)."
    )
    res = _call_groq_chat(system, f"Platform: {platform}. Tone: {tone}. Topic: {prompt}", json_mode=True)
    if res:
        raw, model = res
        try:
            parsed = json.loads(raw)
            return {
                "content": parsed.get("content", ""),
                "hashtags": parsed.get("hashtags", []),
                "provider": "groq",
                "model": model,
            }
        except Exception:
            pass

    content, hashtags = _build_local_draft(prompt, tone, platform)
    return {
        "content": content,
        "hashtags": hashtags,
        "provider": "nexora-local",
        "model": "nexora-smart-draft-v1",
    }


def rewrite_content(content: str, instruction: str = "Make it more engaging", platform: str = "linkedin", tone: str = "professional") -> dict:
    """Rewrite or optimize existing post content."""
    system = (
        "You are Nexora AI's editorial optimizer. Return ONLY valid JSON with keys "
        "'content' (string) and 'improvements' (array of 2-3 short strings explaining what improved)."
    )
    res = _call_groq_chat(
        system,
        f"Platform: {platform}. Tone: {tone}. Instruction: {instruction}.\n\nOriginal:\n{content}",
        json_mode=True,
    )
    if res:
        raw, model = res
        try:
            parsed = json.loads(raw)
            return {
                "content": parsed.get("content", content),
                "improvements": parsed.get("improvements", []),
                "provider": "groq",
                "model": model,
            }
        except Exception:
            pass

    trimmed = content.strip()
    optimized = f"{trimmed}\n\n— Optimized for {platform.capitalize()} ({tone} tone): Clearer hook & stronger CTA."
    return {
        "content": optimized,
        "improvements": [
            f"Adapted formatting for {platform}",
            f"Aligned voice to {tone} tone",
            "Added concise call-to-action",
        ],
        "provider": "nexora-local",
        "model": "nexora-optimizer-v1",
    }


def analyze_sentiment(text: str) -> dict:
    """Lightweight keyword sentiment scorer (returns label + score in [-1, 1])."""
    tokens = {t.strip(".,!?\"'").lower() for t in (text or "").split()}
    pos = len(tokens & POSITIVE_WORDS)
    neg = len(tokens & NEGATIVE_WORDS)
    if pos > neg:
        return {"label": "positive", "score": round(min(1.0, 0.4 + 0.2 * pos), 2)}
    if neg > pos:
        return {"label": "negative", "score": round(max(-1.0, -0.4 - 0.2 * neg), 2)}
    return {"label": "neutral", "score": 0.0}


def generate_smart_reply(interaction_text: str, contact_name: str = "there") -> dict:
    """Generate a concise reply suggestion for an inbound comment, DM, or email."""
    sentiment = analyze_sentiment(interaction_text)
    system = (
        "You are Nexora AI's customer communication assistant. Write a concise, helpful, "
        "human reply (2-3 sentences) to the customer message."
    )
    res = _call_groq_chat(system, f"Customer name: {contact_name}\nMessage: {interaction_text}")
    if res:
        reply, model = res
        return {"reply": reply.strip(), "sentiment": sentiment, "provider": "groq", "model": model}

    if sentiment["label"] == "negative":
        reply = (
            f"Hi {contact_name}, thanks for flagging this! We'd love to make it right—could you share "
            "your email or workspace details so our team can resolve this immediately?"
        )
    elif "pricing" in interaction_text.lower() or "demo" in interaction_text.lower():
        reply = (
            f"Hi {contact_name}! Glad you're interested. I can share a quick walkthrough and pricing "
            "breakdown—what's the best email to send it to?"
        )
    else:
        reply = f"Thanks for reaching out, {contact_name}! Appreciate your support—let us know if you'd like a closer look."
    return {"reply": reply, "sentiment": sentiment, "provider": "nexora-local", "model": "nexora-smart-reply-v1"}


def score_lead_explainable(contact: Contact, interactions: list[Interaction], leads: list[Lead]) -> dict:
    """Rule-based + explainable lead scoring & next-best-action recommendation."""
    score = 15
    reasons = []

    if contact.email:
        score += 10
        reasons.append("Work email on file (+10)")
    if contact.company:
        score += 10
        reasons.append(f"Company identified: {contact.company} (+10)")
    if len(contact.social_profiles or []) > 0:
        score += 10
        reasons.append(f"Connected {len(contact.social_profiles)} social profile(s) (+10)")

    pos_ix = [i for i in interactions if i.sentiment_label == "positive"]
    neg_ix = [i for i in interactions if i.sentiment_label == "negative"]
    if pos_ix:
        pts = min(30, len(pos_ix) * 12)
        score += pts
        reasons.append(f"{len(pos_ix)} positive interaction(s) (+{pts})")
    if neg_ix:
        score = max(5, score - len(neg_ix) * 8)
        reasons.append(f"{len(neg_ix)} negative interaction(s) (-{len(neg_ix) * 8})")

    high_intent = any(
        any(kw in (i.content or "").lower() for kw in ("pricing", "demo", "seat", "quote", "enterprise", "buy"))
        for i in interactions
    )
    if high_intent:
        score += 15
        reasons.append("High-intent keywords detected (pricing/demo/seats) (+15)")

    if any(l.status == "open" and (l.estimated_value or 0) >= 2000 for l in leads):
        score += 10
        reasons.append("Active high-value pipeline opportunity (+10)")

    score = min(100, max(0, score))

    if neg_ix and (not pos_ix or len(neg_ix) >= len(pos_ix)):
        churn_risk = "high"
        next_action = "Schedule immediate empathetic outreach to resolve open concern."
    elif score >= 75:
        churn_risk = "low"
        next_action = "Send tailored proposal or book a 15-minute closing call today."
    elif score >= 45:
        churn_risk = "low"
        next_action = "Share a relevant case study and invite to a live product walkthrough."
    else:
        churn_risk = "medium"
        next_action = "Nurture with educational content and monitor social engagement."

    return {
        "lead_score": score,
        "reasons": reasons,
        "churn_risk": churn_risk,
        "next_best_action": next_action,
        "confidence": "rule-based-v1",
    }


def triage_ticket(subject: str, description: str) -> dict:
    """Classify support ticket category, priority, sentiment, summary, and draft reply."""
    text = f"{subject} {description}".lower()
    sentiment = analyze_sentiment(text)

    if any(w in text for w in ("billing", "invoice", "refund", "charge", "payment", "pricing")):
        category = "billing"
    elif any(w in text for w in ("oauth", "instagram", "facebook", "linkedin", "sync", "api", "token")):
        category = "integrations"
    elif any(w in text for w in ("crash", "error", "bug", "broken", "500", "failed")):
        category = "bug"
    else:
        category = "general"

    if sentiment["label"] == "negative" or any(w in text for w in ("urgent", "down", "blocked", "outage")):
        priority = "high"
    elif any(w in text for w in ("how", "question", "cadence")):
        priority = "medium"
    else:
        priority = "low"

    summary = f"[{category.upper()}] {subject.strip()}"
    draft = generate_smart_reply(description, contact_name="there")["reply"]

    return {
        "category": category,
        "priority": priority,
        "sentiment_label": sentiment["label"],
        "ai_summary": summary,
        "draft_reply": draft,
    }


BRAIN_SOURCES = [
    ("contacts.read", "CRM Contacts & Pipeline"),
    ("campaigns.read", "Campaigns"),
    ("content.read", "Social Analytics (14d)"),
    ("tickets.read", "Support Tickets"),
    ("tasks.read", "Tasks"),
]


def gather_workspace_context(workspace_id: int, member: WorkspaceMember) -> dict:
    """Read-only data for Nexora AI Brain. It contains only what this user may see."""
    now = datetime.now(timezone.utc)
    def rows(model, permission):
        return visible_rows(model, workspace_id, member, permission)

    contacts = sorted(rows(Contact, "contacts.read"), key=lambda c: c.lead_score or 0, reverse=True)
    leads = rows(Lead, "leads.read")
    open_leads = [l for l in leads if l.status == "open"]
    won_leads = [l for l in leads if l.status == "won"]
    campaigns = rows(Campaign, "campaigns.read")
    posts = rows(Post, "content.read")
    tickets = rows(SupportTicket, "tickets.read")
    tasks = rows(Task, "tasks.read")
    conversations = rows(Conversation, "inbox.read")
    daily = []
    if has_permission(member.role, "content.read"):
        daily = AnalyticsDaily.query.filter_by(workspace_id=workspace_id).order_by(AnalyticsDaily.metric_date.desc()).limit(14).all()

    campaign_perf = []
    for camp in campaigns:
        c_leads = [l for l in open_leads + won_leads if l.campaign_id == camp.id]
        c_posts = [p for p in posts if p.campaign_id == camp.id]
        c_value = sum((l.estimated_value or 0) for l in c_leads)
        campaign_perf.append({
            "id": camp.id,
            "name": camp.name,
            "status": camp.status,
            "budget": camp.budget or 0,
            "posts_count": len(c_posts),
            "leads_count": len(c_leads),
            "pipeline_value": round(c_value, 2),
        })

    negative_ix = (
        scoped_query(Interaction, workspace_id, member)
        .filter(Interaction.sentiment_label == "negative")
        .order_by(Interaction.occurred_at.desc())
        .limit(5)
        .all()
    )

    return {
        "generated_at": now.isoformat(),
        "data_period": "Last 14 days & current workspace state",
        "sources": [
            label for permission, label in BRAIN_SOURCES if has_permission(member.role, permission)
        ],
        "hidden_sections": [
            label for permission, label in BRAIN_SOURCES if not has_permission(member.role, permission)
        ],
        "totals": {
            "contacts": len(contacts),
            "open_leads": len(open_leads),
            "won_leads": len(won_leads),
            "open_pipeline_value": round(sum((l.estimated_value or 0) for l in open_leads), 2),
            "won_revenue": round(sum((l.estimated_value or 0) for l in won_leads), 2),
            "published_posts": sum(1 for p in posts if p.status == "published"),
            "scheduled_posts": sum(1 for p in posts if p.status == "scheduled"),
            "open_tickets": sum(1 for t in tickets if t.status in ("open", "in_progress")),
            "pending_tasks": sum(1 for t in tasks if t.status != "done"),
            "unread_conversations": sum((c.unread_count or 0) for c in conversations),
            "impressions_14d": sum(d.impressions for d in daily),
            "engagements_14d": sum(d.engagements for d in daily),
        },
        "top_leads": [
            {
                "id": c.id,
                "name": c.full_name,
                "company": c.company,
                "lead_score": c.lead_score,
                "source": c.source,
                "stage": c.lifecycle_stage,
            }
            for c in contacts[:5]
        ],
        "campaigns": campaign_perf,
        "open_tickets_list": [
            {"code": t.ticket_code, "subject": t.subject, "priority": t.priority, "status": t.status}
            for t in tickets if t.status in ("open", "in_progress")
        ][:5],
        "pending_tasks_list": [
            {"id": t.id, "title": t.title, "priority": t.priority, "due_date": t.due_date.isoformat() if t.due_date else None}
            for t in tasks if t.status != "done"
        ][:5],
        "negative_feedback": [
            {"content": ix.content, "type": ix.type} for ix in negative_ix
        ],
    }


def brain_chat(workspace_id: int, question: str, member: WorkspaceMember) -> dict:
    """Answer natural-language business questions grounded in real workspace metrics."""
    ctx = gather_workspace_context(workspace_id, member)
    q = (question or "").strip()
    ql = q.lower()

    proposed_action = None
    if any(w in ql for w in ("create task", "follow up", "follow-up", "remind")):
        top = ctx["top_leads"][0] if ctx["top_leads"] else None
        if top:
            proposed_action = {
                "type": "create_task",
                "label": f"Create high-priority follow-up task for {top['name']}",
                "payload": {
                    "title": f"Follow up with {top['name']} ({top['company'] or 'Lead'})",
                    "priority": "high",
                    "contact_id": top["id"],
                },
            }

    system = (
        "You are Nexora AI Brain, an enterprise business intelligence assistant. "
        "Answer ONLY using the provided JSON workspace metrics. Cite exact numbers and never invent data. "
        "If the question is about anything listed in hidden_sections, say the user does not have access to it. "
        "Keep the answer concise, structured with bullet points, and actionable."
    )
    res = _call_groq_chat(system, f"Workspace Data:\n{json.dumps(ctx)}\n\nUser Question: {q}")
    if res:
        answer, model = res
        return {
            "answer": answer.strip(),
            "data_period": ctx["data_period"],
            "sources": ctx["sources"],
            "proposed_action": proposed_action,
            "provider": "groq",
            "model": model,
        }

    # Grounded deterministic intelligence response
    t = ctx["totals"]
    lines = []
    if "campaign" in ql or "best" in ql or "roi" in ql:
        if "Campaigns" in ctx["hidden_sections"]:
            lines.append("You do not have access to campaign data.")
        elif ctx["campaigns"]:
            best = max(ctx["campaigns"], key=lambda c: c["pipeline_value"])
            lines.append(
                f"**Top Campaign:** *{best['name']}* ({best['status']}) generated **{best['leads_count']} lead(s)** "
                f"and **${best['pipeline_value']:,.0f}** in pipeline across **{best['posts_count']} post(s)**."
            )
        else:
            lines.append("No campaigns have been created in this workspace yet.")
    elif "lead" in ql or "contact" in ql or "today" in ql or "priorit" in ql:
        if ctx["top_leads"]:
            lines.append("**Top Priority Leads to Contact:**")
            for lead in ctx["top_leads"][:3]:
                lines.append(
                    f"- **{lead['name']}** ({lead['company'] or 'Direct'}) — Score **{lead['lead_score']}/100**, "
                    f"Source: `{lead['source']}`, Stage: `{lead['stage']}`"
                )
        else:
            lines.append("No contacts are available to you yet.")
    elif "complain" in ql or "sentiment" in ql or "negative" in ql or "support" in ql or "ticket" in ql:
        if "Support Tickets" in ctx["hidden_sections"]:
            lines.append("You do not have access to support tickets. Here is feedback from your own customers.")
        else:
            lines.append(f"**Support & Sentiment Snapshot:** {t['open_tickets']} open ticket(s).")
        if ctx["negative_feedback"]:
            lines.append("Recent negative feedback:")
            for fb in ctx["negative_feedback"]:
                lines.append(f"- [{fb['type']}] \"{fb['content']}\"")
        else:
            lines.append("No negative customer interactions recorded in the current workspace.")
        if ctx["open_tickets_list"]:
            lines.append("Open tickets:")
            for tk in ctx["open_tickets_list"]:
                lines.append(f"- `{tk['code']}`: {tk['subject']} (Priority: {tk['priority']})")
    else:
        lines.append(
            f"**Workspace Executive Summary:** You have **{t['contacts']} contacts**, **{t['open_leads']} open leads** "
            f"(${t['open_pipeline_value']:,.0f} pipeline), and **{t['won_leads']} won deal(s)** (${t['won_revenue']:,.0f})."
        )
        if ctx["hidden_sections"]:
            lines.append(f"**Your Work:** {t['pending_tasks']} pending task(s).")
        else:
            lines.append(
                f"**Social & Operations:** {t['published_posts']} published & {t['scheduled_posts']} scheduled posts "
                f"({t['impressions_14d']:,} impressions, {t['engagements_14d']:,} engagements in 14d). "
                f"{t['unread_conversations']} unread inbox message(s), {t['pending_tasks']} pending task(s), and {t['open_tickets']} open ticket(s)."
            )
        if ctx["top_leads"]:
            top = ctx["top_leads"][0]
            lines.append(
                f"**Recommended Focus:** Reach out to **{top['name']}** (score {top['lead_score']}/100) and complete pending follow-up tasks."
            )

    return {
        "answer": "\n".join(lines),
        "data_period": ctx["data_period"],
        "sources": ctx["sources"],
        "proposed_action": proposed_action,
        "provider": "nexora-local",
        "model": "nexora-brain-grounded-v1",
    }
