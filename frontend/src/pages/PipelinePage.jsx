import { useEffect, useState } from "react";
import { Plus, Trash2, X } from "lucide-react";
import AssignSelect from "../components/AssignSelect";
import { useAuth } from "../context/AuthContext";
import { useConfirm } from "../context/ConfirmContext";
import { useToast } from "../context/ToastContext";
import { apiRequest } from "../lib/api";
import { useTeam } from "../lib/useTeam";

export default function PipelinePage() {
  const { workspaceVersion, can } = useAuth();
  const toast = useToast();
  const confirm = useConfirm();
  const { team, canAssign, assign } = useTeam();

  const [stages, setStages] = useState([]);
  const [leads, setLeads] = useState([]);
  const [contacts, setContacts] = useState([]);
  const [campaigns, setCampaigns] = useState([]);

  const [showAddLead, setShowAddLead] = useState(false);
  const [leadForm, setLeadForm] = useState({
    title: "",
    contact_id: "",
    stage_id: "",
    campaign_id: "",
    estimated_value: "2500",
    probability: "40",
  });

  async function load() {
    const [pData, cData, campData] = await Promise.all([
      apiRequest("/crm/pipeline"),
      apiRequest("/crm/contacts"),
      can("campaigns.read") ? apiRequest("/campaigns").catch(() => ({ campaigns: [] })) : { campaigns: [] },
    ]);
    setStages(pData.stages || []);
    setLeads(pData.leads || []);
    setContacts(cData.contacts || []);
    setCampaigns(campData.campaigns || []);
    if (pData.stages?.length && !leadForm.stage_id) {
      setLeadForm((f) => ({ ...f, stage_id: String(pData.stages[0].id) }));
    }
    if (cData.contacts?.length && !leadForm.contact_id) {
      setLeadForm((f) => ({ ...f, contact_id: String(cData.contacts[0].id) }));
    }
  }

  useEffect(() => {
    load().catch((e) => toast.error(e.message));
  }, [workspaceVersion]);

  async function handleCreateLead(e) {
    e.preventDefault();
    try {
      await apiRequest("/crm/leads", {
        method: "POST",
        body: JSON.stringify({
          ...leadForm,
          estimated_value: Number(leadForm.estimated_value || 0),
          probability: Number(leadForm.probability || 25),
          campaign_id: leadForm.campaign_id ? Number(leadForm.campaign_id) : null,
        }),
      });
      toast.success("Deal added to pipeline");
      setShowAddLead(false);
      setLeadForm((f) => ({ ...f, title: "" }));
      load();
    } catch (err) {
      toast.error(err.message);
    }
  }

  async function moveStage(leadId, stageId) {
    try {
      await apiRequest(`/crm/leads/${leadId}/stage`, {
        method: "PATCH",
        body: JSON.stringify({ stage_id: Number(stageId) }),
      });
      load();
    } catch (err) {
      toast.error(err.message);
    }
  }

  async function assignLead(lead, userId) {
    if (await assign(`/crm/leads/${lead.id}`, lead.title, userId)) load().catch((e) => toast.error(e.message));
  }

  async function deleteLead(lead) {
    if (!(await confirm({ title: `Delete the deal "${lead.title}"?` }))) return;
    try {
      await apiRequest(`/crm/leads/${lead.id}`, { method: "DELETE" });
      toast.success("Deal removed");
      load();
    } catch (err) {
      toast.error(err.message);
    }
  }

  const totalOpen = leads.filter((l) => l.status === "open").reduce((s, l) => s + (l.estimated_value || 0), 0);
  const weightedForecast = leads
    .filter((l) => l.status === "open")
    .reduce((s, l) => s + (l.estimated_value || 0) * ((l.probability || 25) / 100), 0);

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-lg font-semibold tracking-tight">Sales Pipeline &amp; Forecasting</h1>
          <p className="text-xs text-[var(--text-secondary)] mt-0.5">
            Open Pipeline: <strong className="font-mono-num">${totalOpen.toLocaleString()}</strong> ·
            Weighted Forecast: <strong className="font-mono-num text-emerald-500">${Math.round(weightedForecast).toLocaleString()}</strong>
          </p>
        </div>
        <button onClick={() => setShowAddLead(true)} className="nx-btn-primary inline-flex items-center gap-1.5">
          <Plus className="w-3.5 h-3.5" />
          New Deal
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-5 gap-3 overflow-x-auto">
        {stages.map((st) => {
          const stageLeads = leads.filter((l) => l.stage_id === st.id);
          const stageSum = stageLeads.reduce((s, l) => s + (l.estimated_value || 0), 0);
          return (
            <div key={st.id} className="nx-card p-3 space-y-3 min-w-[220px]">
              <div className="flex items-center justify-between pb-2 border-b border-[var(--border-subtle)]">
                <div className="flex items-center gap-2">
                  <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: st.color }} />
                  <span className="text-xs font-semibold">{st.name}</span>
                </div>
                <span className="text-[11px] font-mono-num text-[var(--text-muted)]">
                  {stageLeads.length} · ${stageSum.toLocaleString()}
                </span>
              </div>

              <div className="space-y-2.5">
                {stageLeads.map((l) => (
                  <div key={l.id} className="nx-elevated p-3 rounded-lg space-y-2">
                    <div className="flex items-start justify-between gap-2">
                      <div className="text-xs font-medium leading-snug">{l.title}</div>
                      {can("leads.delete") && (
                        <button
                          onClick={() => deleteLead(l)}
                          className="text-[var(--text-muted)] hover:text-rose-500 cursor-pointer shrink-0"
                        >
                          <Trash2 className="w-3 h-3" />
                        </button>
                      )}
                    </div>
                    <div className="text-[11px] text-[var(--text-secondary)]">
                      {l.contact?.full_name} {l.contact?.company ? `· ${l.contact.company}` : ""}
                    </div>
                    <div className="flex items-center justify-between text-[11px]">
                      <span className="font-mono-num font-semibold text-emerald-500">
                        ${(l.estimated_value || 0).toLocaleString()}
                      </span>
                      <span className="text-[var(--text-muted)]">{l.probability || 25}% prob</span>
                    </div>
                    {l.campaign_name && (
                      <div className="text-[10px] px-1.5 py-0.5 rounded bg-[var(--accent-soft)] text-[var(--accent)] w-fit">
                        {l.campaign_name}
                      </div>
                    )}
                    <select
                      value={l.stage_id}
                      onChange={(e) => moveStage(l.id, e.target.value)}
                      className="nx-input w-full py-1 text-[11px]"
                    >
                      {stages.map((opt) => (
                        <option key={opt.id} value={opt.id}>
                          Move to: {opt.name}
                        </option>
                      ))}
                    </select>
                    {canAssign && (
                      <AssignSelect
                        team={team}
                        permission="leads.read"
                        value={l.assigned_to}
                        onChange={(userId) => assignLead(l, userId)}
                        className="w-full py-1 text-[11px]"
                      />
                    )}
                  </div>
                ))}
              </div>
            </div>
          );
        })}
      </div>

      {showAddLead && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <form onSubmit={handleCreateLead} className="nx-card w-full max-w-md p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold">New Deal / Opportunity</h2>
              <button type="button" onClick={() => setShowAddLead(false)} className="cursor-pointer">
                <X className="w-4 h-4 text-[var(--text-muted)]" />
              </button>
            </div>
            <input
              required
              placeholder="Deal Title *"
              value={leadForm.title}
              onChange={(e) => setLeadForm({ ...leadForm, title: e.target.value })}
              className="nx-input w-full"
            />
            <select
              required
              value={leadForm.contact_id}
              onChange={(e) => setLeadForm({ ...leadForm, contact_id: e.target.value })}
              className="nx-input w-full"
            >
              <option value="">Select Contact *</option>
              {contacts.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.full_name} ({c.company || "Direct"})
                </option>
              ))}
            </select>
            <div className="grid grid-cols-2 gap-2">
              <select
                value={leadForm.stage_id}
                onChange={(e) => setLeadForm({ ...leadForm, stage_id: e.target.value })}
                className="nx-input w-full"
              >
                {stages.map((st) => (
                  <option key={st.id} value={st.id}>
                    {st.name}
                  </option>
                ))}
              </select>
              <select
                value={leadForm.campaign_id}
                onChange={(e) => setLeadForm({ ...leadForm, campaign_id: e.target.value })}
                className="nx-input w-full"
              >
                <option value="">No Campaign</option>
                {campaigns.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </select>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <input
                type="number"
                placeholder="Value ($)"
                value={leadForm.estimated_value}
                onChange={(e) => setLeadForm({ ...leadForm, estimated_value: e.target.value })}
                className="nx-input w-full"
              />
              <input
                type="number"
                min={0}
                max={100}
                placeholder="Probability (%)"
                value={leadForm.probability}
                onChange={(e) => setLeadForm({ ...leadForm, probability: e.target.value })}
                className="nx-input w-full"
              />
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setShowAddLead(false)} className="nx-btn-secondary">
                Cancel
              </button>
              <button type="submit" className="nx-btn-primary">
                Create Deal
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
