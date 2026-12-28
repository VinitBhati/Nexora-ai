import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  Bot,
  CalendarClock,
  CheckSquare,
  Inbox,
  LifeBuoy,
  SlidersHorizontal,
  Sparkles,
  TrendingUp,
  Users,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { apiRequest } from "../lib/api";

export default function OverviewPage() {
  const { workspaceVersion, can, canOpen } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();

  const [data, setData] = useState(null);
  const [campaigns, setCampaigns] = useState([]);
  const [days, setDays] = useState(14);
  const [platform, setPlatform] = useState("");
  const [campaignId, setCampaignId] = useState("");
  const [customizing, setCustomizing] = useState(false);
  const [widgets, setWidgets] = useState({
    aiSummary: true,
    trendChart: true,
    upcomingPosts: true,
    recentSignals: true,
  });
  const [error, setError] = useState("");

  useEffect(() => {
    const params = new URLSearchParams({ days: String(days) });
    if (platform) params.set("platform", platform);
    if (campaignId) params.set("campaign_id", campaignId);

    apiRequest(`/analytics/overview?${params.toString()}`)
      .then(setData)
      .catch((err) => setError(err.message));

    if (can("campaigns.read")) {
      apiRequest("/campaigns")
        .then((res) => setCampaigns(res.campaigns || []))
        .catch(() => {});
    }

    apiRequest("/auth/preferences")
      .then((pref) => {
        if (pref.dashboard_layout && Object.keys(pref.dashboard_layout).length > 0) {
          setWidgets((prev) => ({ ...prev, ...pref.dashboard_layout }));
        }
      })
      .catch(() => {});
  }, [days, platform, campaignId, workspaceVersion]);

  async function saveWidgetPrefs(next) {
    setWidgets(next);
    try {
      await apiRequest("/auth/preferences", {
        method: "PUT",
        body: JSON.stringify({ dashboard_layout: next }),
      });
      toast.success("Dashboard layout saved");
    } catch {}
  }

  if (error) {
    return <div className="text-xs text-rose-500">Failed to load command center: {error}</div>;
  }
  if (!data) {
    return <div className="text-xs text-[var(--text-muted)]">Loading Command Center...</div>;
  }

  const { kpis, ai_summary, daily_trend, recent_signals, upcoming_posts } = data;

  // Analysts and viewers see company totals. Everyone else sees only the parts they work with.
  const seesTotals = can("totals.read");
  const shows = (permission) => seesTotals || can(permission);
  const queue = [
    shows("tasks.read") && `${kpis.pending_tasks} tasks`,
    shows("tickets.read") && `${kpis.open_tickets} tickets`,
    shows("inbox.read") && `${kpis.unread_conversations} unread`,
  ].filter(Boolean);

  const cards = [
    { label: "Total Customers & Leads", value: kpis.contacts_count, sub: `${kpis.qualified_leads} qualified`, icon: Users, to: "/crm/contacts", visible: shows("contacts.read") },
    { label: "Open Pipeline", value: `$${kpis.pipeline_value.toLocaleString()}`, sub: `${kpis.active_leads} active deals · ${kpis.conversion_rate}% win`, icon: Sparkles, to: "/crm/pipeline", visible: shows("leads.read") },
    { label: "Social Engagements", value: kpis.total_engagements.toLocaleString(), sub: `${kpis.published_posts} published · ${kpis.scheduled_posts} scheduled`, icon: TrendingUp, to: canOpen("/analytics") ? "/analytics" : "/studio", visible: shows("content.read") },
    { label: "Operations Queue", value: kpis.pending_tasks + kpis.open_tickets, sub: queue.join(" · "), icon: CheckSquare, to: "/operations/tasks", visible: shows("tasks.read") },
  ].filter((card) => card.visible);

  const widgetOptions = [
    { key: "aiSummary", label: "AI Executive Summary", visible: true },
    { key: "trendChart", label: "Engagement Trend Chart", visible: shows("content.read") },
    { key: "upcomingPosts", label: "Upcoming Posts", visible: can("content.read") },
    { key: "recentSignals", label: "Social → CRM Signals", visible: can("contacts.read") },
  ].filter((w) => w.visible);
  const showWidget = (key) => widgets[key] && widgetOptions.some((w) => w.key === key);

  const shortcuts = [
    { label: "Unified Social Inbox", sub: `${kpis.unread_conversations} unread conversation(s)`, icon: Inbox, color: "text-[var(--accent)]", to: "/marketing/inbox" },
    { label: "Support Helpdesk", sub: `${kpis.open_tickets} open support ticket(s)`, icon: LifeBuoy, color: "text-amber-500", to: "/operations/tickets" },
    { label: "Team Tasks", sub: `${kpis.pending_tasks} pending task(s)`, icon: CheckSquare, color: "text-emerald-500", to: "/operations/tasks" },
  ].filter((s) => canOpen(s.to));

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-lg font-semibold tracking-tight">Business Command Center</h1>
          <p className="text-xs text-[var(--text-secondary)] mt-0.5">
            Real-time intelligence across Marketing, CRM, Support &amp; Operations
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={days}
            onChange={(e) => setDays(Number(e.target.value))}
            className="nx-input py-1.5"
          >
            <option value={7}>Last 7 days</option>
            <option value={14}>Last 14 days</option>
            <option value={30}>Last 30 days</option>
          </select>

          {shows("content.read") && (
            <select
              value={platform}
              onChange={(e) => setPlatform(e.target.value)}
              className="nx-input py-1.5"
            >
              <option value="">All Platforms</option>
              <option value="linkedin">LinkedIn</option>
              <option value="instagram">Instagram</option>
              <option value="facebook">Facebook</option>
              <option value="x">X</option>
            </select>
          )}

          {can("campaigns.read") && (
            <select
              value={campaignId}
              onChange={(e) => setCampaignId(e.target.value)}
              className="nx-input py-1.5"
            >
              <option value="">All Campaigns</option>
              {campaigns.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
          )}

          <button
            onClick={() => setCustomizing((v) => !v)}
            className="nx-btn-secondary inline-flex items-center gap-1.5"
          >
            <SlidersHorizontal className="w-3.5 h-3.5" />
            Customize
          </button>
        </div>
      </div>

      {customizing && (
        <div className="nx-card p-4 flex flex-wrap items-center gap-4 text-xs">
          <span className="font-medium text-[var(--text-secondary)]">Visible Widgets:</span>
          {widgetOptions.map((w) => (
            <label key={w.key} className="inline-flex items-center gap-1.5 cursor-pointer">
              <input
                type="checkbox"
                checked={widgets[w.key]}
                onChange={(e) => saveWidgetPrefs({ ...widgets, [w.key]: e.target.checked })}
              />
              <span>{w.label}</span>
            </label>
          ))}
        </div>
      )}

      {widgets.aiSummary && ai_summary && (
        <div className="nx-card p-4 border-l-4 border-l-[var(--accent)] flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-start gap-3">
            <div className="p-2 rounded-lg bg-[var(--accent-soft)] text-[var(--accent)] shrink-0">
              <Bot className="w-4 h-4" />
            </div>
            <div>
              <div className="text-xs font-semibold text-[var(--accent)]">Nexora AI Executive Brief</div>
              <p className="text-xs text-[var(--text-primary)] mt-0.5 leading-relaxed">{ai_summary}</p>
            </div>
          </div>
          {canOpen("/ai-brain") && (
            <button onClick={() => navigate("/ai-brain")} className="nx-btn-secondary shrink-0">
              Ask AI Brain →
            </button>
          )}
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {cards.map(({ label, value, sub, icon: Icon, to }) => (
          <div
            key={label}
            onClick={canOpen(to) ? () => navigate(to) : undefined}
            className={`nx-card p-4 flex items-start justify-between transition ${
              canOpen(to) ? "hover:border-[var(--accent)]/50 cursor-pointer" : ""
            }`}
          >
            <div>
              <div className="text-xs text-[var(--text-secondary)]">{label}</div>
              <div className="text-2xl font-semibold font-mono-num mt-1">{value}</div>
              <div className="text-[11px] text-[var(--text-muted)] mt-1">{sub}</div>
            </div>
            <div className="p-2 rounded-lg nx-elevated text-[var(--text-secondary)]">
              <Icon className="w-4 h-4" />
            </div>
          </div>
        ))}
      </div>

      {showWidget("trendChart") && (
        <div className="nx-card p-5">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-sm font-medium">Impressions &amp; Engagement Trend</h2>
              <p className="text-xs text-[var(--text-muted)]">Last {days} days across connected channels</p>
            </div>
          </div>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={daily_trend}>
                <CartesianGrid stroke="var(--chart-grid)" strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="date" stroke="var(--chart-axis)" tick={{ fontSize: 11 }} />
                <YAxis stroke="var(--chart-axis)" tick={{ fontSize: 11 }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "var(--tooltip-bg)",
                    borderColor: "var(--tooltip-border)",
                    color: "var(--text-primary)",
                    fontSize: "12px",
                    borderRadius: "8px",
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="impressions"
                  stroke="#6366F1"
                  fill="#6366F1"
                  fillOpacity={0.15}
                  strokeWidth={2}
                />
                <Area
                  type="monotone"
                  dataKey="engagements"
                  stroke="#10B981"
                  fill="#10B981"
                  fillOpacity={0.12}
                  strokeWidth={2}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {showWidget("upcomingPosts") && (
          <div className="nx-card p-5">
            <div className="flex items-center justify-between mb-3">
              <h2 className="text-sm font-medium flex items-center gap-2">
                <CalendarClock className="w-4 h-4 text-[var(--accent)]" />
                Upcoming Scheduled Posts
              </h2>
              <button onClick={() => navigate("/calendar")} className="text-xs text-[var(--accent)] hover:underline cursor-pointer">
                View Calendar
              </button>
            </div>
            <div className="space-y-2.5">
              {upcoming_posts.length === 0 && (
                <p className="text-xs text-[var(--text-muted)]">No scheduled posts yet.</p>
              )}
              {upcoming_posts.map((p) => (
                <div key={p.id} className="flex items-center justify-between p-3 rounded-lg nx-elevated">
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-medium truncate">{p.title}</span>
                      {p.ai_generated && (
                        <span className="text-[10px] px-1.5 py-0.5 rounded bg-[var(--accent-soft)] text-[var(--accent)]">
                          AI
                        </span>
                      )}
                    </div>
                    <div className="text-[11px] text-[var(--text-muted)] mt-0.5 font-mono-num">
                      {p.scheduled_at ? new Date(p.scheduled_at).toLocaleString() : "Unscheduled"}
                    </div>
                  </div>
                  <div className="flex gap-1">
                    {p.platforms.map((pl) => (
                      <span
                        key={pl}
                        className="text-[10px] uppercase px-1.5 py-0.5 rounded nx-card text-[var(--text-secondary)]"
                      >
                        {pl}
                      </span>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {showWidget("recentSignals") && (
          <div className="nx-card p-5">
            <div className="flex items-center justify-between mb-3">
              <h2 className="text-sm font-medium flex items-center gap-2">
                <Inbox className="w-4 h-4 text-emerald-500" />
                Recent Social → CRM Signals
              </h2>
              <button onClick={() => navigate("/crm/contacts")} className="text-xs text-[var(--accent)] hover:underline cursor-pointer">
                View Contacts
              </button>
            </div>
            <div className="space-y-2.5">
              {recent_signals.length === 0 && (
                <p className="text-xs text-[var(--text-muted)]">No interactions recorded yet.</p>
              )}
              {recent_signals.map((sig) => (
                <div key={sig.id} className="p-3 rounded-lg nx-elevated">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-medium">
                      {sig.contact_name}{" "}
                      <span className="text-[var(--text-muted)] font-normal">({sig.platform})</span>
                    </span>
                    <span className="font-mono-num text-[11px] px-1.5 py-0.5 rounded nx-card">
                      Score {sig.lead_score}
                    </span>
                  </div>
                  <p className="text-xs text-[var(--text-secondary)] mt-1 line-clamp-2">{sig.content}</p>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        {shortcuts.map(({ label, sub, icon: Icon, color, to }) => (
          <button key={to} onClick={() => navigate(to)} className="nx-card p-3.5 flex items-center gap-3 hover:border-[var(--accent)]/50 cursor-pointer text-left">
            <Icon className={`w-4 h-4 ${color}`} />
            <div>
              <div className="text-xs font-medium">{label}</div>
              <div className="text-[11px] text-[var(--text-muted)]">{sub}</div>
            </div>
          </button>
        ))}
      </div>
    </div>
  );
}
