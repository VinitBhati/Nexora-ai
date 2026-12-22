import { useEffect, useState } from "react";
import { FileText, Plus, Send, X } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { apiRequest } from "../lib/api";

export default function FormsPage() {
  const { workspaceVersion } = useAuth();
  const toast = useToast();
  const [forms, setForms] = useState([]);
  const [showAdd, setShowAdd] = useState(false);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [testForm, setTestForm] = useState(null);
  const [subData, setSubData] = useState({ full_name: "", email: "", company: "" });

  async function load() {
    const res = await apiRequest("/forms");
    setForms(res.forms || []);
  }

  useEffect(() => {
    load().catch((e) => toast.error(e.message));
  }, [workspaceVersion]);

  async function createForm(e) {
    e.preventDefault();
    try {
      await apiRequest("/forms", { method: "POST", body: JSON.stringify({ name, description }) });
      toast.success("Lead capture form created");
      setShowAdd(false);
      setName("");
      setDescription("");
      load();
    } catch (err) {
      toast.error(err.message);
    }
  }

  async function submitTest(e) {
    e.preventDefault();
    if (!testForm) return;
    try {
      await apiRequest(`/forms/public/${testForm.slug}/submit`, {
        method: "POST",
        body: JSON.stringify(subData),
      });
      toast.success("Form submitted! Contact & Lead created in CRM.");
      setTestForm(null);
      setSubData({ full_name: "", email: "", company: "" });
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
            <FileText className="w-5 h-5 text-[var(--accent)]" />
            Forms &amp; Lead Capture
          </h1>
          <p className="text-xs text-[var(--text-secondary)] mt-0.5">
            Embeddable lead forms that automatically create CRM contacts, deals, and trigger automations
          </p>
        </div>
        <button onClick={() => setShowAdd(true)} className="nx-btn-primary inline-flex items-center gap-1.5">
          <Plus className="w-3.5 h-3.5" />
          New Form
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {forms.map((f) => (
          <div key={f.id} className="nx-card p-5 space-y-3">
            <div className="flex items-start justify-between">
              <div>
                <div className="text-sm font-semibold">{f.name}</div>
                <div className="text-[11px] text-[var(--text-muted)] font-mono-num mt-0.5">
                  Endpoint: /api/forms/public/{f.slug}/submit
                </div>
              </div>
              <span className="text-xs font-mono-num px-2 py-0.5 rounded bg-[var(--accent-soft)] text-[var(--accent)]">
                {f.submission_count} submissions
              </span>
            </div>
            <p className="text-xs text-[var(--text-secondary)]">{f.description || "Lead capture form"}</p>
            <div className="flex justify-end">
              <button onClick={() => setTestForm(f)} className="nx-btn-secondary inline-flex items-center gap-1.5">
                <Send className="w-3.5 h-3.5" />
                Test Submission
              </button>
            </div>
          </div>
        ))}
      </div>

      {showAdd && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <form onSubmit={createForm} className="nx-card w-full max-w-md p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold">Create Lead Form</h2>
              <button type="button" onClick={() => setShowAdd(false)} className="cursor-pointer"><X className="w-4 h-4" /></button>
            </div>
            <input required placeholder="Form Name *" value={name} onChange={(e) => setName(e.target.value)} className="nx-input w-full" />
            <textarea rows={2} placeholder="Description" value={description} onChange={(e) => setDescription(e.target.value)} className="nx-input w-full" />
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setShowAdd(false)} className="nx-btn-secondary">Cancel</button>
              <button type="submit" className="nx-btn-primary">Create Form</button>
            </div>
          </form>
        </div>
      )}

      {testForm && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <form onSubmit={submitTest} className="nx-card w-full max-w-md p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold">Test: {testForm.name}</h2>
              <button type="button" onClick={() => setTestForm(null)} className="cursor-pointer"><X className="w-4 h-4" /></button>
            </div>
            <input required placeholder="Full Name *" value={subData.full_name} onChange={(e) => setSubData({ ...subData, full_name: e.target.value })} className="nx-input w-full" />
            <input required type="email" placeholder="Work Email *" value={subData.email} onChange={(e) => setSubData({ ...subData, email: e.target.value })} className="nx-input w-full" />
            <input placeholder="Company" value={subData.company} onChange={(e) => setSubData({ ...subData, company: e.target.value })} className="nx-input w-full" />
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setTestForm(null)} className="nx-btn-secondary">Cancel</button>
              <button type="submit" className="nx-btn-primary">Submit Lead</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
