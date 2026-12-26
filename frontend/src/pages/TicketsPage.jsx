import { useEffect, useState } from "react";
import { LifeBuoy, Plus, Sparkles, X } from "lucide-react";
import AssignSelect from "../components/AssignSelect";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { apiRequest } from "../lib/api";
import { useTeam } from "../lib/useTeam";

export default function TicketsPage() {
  const { workspaceVersion } = useAuth();
  const toast = useToast();
  const { team, canAssign, assign } = useTeam();

  const [tickets, setTickets] = useState([]);
  const [selected, setSelected] = useState(null);
  const [showAdd, setShowAdd] = useState(false);
  const [form, setForm] = useState({ subject: "", description: "" });
  const [commentBody, setCommentBody] = useState("");

  async function load() {
    const res = await apiRequest("/tickets");
    setTickets(res.tickets || []);
  }

  useEffect(() => {
    load().catch((e) => toast.error(e.message));
  }, [workspaceVersion]);

  async function openTicket(id) {
    const res = await apiRequest(`/tickets/${id}`);
    setSelected(res.ticket);
  }

  async function handleCreate(e) {
    e.preventDefault();
    try {
      const res = await apiRequest("/tickets", { method: "POST", body: JSON.stringify(form) });
      toast.success(`Ticket ${res.ticket.ticket_code} created & triaged by AI`);
      setShowAdd(false);
      setForm({ subject: "", description: "" });
      setSelected(res.ticket);
      if (res.ai_draft_reply) setCommentBody(res.ai_draft_reply);
      load();
    } catch (err) {
      toast.error(err.message);
    }
  }

  async function updateStatus(status) {
    if (!selected) return;
    const res = await apiRequest(`/tickets/${selected.id}`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    });
    setSelected(res.ticket);
    load();
  }

  async function assignTicket(userId) {
    const res = await assign(`/tickets/${selected.id}`, selected.ticket_code, userId);
    if (!res) return;
    setSelected(res.ticket);
    load().catch((e) => toast.error(e.message));
  }

  async function addComment(e) {
    e.preventDefault();
    if (!selected || !commentBody.trim()) return;
    const res = await apiRequest(`/tickets/${selected.id}/comments`, {
      method: "POST",
      body: JSON.stringify({ body: commentBody }),
    });
    setSelected(res.ticket);
    setCommentBody("");
  }

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-lg font-semibold tracking-tight flex items-center gap-2">
            <LifeBuoy className="w-5 h-5 text-[var(--accent)]" />
            Customer Support &amp; Helpdesk
          </h1>
          <p className="text-xs text-[var(--text-secondary)] mt-0.5">
            AI-triaged support tickets with SLA tracking, sentiment detection, and reply drafting
          </p>
        </div>
        <button onClick={() => setShowAdd(true)} className="nx-btn-primary inline-flex items-center gap-1.5">
          <Plus className="w-3.5 h-3.5" />
          New Ticket
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="nx-card p-3 space-y-2">
          {tickets.map((t) => (
            <div
              key={t.id}
              onClick={() => openTicket(t.id)}
              className={`p-3 rounded-lg cursor-pointer border ${
                selected?.id === t.id
                  ? "bg-[var(--accent-soft)] border-[var(--accent)]/40"
                  : "nx-elevated border-transparent"
              }`}
            >
              <div className="flex items-center justify-between text-[11px]">
                <span className="font-mono-num font-semibold text-[var(--accent)]">{t.ticket_code}</span>
                <span className="uppercase px-1.5 py-0.5 rounded nx-card">{t.priority}</span>
              </div>
              <div className="text-xs font-medium mt-1">{t.subject}</div>
              <div className="text-[10px] text-[var(--text-muted)] mt-1 capitalize">
                {t.status} · {t.category}
              </div>
            </div>
          ))}
        </div>

        <div className="lg:col-span-2 nx-card p-5 space-y-4">
          {!selected ? (
            <div className="text-xs text-[var(--text-muted)] py-12 text-center">
              Select a ticket to inspect details, AI summary, and comments.
            </div>
          ) : (
            <>
              <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-[var(--border-subtle)]">
                <div>
                  <div className="text-xs font-mono-num text-[var(--accent)]">{selected.ticket_code}</div>
                  <h2 className="text-base font-semibold">{selected.subject}</h2>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  {canAssign && (
                    <AssignSelect
                      team={team}
                      permission="tickets.read"
                      value={selected.assigned_to}
                      onChange={assignTicket}
                    />
                  )}
                  <select value={selected.status} onChange={(e) => updateStatus(e.target.value)} className="nx-input">
                    <option value="open">Open</option>
                    <option value="in_progress">In Progress</option>
                    <option value="waiting">Waiting</option>
                    <option value="resolved">Resolved</option>
                    <option value="closed">Closed</option>
                  </select>
                </div>
              </div>

              <div className="nx-elevated p-3 rounded-lg text-xs space-y-1">
                <div className="flex items-center gap-1.5 text-[var(--accent)] font-medium">
                  <Sparkles className="w-3.5 h-3.5" />
                  AI Triage Summary ({selected.category} · {selected.sentiment_label || "neutral"})
                </div>
                <p className="text-[var(--text-secondary)]">{selected.ai_summary || selected.description}</p>
              </div>

              <div className="text-xs text-[var(--text-primary)]">{selected.description}</div>

              <div className="space-y-2 max-h-60 overflow-y-auto">
                {(selected.comments || []).map((c) => (
                  <div key={c.id} className="nx-elevated p-3 rounded-lg text-xs">
                    <div className="text-[10px] text-[var(--text-muted)] mb-1">
                      {c.author_name} · {new Date(c.created_at).toLocaleString()}
                    </div>
                    <div>{c.body}</div>
                  </div>
                ))}
              </div>

              <form onSubmit={addComment} className="flex gap-2 pt-2 border-t border-[var(--border-subtle)]">
                <input
                  value={commentBody}
                  onChange={(e) => setCommentBody(e.target.value)}
                  placeholder="Write a reply or resolution note..."
                  className="nx-input flex-1"
                />
                <button type="submit" className="nx-btn-primary">
                  Reply
                </button>
              </form>
            </>
          )}
        </div>
      </div>

      {showAdd && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <form onSubmit={handleCreate} className="nx-card w-full max-w-md p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold">Create Support Ticket</h2>
              <button type="button" onClick={() => setShowAdd(false)} className="cursor-pointer">
                <X className="w-4 h-4 text-[var(--text-muted)]" />
              </button>
            </div>
            <input required placeholder="Subject *" value={form.subject} onChange={(e) => setForm({ ...form, subject: e.target.value })} className="nx-input w-full" />
            <textarea required rows={4} placeholder="Describe the issue (AI will auto-classify priority & draft reply)..." value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} className="nx-input w-full" />
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setShowAdd(false)} className="nx-btn-secondary">Cancel</button>
              <button type="submit" className="nx-btn-primary">Create Ticket</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
