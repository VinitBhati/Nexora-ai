import { useEffect, useState } from "react";
import { Megaphone, Plus, Trash2, X } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useConfirm } from "../context/ConfirmContext";
import { useToast } from "../context/ToastContext";
import { apiRequest } from "../lib/api";

export default function CampaignsPage() {
  const { workspaceVersion, can } = useAuth();
  const toast = useToast();
  const confirm = useConfirm();
  const [campaigns, setCampaigns] = useState([]);
  const [showAdd, setShowAdd] = useState(false);
  const [form, setForm] = useState({
    name: "",
    objective: "lead_generation",
    target_audience: "",
    budget: "1500",
    description: "",
  });

  async function load() {
    const res = await apiRequest("/campaigns");
    setCampaigns(res.campaigns || []);
  }

  useEffect(() => {
    load().catch((e) => toast.error(e.message));
  }, [workspaceVersion]);

  async function handleCreate(e) {
    e.preventDefault();
    try {
      await apiRequest("/campaigns", {
        method: "POST",
        body: JSON.stringify({ ...form, budget: Number(form.budget || 0) }),
      });
      toast.success("Campaign created");
      setShowAdd(false);
      setForm({ name: "", objective: "lead_generation", target_audience: "", budget: "1500", description: "" });
      load();
    } catch (err) {
      toast.error(err.message);
    }
  }

  async function handleDelete(campaign) {
    if (!(await confirm({ title: `Delete the campaign "${campaign.name}"?` }))) return;
    try {
      await apiRequest(`/campaigns/${campaign.id}`, { method: "DELETE" });
      toast.success("Campaign deleted");
      load();
    } catch (err) {
      toast.error(err.message);
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-lg font-semibold tracking-tight flex items-center gap-2">
            <Megaphone className="w-5 h-5 text-[var(--accent)]" />
            Campaign Management
          </h1>
          <p className="text-xs text-[var(--text-secondary)] mt-0.5">
            Connect social posts, CRM leads, budget, and pipeline ROI in one place
          </p>
        </div>
        <button onClick={() => setShowAdd(true)} className="nx-btn-primary inline-flex items-center gap-1.5">
          <Plus className="w-3.5 h-3.5" />
          New Campaign
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {campaigns.map((c) => (
          <div key={c.id} className="nx-card p-5 space-y-3">
            <div className="flex items-start justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-sm font-semibold">{c.name}</span>
                  <span className="text-[10px] uppercase px-2 py-0.5 rounded-full bg-[var(--accent-soft)] text-[var(--accent)]">
                    {c.status}
                  </span>
                </div>
                <p className="text-xs text-[var(--text-secondary)] mt-1">{c.description || "No description"}</p>
              </div>
              {can("campaigns.delete") && (
                <button onClick={() => handleDelete(c)} className="text-[var(--text-muted)] hover:text-rose-500 cursor-pointer">
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              )}
            </div>

            <div className="grid grid-cols-4 gap-2 pt-2 text-center">
              <div className="nx-elevated p-2.5 rounded-lg">
                <div className="text-sm font-semibold font-mono-num">${(c.budget || 0).toLocaleString()}</div>
                <div className="text-[10px] text-[var(--text-muted)]">Budget</div>
              </div>
              <div className="nx-elevated p-2.5 rounded-lg">
                <div className="text-sm font-semibold font-mono-num">{c.posts_count}</div>
                <div className="text-[10px] text-[var(--text-muted)]">Posts</div>
              </div>
              <div className="nx-elevated p-2.5 rounded-lg">
                <div className="text-sm font-semibold font-mono-num">{c.leads_count}</div>
                <div className="text-[10px] text-[var(--text-muted)]">Leads</div>
              </div>
              <div className="nx-elevated p-2.5 rounded-lg">
                <div className="text-sm font-semibold font-mono-num text-emerald-500">
                  ${(c.pipeline_value || 0).toLocaleString()}
                </div>
                <div className="text-[10px] text-[var(--text-muted)]">
                  Pipeline {c.roi_pct !== null ? `(${c.roi_pct}% ROI)` : ""}
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>

      {showAdd && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <form onSubmit={handleCreate} className="nx-card w-full max-w-md p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold">New Campaign</h2>
              <button type="button" onClick={() => setShowAdd(false)} className="cursor-pointer">
                <X className="w-4 h-4 text-[var(--text-muted)]" />
              </button>
            </div>
            <input required placeholder="Campaign Name *" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="nx-input w-full" />
            <div className="grid grid-cols-2 gap-2">
              <select value={form.objective} onChange={(e) => setForm({ ...form, objective: e.target.value })} className="nx-input w-full">
                <option value="lead_generation">Lead Generation</option>
                <option value="brand_awareness">Brand Awareness</option>
                <option value="product_launch">Product Launch</option>
              </select>
              <input type="number" placeholder="Budget ($)" value={form.budget} onChange={(e) => setForm({ ...form, budget: e.target.value })} className="nx-input w-full" />
            </div>
            <input placeholder="Target Audience" value={form.target_audience} onChange={(e) => setForm({ ...form, target_audience: e.target.value })} className="nx-input w-full" />
            <textarea rows={3} placeholder="Description" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} className="nx-input w-full" />
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setShowAdd(false)} className="nx-btn-secondary">Cancel</button>
              <button type="submit" className="nx-btn-primary">Create Campaign</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
