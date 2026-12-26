import { useEffect, useState } from "react";
import { Inbox, Send, Sparkles, UserPlus } from "lucide-react";
import AssignSelect from "../components/AssignSelect";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { apiRequest } from "../lib/api";
import { useTeam } from "../lib/useTeam";

export default function InboxPage() {
  const { workspaceVersion, can } = useAuth();
  const toast = useToast();
  const { team, canAssign, assign } = useTeam();

  const [conversations, setConversations] = useState([]);
  const [selected, setSelected] = useState(null);
  const [platformFilter, setPlatformFilter] = useState("");
  const [replyBody, setReplyBody] = useState("");
  const [isInternal, setIsInternal] = useState(false);

  async function loadList() {
    const params = new URLSearchParams();
    if (platformFilter) params.set("platform", platformFilter);
    const res = await apiRequest(`/inbox/conversations?${params.toString()}`);
    setConversations(res.conversations || []);
    if (!selected && res.conversations?.length) {
      openConversation(res.conversations[0].id);
    }
  }

  async function openConversation(id) {
    try {
      const res = await apiRequest(`/inbox/conversations/${id}`);
      setSelected(res.conversation);
    } catch (err) {
      toast.error(err.message);
    }
  }

  useEffect(() => {
    loadList().catch((e) => toast.error(e.message));
  }, [platformFilter, workspaceVersion]);

  async function sendMessage(e) {
    e.preventDefault();
    if (!selected || !replyBody.trim()) return;
    try {
      const res = await apiRequest(`/inbox/conversations/${selected.id}/messages`, {
        method: "POST",
        body: JSON.stringify({ body: replyBody, is_internal_note: isInternal }),
      });
      setSelected(res.conversation);
      setReplyBody("");
      loadList();
    } catch (err) {
      toast.error(err.message);
    }
  }

  async function suggestReply() {
    if (!selected) return;
    try {
      const res = await apiRequest(`/inbox/conversations/${selected.id}/ai-suggest`, {
        method: "POST",
      });
      setReplyBody(res.reply);
      setIsInternal(false);
    } catch (err) {
      toast.error(err.message);
    }
  }

  async function convertToLead() {
    if (!selected) return;
    try {
      await apiRequest(`/inbox/conversations/${selected.id}/convert-lead`, { method: "POST" });
      toast.success("Conversation converted to CRM Lead");
      openConversation(selected.id);
    } catch (err) {
      toast.error(err.message);
    }
  }

  async function updateStatus(status) {
    if (!selected) return;
    try {
      const res = await apiRequest(`/inbox/conversations/${selected.id}`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      });
      setSelected(res.conversation);
      loadList();
    } catch (err) {
      toast.error(err.message);
    }
  }

  async function assignConversation(userId) {
    const res = await assign(`/inbox/conversations/${selected.id}`, selected.subject || "Conversation", userId);
    if (!res) return;
    setSelected(res.conversation);
    loadList().catch((e) => toast.error(e.message));
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-lg font-semibold tracking-tight flex items-center gap-2">
            <Inbox className="w-5 h-5 text-[var(--accent)]" />
            Unified Social Inbox
          </h1>
          <p className="text-xs text-[var(--text-secondary)] mt-0.5">
            Manage cross-channel DMs &amp; comments, collaborate with internal notes, and convert to leads
          </p>
        </div>
        <select value={platformFilter} onChange={(e) => setPlatformFilter(e.target.value)} className="nx-input">
          <option value="">All Platforms</option>
          <option value="linkedin">LinkedIn</option>
          <option value="instagram">Instagram</option>
          <option value="facebook">Facebook</option>
          <option value="x">X</option>
        </select>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 h-[70vh]">
        <div className="nx-card p-3 overflow-y-auto space-y-2">
          {conversations.length === 0 && (
            <div className="text-xs text-[var(--text-muted)] p-4 text-center">No conversations found.</div>
          )}
          {conversations.map((c) => (
            <div
              key={c.id}
              onClick={() => openConversation(c.id)}
              className={`p-3 rounded-lg cursor-pointer transition border ${
                selected?.id === c.id
                  ? "bg-[var(--accent-soft)] border-[var(--accent)]/40"
                  : "nx-elevated border-transparent hover:border-[var(--border-subtle)]"
              }`}
            >
              <div className="flex items-center justify-between text-xs">
                <span className="font-semibold truncate">{c.contact?.full_name || c.subject}</span>
                <span className="text-[10px] uppercase px-1.5 py-0.5 rounded nx-card">{c.platform}</span>
              </div>
              <div className="text-[11px] text-[var(--text-secondary)] truncate mt-1">{c.subject}</div>
              <div className="flex items-center justify-between text-[10px] text-[var(--text-muted)] mt-1.5">
                <span className="capitalize">{c.status} · {c.sentiment_label || "neutral"}</span>
                {c.unread_count > 0 && (
                  <span className="px-1.5 py-0.2 rounded-full bg-[var(--accent)] text-white">{c.unread_count}</span>
                )}
              </div>
            </div>
          ))}
        </div>

        <div className="lg:col-span-2 nx-card flex flex-col overflow-hidden">
          {!selected ? (
            <div className="flex-1 flex items-center justify-center text-xs text-[var(--text-muted)]">
              Select a conversation to view messages
            </div>
          ) : (
            <>
              <div className="p-4 border-b border-[var(--border-subtle)] flex flex-wrap items-center justify-between gap-2">
                <div>
                  <div className="text-sm font-semibold">{selected.subject}</div>
                  <div className="text-[11px] text-[var(--text-muted)]">
                    {selected.contact?.full_name || "Prospect"} · {selected.platform.toUpperCase()}
                  </div>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  {canAssign && (
                    <AssignSelect
                      team={team}
                      permission="inbox.read"
                      value={selected.assigned_to}
                      onChange={assignConversation}
                      className="py-1"
                    />
                  )}
                  <select
                    value={selected.status}
                    onChange={(e) => updateStatus(e.target.value)}
                    className="nx-input py-1"
                  >
                    <option value="open">Open</option>
                    <option value="pending">Pending</option>
                    <option value="resolved">Resolved</option>
                  </select>
                  {can("inbox.convert_lead") && (
                    <button onClick={convertToLead} className="nx-btn-secondary inline-flex items-center gap-1">
                      <UserPlus className="w-3.5 h-3.5" />
                      Convert to Lead
                    </button>
                  )}
                </div>
              </div>

              <div className="flex-1 overflow-y-auto p-4 space-y-3">
                {(selected.messages || []).map((m) => (
                  <div
                    key={m.id}
                    className={`p-3 rounded-xl text-xs max-w-lg ${
                      m.is_internal_note
                        ? "bg-amber-500/10 border border-amber-500/30 mx-auto"
                        : m.sender_type === "agent"
                        ? "ml-auto bg-[var(--accent)] text-white"
                        : "mr-auto nx-elevated"
                    }`}
                  >
                    <div className="text-[10px] opacity-75 mb-1">
                      {m.sender_name} {m.is_internal_note ? "(Internal Note)" : ""}
                    </div>
                    <div>{m.body}</div>
                  </div>
                ))}
              </div>

              <form onSubmit={sendMessage} className="p-3 border-t border-[var(--border-subtle)] space-y-2">
                <div className="flex items-center justify-between">
                  <label className="inline-flex items-center gap-1.5 text-xs text-[var(--text-secondary)] cursor-pointer">
                    <input
                      type="checkbox"
                      checked={isInternal}
                      onChange={(e) => setIsInternal(e.target.checked)}
                    />
                    Internal team note
                  </label>
                  <button
                    type="button"
                    onClick={suggestReply}
                    className="text-xs text-[var(--accent)] hover:underline inline-flex items-center gap-1 cursor-pointer"
                  >
                    <Sparkles className="w-3.5 h-3.5" />
                    AI Smart Reply
                  </button>
                </div>
                <div className="flex gap-2">
                  <input
                    value={replyBody}
                    onChange={(e) => setReplyBody(e.target.value)}
                    placeholder={isInternal ? "Add an internal note..." : "Write a reply..."}
                    className="nx-input flex-1"
                  />
                  <button type="submit" className="nx-btn-primary inline-flex items-center gap-1.5">
                    <Send className="w-3.5 h-3.5" />
                    Send
                  </button>
                </div>
              </form>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
