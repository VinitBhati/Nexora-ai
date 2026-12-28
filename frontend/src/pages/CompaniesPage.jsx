import { useEffect, useState } from "react";
import { Building2, Globe, Plus, Trash2, X } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useConfirm } from "../context/ConfirmContext";
import { useToast } from "../context/ToastContext";
import { apiRequest } from "../lib/api";

export default function CompaniesPage() {
  const { workspaceVersion, can } = useAuth();
  const toast = useToast();
  const confirm = useConfirm();
  const [companies, setCompanies] = useState([]);
  const [showAdd, setShowAdd] = useState(false);
  const [form, setForm] = useState({ name: "", domain: "", industry: "", size: "11-50", website: "", notes: "" });

  async function load() {
    const res = await apiRequest("/crm/companies");
    setCompanies(res.companies || []);
  }

  useEffect(() => {
    load().catch((e) => toast.error(e.message));
  }, [workspaceVersion]);

  async function handleCreate(e) {
    e.preventDefault();
    try {
      await apiRequest("/crm/companies", { method: "POST", body: JSON.stringify(form) });
      toast.success("Company added");
      setShowAdd(false);
      setForm({ name: "", domain: "", industry: "", size: "11-50", website: "", notes: "" });
      load();
    } catch (err) {
      toast.error(err.message);
    }
  }

  async function handleDelete(company) {
    if (!(await confirm({ title: `Delete ${company.name}?` }))) return;
    try {
      await apiRequest(`/crm/companies/${company.id}`, { method: "DELETE" });
      toast.success("Company deleted");
      load();
    } catch (err) {
      toast.error(err.message);
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-lg font-semibold tracking-tight">Companies &amp; Organizations</h1>
          <p className="text-xs text-[var(--text-secondary)] mt-0.5">
            Track B2B accounts, industries, and linked contacts
          </p>
        </div>
        <button onClick={() => setShowAdd(true)} className="nx-btn-primary inline-flex items-center gap-1.5">
          <Plus className="w-3.5 h-3.5" />
          Add Company
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {companies.map((c) => (
          <div key={c.id} className="nx-card p-4 space-y-3">
            <div className="flex items-start justify-between">
              <div className="flex items-center gap-2.5">
                <div className="p-2 rounded-lg bg-[var(--accent-soft)] text-[var(--accent)]">
                  <Building2 className="w-4 h-4" />
                </div>
                <div>
                  <div className="text-sm font-semibold">{c.name}</div>
                  <div className="text-[11px] text-[var(--text-muted)]">{c.industry || "General"} · {c.size || "—"} employees</div>
                </div>
              </div>
              {can("companies.delete") && (
                <button onClick={() => handleDelete(c)} className="text-[var(--text-muted)] hover:text-rose-500 cursor-pointer">
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              )}
            </div>
            {c.website && (
              <div className="flex items-center gap-1.5 text-xs text-[var(--accent)]">
                <Globe className="w-3.5 h-3.5" />
                <span>{c.website}</span>
              </div>
            )}
            <div className="pt-2 border-t border-[var(--border-subtle)] flex items-center justify-between text-xs text-[var(--text-secondary)]">
              <span>{c.contacts_count} linked contact(s)</span>
              <span className="text-[var(--text-muted)]">{c.domain || ""}</span>
            </div>
          </div>
        ))}
      </div>

      {showAdd && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <form onSubmit={handleCreate} className="nx-card w-full max-w-md p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold">New Company</h2>
              <button type="button" onClick={() => setShowAdd(false)} className="cursor-pointer">
                <X className="w-4 h-4 text-[var(--text-muted)]" />
              </button>
            </div>
            <input required placeholder="Company Name *" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="nx-input w-full" />
            <div className="grid grid-cols-2 gap-2">
              <input placeholder="Industry" value={form.industry} onChange={(e) => setForm({ ...form, industry: e.target.value })} className="nx-input w-full" />
              <select value={form.size} onChange={(e) => setForm({ ...form, size: e.target.value })} className="nx-input w-full">
                <option value="1-10">1-10</option>
                <option value="11-50">11-50</option>
                <option value="51-200">51-200</option>
                <option value="200+">200+</option>
              </select>
            </div>
            <input placeholder="Website (https://...)" value={form.website} onChange={(e) => setForm({ ...form, website: e.target.value })} className="nx-input w-full" />
            <textarea placeholder="Notes" value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} className="nx-input w-full" rows={2} />
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setShowAdd(false)} className="nx-btn-secondary">Cancel</button>
              <button type="submit" className="nx-btn-primary">Save Company</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
