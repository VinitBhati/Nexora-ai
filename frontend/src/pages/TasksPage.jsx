import { useEffect, useState } from "react";
import { CheckSquare, Plus, Trash2, X } from "lucide-react";
import AssignSelect from "../components/AssignSelect";
import { useAuth } from "../context/AuthContext";
import { useConfirm } from "../context/ConfirmContext";
import { useToast } from "../context/ToastContext";
import { apiRequest } from "../lib/api";
import { useTeam } from "../lib/useTeam";

const STATUSES = [
  { key: "todo", label: "To Do" },
  { key: "in_progress", label: "In Progress" },
  { key: "review", label: "Review" },
  { key: "done", label: "Done" },
];

export default function TasksPage() {
  const { workspaceVersion } = useAuth();
  const toast = useToast();
  const confirm = useConfirm();
  const { team, canAssign, assign } = useTeam();
  const [tasks, setTasks] = useState([]);
  const [showAdd, setShowAdd] = useState(false);
  const [form, setForm] = useState({ title: "", description: "", priority: "medium", due_date: "", assigned_to: null });

  async function load() {
    const res = await apiRequest("/tasks");
    setTasks(res.tasks || []);
  }

  useEffect(() => {
    load().catch((e) => toast.error(e.message));
  }, [workspaceVersion]);

  async function handleCreate(e) {
    e.preventDefault();
    try {
      await apiRequest("/tasks", { method: "POST", body: JSON.stringify(form) });
      toast.success("Task created");
      setShowAdd(false);
      setForm({ title: "", description: "", priority: "medium", due_date: "", assigned_to: null });
      load();
    } catch (err) {
      toast.error(err.message);
    }
  }

  async function updateStatus(id, status) {
    try {
      await apiRequest(`/tasks/${id}`, { method: "PATCH", body: JSON.stringify({ status }) });
      load();
    } catch (err) {
      toast.error(err.message);
    }
  }

  async function assignTask(task, userId) {
    if (await assign(`/tasks/${task.id}`, task.title, userId)) load().catch((e) => toast.error(e.message));
  }

  async function deleteTask(task) {
    if (!(await confirm({ title: `Delete the task "${task.title}"?` }))) return;
    try {
      await apiRequest(`/tasks/${task.id}`, { method: "DELETE" });
      toast.success("Task deleted");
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
            <CheckSquare className="w-5 h-5 text-[var(--accent)]" />
            Tasks &amp; Team Collaboration
          </h1>
          <p className="text-xs text-[var(--text-secondary)] mt-0.5">
            Track follow-ups, campaign deliverables, and team action items
          </p>
        </div>
        <button onClick={() => setShowAdd(true)} className="nx-btn-primary inline-flex items-center gap-1.5">
          <Plus className="w-3.5 h-3.5" />
          New Task
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {STATUSES.map((col) => {
          const items = tasks.filter((t) => t.status === col.key);
          return (
            <div key={col.key} className="nx-card p-3 space-y-3">
              <div className="flex items-center justify-between pb-2 border-b border-[var(--border-subtle)] text-xs font-semibold">
                <span>{col.label}</span>
                <span className="font-mono-num text-[var(--text-muted)]">{items.length}</span>
              </div>
              <div className="space-y-2.5">
                {items.map((t) => (
                  <div key={t.id} className="nx-elevated p-3 rounded-lg space-y-2 text-xs">
                    <div className="flex items-start justify-between gap-2">
                      <span className="font-medium">{t.title}</span>
                      <button onClick={() => deleteTask(t)} className="text-[var(--text-muted)] hover:text-rose-500 cursor-pointer">
                        <Trash2 className="w-3 h-3" />
                      </button>
                    </div>
                    {t.description && <p className="text-[11px] text-[var(--text-secondary)]">{t.description}</p>}
                    <div className="flex items-center justify-between text-[10px]">
                      <span className="uppercase px-1.5 py-0.5 rounded nx-card">{t.priority}</span>
                      <span className="text-[var(--text-muted)] font-mono-num">{t.due_date || "No due date"}</span>
                    </div>
                    <select
                      value={t.status}
                      onChange={(e) => updateStatus(t.id, e.target.value)}
                      className="nx-input w-full py-1 text-[11px]"
                    >
                      {STATUSES.map((s) => (
                        <option key={s.key} value={s.key}>
                          {s.label}
                        </option>
                      ))}
                    </select>
                    {canAssign && (
                      <AssignSelect
                        team={team}
                        permission="tasks.read"
                        value={t.assigned_to}
                        onChange={(userId) => assignTask(t, userId)}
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

      {showAdd && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <form onSubmit={handleCreate} className="nx-card w-full max-w-md p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold">Create Task</h2>
              <button type="button" onClick={() => setShowAdd(false)} className="cursor-pointer">
                <X className="w-4 h-4 text-[var(--text-muted)]" />
              </button>
            </div>
            <input required placeholder="Task Title *" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} className="nx-input w-full" />
            <textarea rows={2} placeholder="Description" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} className="nx-input w-full" />
            <div className="grid grid-cols-2 gap-2">
              <select value={form.priority} onChange={(e) => setForm({ ...form, priority: e.target.value })} className="nx-input w-full">
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
                <option value="urgent">Urgent</option>
              </select>
              <input type="date" value={form.due_date} onChange={(e) => setForm({ ...form, due_date: e.target.value })} className="nx-input w-full" />
            </div>
            {canAssign && (
              <AssignSelect
                team={team}
                permission="tasks.read"
                value={form.assigned_to}
                onChange={(userId) => setForm({ ...form, assigned_to: userId })}
                emptyLabel="Assign to me"
                className="w-full"
              />
            )}
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setShowAdd(false)} className="nx-btn-secondary">Cancel</button>
              <button type="submit" className="nx-btn-primary">Save Task</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
