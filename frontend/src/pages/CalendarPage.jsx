import { useEffect, useState } from "react";
import { Calendar as CalIcon, ChevronLeft, ChevronRight, Play } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { apiRequest } from "../lib/api";
import { useTeam } from "../lib/useTeam";

export default function CalendarPage() {
  const { workspaceVersion } = useAuth();
  const toast = useToast();
  const { team, canAssign, nameOf } = useTeam();
  const [posts, setPosts] = useState([]);
  const [monthOffset, setMonthOffset] = useState(0); // 0 = this month, -1 = last month, 1 = next month
  const [person, setPerson] = useState(""); // "" = all people, "none" = no one yet, or a user id

  async function load() {
    const res = await apiRequest("/social/posts");
    setPosts(res.posts || []);
  }

  useEffect(() => {
    load().catch((e) => toast.error(e.message));
  }, [workspaceVersion]);

  async function runScheduled() {
    try {
      const res = await apiRequest("/social/posts/run-scheduled", { method: "POST" });
      toast.success(`Published ${res.published_count} due scheduled post(s)`);
      load();
    } catch (err) {
      toast.error(err.message);
    }
  }

  const now = new Date();
  const shown = new Date(now.getFullYear(), now.getMonth() + monthOffset, 1); // JS also changes the year when needed
  const year = shown.getFullYear();
  const month = shown.getMonth();
  const daysInMonth = new Date(year, month + 1, 0).getDate();
  const firstDay = new Date(year, month, 1).getDay();

  const cells = [];
  for (let i = 0; i < firstDay; i++) cells.push(null);
  for (let d = 1; d <= daysInMonth; d++) cells.push(d);

  const marketing = team.filter((m) => m.permissions?.includes("content.read"));
  const shownPosts = posts.filter((p) => {
    if (!canAssign || !person) return true;
    return person === "none" ? !p.assigned_to : p.assigned_to === Number(person);
  });

  function postsForDay(day) {
    if (!day) return [];
    return shownPosts.filter((p) => {
      const dtStr = p.scheduled_at || p.published_at || p.created_at;
      if (!dtStr) return false;
      const dt = new Date(dtStr);
      return dt.getFullYear() === year && dt.getMonth() === month && dt.getDate() === day;
    });
  }

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-lg font-semibold tracking-tight flex items-center gap-2">
            <CalIcon className="w-5 h-5 text-[var(--accent)]" />
            Content Calendar — {shown.toLocaleString("default", { month: "long", year: "numeric" })}
          </h1>
          <p className="text-xs text-[var(--text-secondary)] mt-0.5">
            Visual schedule of drafts, scheduled posts, and published content
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button onClick={() => setMonthOffset(monthOffset - 1)} aria-label="Previous month" title="Previous month" className="nx-btn-secondary">
            <ChevronLeft className="w-3.5 h-3.5" />
          </button>
          <button onClick={() => setMonthOffset(monthOffset + 1)} aria-label="Next month" title="Next month" className="nx-btn-secondary">
            <ChevronRight className="w-3.5 h-3.5" />
          </button>
          {canAssign && (
            <select
              aria-label="Show posts of"
              value={person}
              onChange={(e) => setPerson(e.target.value)}
              className="nx-input"
            >
              <option value="">All people</option>
              {marketing.map((m) => (
                <option key={m.user_id} value={m.user_id}>
                  {m.name}
                </option>
              ))}
              <option value="none">No one yet</option>
            </select>
          )}
          <button onClick={runScheduled} className="nx-btn-secondary inline-flex items-center gap-1.5">
            <Play className="w-3.5 h-3.5" />
            Run Due Scheduled Posts
          </button>
        </div>
      </div>

      <div className="nx-card p-4">
        <div className="grid grid-cols-7 gap-2 text-center text-[11px] font-semibold text-[var(--text-muted)] pb-2">
          {["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].map((d) => (
            <div key={d}>{d}</div>
          ))}
        </div>
        <div className="grid grid-cols-7 gap-2">
          {cells.map((day, idx) => {
            const dayPosts = postsForDay(day);
            const isToday = monthOffset === 0 && day === now.getDate();
            return (
              <div
                key={idx}
                className={`min-h-[96px] p-2 rounded-lg border text-xs ${
                  day
                    ? isToday
                      ? "nx-elevated border-[var(--accent)]"
                      : "nx-elevated border-[var(--border-subtle)]"
                    : "border-transparent"
                }`}
              >
                {day && (
                  <>
                    <div className={`font-mono-num text-[11px] mb-1 ${isToday ? "text-[var(--accent)] font-bold" : "text-[var(--text-muted)]"}`}>
                      {day}
                    </div>
                    <div className="space-y-1">
                      {dayPosts.slice(0, 3).map((p) => (
                        <div
                          key={p.id}
                          className="px-1.5 py-0.5 rounded text-[10px] truncate bg-[var(--accent-soft)] text-[var(--accent)]"
                          title={`${p.title} (${p.status})${canAssign ? ` · ${nameOf(p.assigned_to)}` : ""}`}
                        >
                          {p.title}
                          {canAssign && (
                            <div className="truncate text-[var(--text-muted)]">{nameOf(p.assigned_to)}</div>
                          )}
                        </div>
                      ))}
                    </div>
                  </>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
