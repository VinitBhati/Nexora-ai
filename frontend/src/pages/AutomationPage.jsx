import { useEffect, useState } from "react";
import { Play, Plus, Power, Trash2, Workflow, X } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useConfirm } from "../context/ConfirmContext";
import { useToast } from "../context/ToastContext";
import { apiRequest } from "../lib/api";

export default function AutomationPage() {
  const { workspaceVersion } = useAuth();
  const toast = useToast();
  const confirm = useConfirm();
  const [workflows, setWorkflows] = useState([]);
  const [executions, setExecutions] = useState([]);
  const [showAdd, setShowAdd] = useState(false);
  const [form, setForm] = useState({
    name: "",
    trigger_type: "lead_created",
    min_lead_score: "70",
    task_title: "Follow up with {{contact_name}}",
  });

  async function load() {
    const res = await apiRequest("/automation/workflows");
    setWorkflows(res.workflows || []);
    setExecutions(res.executions || []);
  }

  useEffect(() => {
    load().catch((e) => toast.error(e.message));
  }, [workspaceVersion]);

  async function createWorkflow(e) {
    e.preventDefault();
    try {
      await apiRequest("/automation/workflows", {
        method: "POST",
        body: JSON.stringify({
          name: form.name,
          trigger_type: form.trigger_type,
          condition_config: { min_lead_score: Number(form.min_lead_score || 0) },
          actions_config: [
            { type: "create_task", title: form.task_title, priority: "high" },
            { type: "notify_team", title: form.name, message: "Triggered for {{contact_name}}" },
          ],
        }),
      });
      toast.success("Automation workflow created");
      setShowAdd(false);
      setForm({ name: "", trigger_type: "lead_created", min_lead_score: "70", task_title: "Follow up with {{contact_name}}" });
      load();
    } catch (err) {
      toast.error(err.message);
    }
  }

  async function toggle(id) {
    await apiRequest(`/automation/workflows/${id}/toggle`, { method: "PATCH" });
    load();
  }

  async function testRun(id) {
    try {
      await apiRequest(`/automation/workflows/${id}/test`, { method: "POST" });
      toast.success("Workflow test executed");
      load();
    } catch (err) {
      toast.error(err.message);
    }
  }

  async function remove(w) {
    const yes = await confirm({
      title: `Delete the workflow "${w.name}"?`,
      message: "Its run history will be deleted too. You cannot undo this.",
    });
    if (!yes) return;
    await apiRequest(`/automation/workflows/${w.id}`, { method: "DELETE" });
    toast.success("Workflow deleted");
    load();
  }

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-lg font-semibold tracking-tight flex items-center gap-2">
            <Workflow className="w-5 h-5 text-[var(--accent)]" />
            Marketing &amp; CRM Automation
          </h1>
          <p className="text-xs text-[var(--text-secondary)] mt-0.5">
            Build trigger → condition → action workflows with execution logs
          </p>
        </div>
        <button onClick={() => setShowAdd(true)} className="nx-btn-primary inline-flex items-center gap-1.5">
          <Plus className="w-3.5 h-3.5" />
          New Workflow
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <div className="lg:col-span-2 space-y-3">
          {workflows.map((w) => (
            <div key={w.id} className="nx-card p-4 space-y-3">
              <div className="flex items-start justify-between">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-semibold">{w.name}</span>
                    <span className={`text-[10px] px-2 py-0.5 rounded-full ${w.is_active ? "bg-emerald-500/15 text-emerald-500" : "nx-elevated text-[var(--text-muted)]"}`}>
                      {w.is_active ? "Active" : "Paused"}
                    </span>
                  </div>
                  <div className="text-xs text-[var(--text-secondary)] mt-1">
                    Trigger: <code className="font-mono-num">{w.trigger_type}</code> · Runs: {w.run_count}
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <button onClick={() => testRun(w.id)} className="nx-btn-secondary inline-flex items-center gap-1 py-1">
                    <Play className="w-3 h-3" />
                    Test
                  </button>
                  <button onClick={() => toggle(w.id)} className="p-1.5 rounded nx-elevated cursor-pointer" title="Toggle active">
                    <Power className="w-3.5 h-3.5" />
                  </button>
                  <button onClick={() => remove(w)} className="p-1.5 rounded text-rose-500 hover:bg-rose-500/10 cursor-pointer">
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
              <div className="flex flex-wrap gap-2 text-[11px]">
                {(w.actions_config || []).map((act, i) => (
                  <span key={i} className="px-2 py-1 rounded nx-elevated text-[var(--text-secondary)]">
                    Action: {act.type}
                  </span>
                ))}
              </div>
            </div>
          ))}
        </div>

        <div className="nx-card p-4 space-y-3">
          <div className="text-sm font-semibold">Execution Logs</div>
          <div className="space-y-2 max-h-96 overflow-y-auto">
            {executions.map((ex) => (
              <div key={ex.id} className="nx-elevated p-2.5 rounded-lg text-xs space-y-1">
                <div className="flex justify-between">
                  <span className="font-medium capitalize">{ex.status}</span>
                  <span className="text-[10px] text-[var(--text-muted)]">{new Date(ex.executed_at).toLocaleTimeString()}</span>
                </div>
                <div className="text-[11px] text-[var(--text-secondary)]">{ex.result_summary || ex.error_message}</div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {showAdd && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <form onSubmit={createWorkflow} className="nx-card w-full max-w-md p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold">Create Automation Workflow</h2>
              <button type="button" onClick={() => setShowAdd(false)} className="cursor-pointer"><X className="w-4 h-4" /></button>
            </div>
            <input required placeholder="Workflow Name *" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="nx-input w-full" />
            <select value={form.trigger_type} onChange={(e) => setForm({ ...form, trigger_type: e.target.value })} className="nx-input w-full">
              <option value="lead_created">Trigger: New Lead Created</option>
              <option value="ticket_created">Trigger: Support Ticket Created</option>
            </select>
            <input type="number" placeholder="Min Lead Score Condition" value={form.min_lead_score} onChange={(e) => setForm({ ...form, min_lead_score: e.target.value })} className="nx-input w-full" />
            <input placeholder="Auto-Create Task Title" value={form.task_title} onChange={(e) => setForm({ ...form, task_title: e.target.value })} className="nx-input w-full" />
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setShowAdd(false)} className="nx-btn-secondary">Cancel</button>
              <button type="submit" className="nx-btn-primary">Create Workflow</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
