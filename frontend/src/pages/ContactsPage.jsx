import { useEffect, useState } from "react";
import { Download, Plus, Search, Sparkles, Trash2, Upload, UserCheck, X } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { apiRequest, getToken, getWorkspaceId } from "../lib/api";

export default function ContactsPage() {
  const { workspaceVersion, can } = useAuth();
  const toast = useToast();

  const [contacts, setContacts] = useState([]);
  const [q, setQ] = useState("");
  const [stageFilter, setStageFilter] = useState("");
  const [selected360, setSelected360] = useState(null);
  const [loading360, setLoading360] = useState(false);

  const [showAdd, setShowAdd] = useState(false);
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    phone: "",
    company: "",
    social_platform: "linkedin",
    social_handle: "",
    lifecycle_stage: "lead",
    tags: "",
  });

  const [ixText, setIxText] = useState("");
  const [ixType, setIxType] = useState("comment");
  const [smartReply, setSmartReply] = useState("");

  // Only owner, admin and manager can give a customer to someone.
  const canAssign = can("records.assign");
  const [team, setTeam] = useState([]);
  const [assigning, setAssigning] = useState(false);

  async function loadContacts() {
    const params = new URLSearchParams();
    if (q) params.set("q", q);
    if (stageFilter) params.set("lifecycle_stage", stageFilter);
    const data = await apiRequest(`/crm/contacts?${params.toString()}`);
    setContacts(data.contacts || []);
  }

  useEffect(() => {
    loadContacts().catch((e) => toast.error(e.message));
  }, [q, stageFilter, workspaceVersion]);

  useEffect(() => {
    if (!canAssign) {
      setTeam([]);
      return;
    }
    apiRequest("/auth/workspace/members")
      .then((data) => setTeam(data.members || []))
      .catch((e) => toast.error(e.message));
  }, [canAssign, workspaceVersion]);

  async function handleAssign(value) {
    const contact = selected360.contact;
    const userId = value ? Number(value) : null;
    setAssigning(true);
    try {
      const res = await apiRequest(`/crm/contacts/${contact.id}`, {
        method: "PATCH",
        body: JSON.stringify({ assigned_to: userId }),
      });
      setSelected360((prev) =>
        prev?.contact.id === contact.id
          ? { ...prev, contact: { ...prev.contact, assigned_to: res.contact.assigned_to } }
          : prev
      );
      const person = team.find((m) => m.user_id === userId);
      toast.success(
        person ? `${contact.full_name} is now assigned to ${person.name}` : `${contact.full_name} is not assigned to anyone`
      );
    } catch (err) {
      toast.error(err.message);
    } finally {
      setAssigning(false);
    }
  }

  async function open360(id) {
    setLoading360(true);
    setSmartReply("");
    try {
      const data = await apiRequest(`/crm/contacts/${id}/360`);
      setSelected360(data);
    } catch (e) {
      toast.error(e.message);
    } finally {
      setLoading360(false);
    }
  }

  async function handleCreate(e) {
    e.preventDefault();
    try {
      const payload = {
        ...form,
        tags: form.tags
          .split(",")
          .map((t) => t.trim())
          .filter(Boolean),
      };
      await apiRequest("/crm/contacts", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      toast.success("Contact created");
      setShowAdd(false);
      setForm({
        full_name: "",
        email: "",
        phone: "",
        company: "",
        social_platform: "linkedin",
        social_handle: "",
        lifecycle_stage: "lead",
        tags: "",
      });
      loadContacts();
    } catch (err) {
      toast.error(err.message);
    }
  }

  async function handleAddInteraction(e) {
    e.preventDefault();
    if (!selected360 || !ixText.trim()) return;
    try {
      await apiRequest(`/crm/contacts/${selected360.contact.id}/interactions`, {
        method: "POST",
        body: JSON.stringify({ type: ixType, content: ixText }),
      });
      setIxText("");
      toast.success("Interaction logged & lead score updated");
      await open360(selected360.contact.id);
      loadContacts();
    } catch (err) {
      toast.error(err.message);
    }
  }

  async function handleSmartReply(text) {
    try {
      const res = await apiRequest("/ai/smart-reply", {
        method: "POST",
        body: JSON.stringify({
          text,
          contact_name: selected360?.contact?.full_name || "there",
        }),
      });
      setSmartReply(res.reply);
    } catch (err) {
      toast.error(err.message);
    }
  }

  async function handleDelete(id) {
    try {
      await apiRequest(`/crm/contacts/${id}`, { method: "DELETE" });
      toast.success("Contact deleted");
      setSelected360(null);
      loadContacts();
    } catch (err) {
      toast.error(err.message);
    }
  }

  async function handleExportCSV() {
    try {
      const res = await fetch("/api/crm/contacts/export", {
        headers: {
          Authorization: `Bearer ${getToken()}`,
          "X-Workspace-Id": getWorkspaceId(),
        },
      });
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "nexora_contacts.csv";
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      toast.error("Export failed");
    }
  }

  async function handleImportCSV(e) {
    const file = e.target.files?.[0];
    if (!file) return;
    const text = await file.text();
    const lines = text.split(/\r?\n/).filter(Boolean);
    if (lines.length < 2) return;
    const headers = lines[0].split(",").map((h) => h.trim().toLowerCase());
    const rows = lines.slice(1).map((line) => {
      const cols = line.split(",");
      const obj = {};
      headers.forEach((h, i) => {
        obj[h] = (cols[i] || "").trim();
      });
      return obj;
    });
    try {
      const res = await apiRequest("/crm/contacts/import", {
        method: "POST",
        body: JSON.stringify({ contacts: rows }),
      });
      toast.success(`Imported ${res.created} contact(s), skipped ${res.skipped}`);
      loadContacts();
    } catch (err) {
      toast.error(err.message);
    }
    e.target.value = "";
  }

  // People who can open customers, plus the current person even if their role changed or they left.
  const currentId = selected360?.contact.assigned_to;
  const assignees = team.filter((m) => m.can_have_customers || m.user_id === currentId);
  if (currentId && !assignees.some((m) => m.user_id === currentId)) {
    assignees.push({ user_id: currentId, name: "Former member", role: "no access" });
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-lg font-semibold tracking-tight">Contacts &amp; Customer 360</h1>
          <p className="text-xs text-[var(--text-secondary)] mt-0.5">
            Unified customer profiles combining social handles, interactions, deals, tickets, and AI intelligence
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {can("contacts.export") && (
            <button onClick={handleExportCSV} className="nx-btn-secondary inline-flex items-center gap-1.5">
              <Download className="w-3.5 h-3.5" />
              Export CSV
            </button>
          )}
          <label className="nx-btn-secondary inline-flex items-center gap-1.5 cursor-pointer">
            <Upload className="w-3.5 h-3.5" />
            Import CSV
            <input type="file" accept=".csv" className="hidden" onChange={handleImportCSV} />
          </label>
          <button onClick={() => setShowAdd(true)} className="nx-btn-primary inline-flex items-center gap-1.5">
            <Plus className="w-3.5 h-3.5" />
            Add Contact
          </button>
        </div>
      </div>

      <div className="flex flex-wrap gap-3">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="w-3.5 h-3.5 text-[var(--text-muted)] absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search by name, email, or company..."
            className="nx-input w-full pl-8"
          />
        </div>
        <select
          value={stageFilter}
          onChange={(e) => setStageFilter(e.target.value)}
          className="nx-input"
        >
          <option value="">All Lifecycle Stages</option>
          <option value="lead">Lead</option>
          <option value="qualified">Qualified</option>
          <option value="customer">Customer</option>
        </select>
      </div>

      <div className="nx-card overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-[var(--border-subtle)] text-[var(--text-muted)]">
            <tr>
              <th className="py-3 px-4 font-medium">Contact</th>
              <th className="py-3 px-4 font-medium">Company</th>
              <th className="py-3 px-4 font-medium">Stage</th>
              <th className="py-3 px-4 font-medium">Social</th>
              <th className="py-3 px-4 font-medium">Lead Score</th>
              <th className="py-3 px-4 font-medium">Tags</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[var(--border-subtle)]">
            {contacts.length === 0 && (
              <tr>
                <td colSpan={6} className="py-8 text-center text-[var(--text-muted)]">
                  No contacts found. Add or import contacts to get started.
                </td>
              </tr>
            )}
            {contacts.map((c) => (
              <tr
                key={c.id}
                onClick={() => open360(c.id)}
                className="hover:bg-[var(--bg-elevated)] cursor-pointer transition"
              >
                <td className="py-3 px-4">
                  <div className="font-medium text-[var(--text-primary)]">{c.full_name}</div>
                  <div className="text-[11px] text-[var(--text-muted)]">{c.email || "—"}</div>
                </td>
                <td className="py-3 px-4 text-[var(--text-secondary)]">{c.company || "—"}</td>
                <td className="py-3 px-4">
                  <span className="px-2 py-0.5 rounded-full text-[11px] capitalize nx-elevated">
                    {c.lifecycle_stage}
                  </span>
                </td>
                <td className="py-3 px-4">
                  <div className="flex flex-wrap gap-1">
                    {(c.social_profiles || []).map((sp) => (
                      <span key={sp.id} className="text-[10px] uppercase px-1.5 py-0.5 rounded nx-elevated text-[var(--text-secondary)]">
                        {sp.platform}
                      </span>
                    ))}
                  </div>
                </td>
                <td className="py-3 px-4 font-mono-num font-semibold text-[var(--accent)]">
                  {c.lead_score}
                </td>
                <td className="py-3 px-4">
                  <div className="flex flex-wrap gap-1">
                    {(c.tags || []).map((t) => (
                      <span key={t} className="text-[10px] px-1.5 py-0.5 rounded bg-[var(--accent-soft)] text-[var(--accent)]">
                        {t}
                      </span>
                    ))}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Add Contact Modal */}
      {showAdd && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <form onSubmit={handleCreate} className="nx-card w-full max-w-md p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold">Add Contact</h2>
              <button type="button" onClick={() => setShowAdd(false)} className="cursor-pointer">
                <X className="w-4 h-4 text-[var(--text-muted)]" />
              </button>
            </div>
            <input
              required
              placeholder="Full Name *"
              value={form.full_name}
              onChange={(e) => setForm({ ...form, full_name: e.target.value })}
              className="nx-input w-full"
            />
            <div className="grid grid-cols-2 gap-2">
              <input
                type="email"
                placeholder="Email"
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
                className="nx-input w-full"
              />
              <input
                placeholder="Phone"
                value={form.phone}
                onChange={(e) => setForm({ ...form, phone: e.target.value })}
                className="nx-input w-full"
              />
            </div>
            <div className="grid grid-cols-2 gap-2">
              <input
                placeholder="Company"
                value={form.company}
                onChange={(e) => setForm({ ...form, company: e.target.value })}
                className="nx-input w-full"
              />
              <select
                value={form.lifecycle_stage}
                onChange={(e) => setForm({ ...form, lifecycle_stage: e.target.value })}
                className="nx-input w-full"
              >
                <option value="lead">Lead</option>
                <option value="qualified">Qualified</option>
                <option value="customer">Customer</option>
              </select>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <select
                value={form.social_platform}
                onChange={(e) => setForm({ ...form, social_platform: e.target.value })}
                className="nx-input w-full"
              >
                <option value="linkedin">LinkedIn</option>
                <option value="instagram">Instagram</option>
                <option value="facebook">Facebook</option>
                <option value="x">X</option>
              </select>
              <input
                placeholder="Social handle (optional)"
                value={form.social_handle}
                onChange={(e) => setForm({ ...form, social_handle: e.target.value })}
                className="nx-input w-full"
              />
            </div>
            <input
              placeholder="Tags (comma-separated, e.g. vip, agency)"
              value={form.tags}
              onChange={(e) => setForm({ ...form, tags: e.target.value })}
              className="nx-input w-full"
            />
            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setShowAdd(false)} className="nx-btn-secondary">
                Cancel
              </button>
              <button type="submit" className="nx-btn-primary">
                Save Contact
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Customer 360 Slide-over Drawer */}
      {(selected360 || loading360) && (
        <div className="fixed inset-y-0 right-0 z-50 w-full max-w-xl nx-card rounded-none border-l border-[var(--border-subtle)] shadow-2xl flex flex-col">
          <div className="h-14 px-5 border-b border-[var(--border-subtle)] flex items-center justify-between">
            <div className="flex items-center gap-2">
              <UserCheck className="w-4 h-4 text-[var(--accent)]" />
              <span className="text-sm font-semibold">
                {loading360 ? "Loading Customer 360..." : `${selected360.contact.full_name} — Customer 360`}
              </span>
            </div>
            <div className="flex items-center gap-2">
              {selected360 && can("contacts.delete") && (
                <button
                  onClick={() => handleDelete(selected360.contact.id)}
                  className="p-1.5 rounded text-rose-500 hover:bg-rose-500/10 cursor-pointer"
                  title="Delete contact"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              )}
              <button
                onClick={() => setSelected360(null)}
                className="p-1.5 rounded text-[var(--text-muted)] hover:text-[var(--text-primary)] cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          </div>

          {selected360 && !loading360 && (
            <div className="flex-1 overflow-y-auto p-5 space-y-5 text-xs">
              {/* Profile Summary */}
              <div className="nx-elevated p-4 rounded-xl grid grid-cols-2 gap-3">
                <div>
                  <div className="text-[var(--text-muted)]">Email</div>
                  <div className="font-medium mt-0.5">{selected360.contact.email || "—"}</div>
                </div>
                <div>
                  <div className="text-[var(--text-muted)]">Company</div>
                  <div className="font-medium mt-0.5">{selected360.contact.company || "—"}</div>
                </div>
                <div>
                  <div className="text-[var(--text-muted)]">Lead Score</div>
                  <div className="font-mono-num font-semibold text-[var(--accent)] mt-0.5">
                    {selected360.contact.lead_score} / 100
                  </div>
                </div>
                <div>
                  <div className="text-[var(--text-muted)]">Churn Risk</div>
                  <div className="capitalize font-medium mt-0.5">{selected360.ai_intelligence.churn_risk}</div>
                </div>
                {canAssign && (
                  <label className="col-span-2 block">
                    <div className="text-[var(--text-muted)]">Assigned to</div>
                    <select
                      value={selected360.contact.assigned_to || ""}
                      onChange={(e) => handleAssign(e.target.value)}
                      disabled={assigning}
                      className="nx-input w-full mt-1"
                    >
                      <option value="">No one yet</option>
                      {assignees.map((m) => (
                        <option key={m.user_id} value={m.user_id}>
                          {m.name} ({m.role.replace("_", " ")})
                        </option>
                      ))}
                    </select>
                  </label>
                )}
              </div>

              {/* AI Intelligence */}
              <div className="nx-card p-4 border-l-4 border-l-[var(--accent)] space-y-2">
                <div className="flex items-center gap-1.5 font-semibold text-[var(--accent)]">
                  <Sparkles className="w-3.5 h-3.5" />
                  AI Customer Intelligence
                </div>
                <div className="text-[var(--text-primary)]">
                  <strong>Next Best Action:</strong> {selected360.ai_intelligence.next_best_action}
                </div>
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {(selected360.ai_intelligence.reasons || []).map((r, i) => (
                    <span key={i} className="text-[11px] px-2 py-0.5 rounded nx-elevated text-[var(--text-secondary)]">
                      {r}
                    </span>
                  ))}
                </div>
              </div>

              {/* Deals, Tickets, Tasks */}
              <div className="grid grid-cols-3 gap-2 text-center">
                <div className="nx-elevated p-3 rounded-lg">
                  <div className="text-lg font-semibold font-mono-num">{selected360.leads.length}</div>
                  <div className="text-[11px] text-[var(--text-muted)]">Deals</div>
                </div>
                <div className="nx-elevated p-3 rounded-lg">
                  <div className="text-lg font-semibold font-mono-num">{selected360.tickets.length}</div>
                  <div className="text-[11px] text-[var(--text-muted)]">Tickets</div>
                </div>
                <div className="nx-elevated p-3 rounded-lg">
                  <div className="text-lg font-semibold font-mono-num">{selected360.tasks.length}</div>
                  <div className="text-[11px] text-[var(--text-muted)]">Tasks</div>
                </div>
              </div>

              {/* Log Interaction */}
              <form onSubmit={handleAddInteraction} className="space-y-2">
                <div className="font-semibold">Log Interaction</div>
                <div className="flex gap-2">
                  <select value={ixType} onChange={(e) => setIxType(e.target.value)} className="nx-input">
                    <option value="comment">Comment</option>
                    <option value="dm">DM</option>
                    <option value="email">Email</option>
                    <option value="call">Call</option>
                  </select>
                  <input
                    value={ixText}
                    onChange={(e) => setIxText(e.target.value)}
                    placeholder="Record customer message or call note..."
                    className="nx-input flex-1"
                  />
                  <button type="submit" className="nx-btn-primary">
                    Log
                  </button>
                </div>
              </form>

              {smartReply && (
                <div className="nx-elevated p-3 rounded-lg border border-[var(--accent)]/40 space-y-1">
                  <div className="text-[11px] font-semibold text-[var(--accent)]">AI Smart Reply Suggestion</div>
                  <p className="text-[var(--text-primary)]">{smartReply}</p>
                </div>
              )}

              {/* Interaction Timeline */}
              <div className="space-y-2">
                <div className="font-semibold">Interaction Timeline</div>
                {(selected360.contact.interactions || []).length === 0 && (
                  <div className="text-[var(--text-muted)]">No interactions yet.</div>
                )}
                {(selected360.contact.interactions || []).map((ix) => (
                  <div key={ix.id} className="nx-elevated p-3 rounded-lg space-y-1.5">
                    <div className="flex items-center justify-between text-[11px] text-[var(--text-muted)]">
                      <span className="uppercase font-medium">{ix.platform} · {ix.type}</span>
                      <span>{new Date(ix.occurred_at).toLocaleString()}</span>
                    </div>
                    <p className="text-[var(--text-primary)]">{ix.content}</p>
                    <div className="flex items-center justify-between pt-1">
                      <span className="text-[10px] px-1.5 py-0.5 rounded nx-card capitalize">
                        Sentiment: {ix.sentiment_label || "neutral"}
                      </span>
                      <button
                        type="button"
                        onClick={() => handleSmartReply(ix.content)}
                        className="text-[11px] text-[var(--accent)] hover:underline cursor-pointer"
                      >
                        Generate Smart Reply
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
