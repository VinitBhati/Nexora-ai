import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { BarChart3, Download, Save } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { apiRequest, getToken, getWorkspaceId } from "../lib/api";

export default function AnalyticsPage() {
  const { workspaceVersion, can } = useAuth();
  const toast = useToast();

  const [overview, setOverview] = useState(null);
  const [modules, setModules] = useState(null);
  const [reports, setReports] = useState([]);
  const [days, setDays] = useState(14);
  const [reportName, setReportName] = useState("");

  async function load() {
    const [ov, mod, rep] = await Promise.all([
      apiRequest(`/analytics/overview?days=${days}`),
      apiRequest("/analytics/modules"),
      apiRequest("/analytics/reports"),
    ]);
    setOverview(ov);
    setModules(mod);
    setReports(rep.reports || []);
  }

  useEffect(() => {
    load().catch((e) => toast.error(e.message));
  }, [days, workspaceVersion]);

  async function exportCSV() {
    const res = await fetch("/api/analytics/export", {
      headers: { Authorization: `Bearer ${getToken()}`, "X-Workspace-Id": getWorkspaceId() },
    });
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "nexora_analytics.csv";
    a.click();
    URL.revokeObjectURL(url);
  }

  async function saveReport(e) {
    e.preventDefault();
    if (!reportName.trim()) return;
    await apiRequest("/analytics/reports", {
      method: "POST",
      body: JSON.stringify({ name: reportName, module: "overview", config: { days } }),
    });
    toast.success("Report configuration saved");
    setReportName("");
    load();
  }

  if (!overview || !modules) {
    return <div className="text-xs text-[var(--text-muted)]">Loading analytics...</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-lg font-semibold tracking-tight flex items-center gap-2">
            <BarChart3 className="w-5 h-5 text-[var(--accent)]" />
            Advanced Analytics &amp; Reporting
          </h1>
          <p className="text-xs text-[var(--text-secondary)] mt-0.5">
            Cross-module metrics across Social, CRM, Campaigns, Support, Tasks, and Automation
          </p>
        </div>

        <div className="flex items-center gap-2">
          <select value={days} onChange={(e) => setDays(Number(e.target.value))} className="nx-input">
            <option value={7}>Last 7 days</option>
            <option value={14}>Last 14 days</option>
            <option value={30}>Last 30 days</option>
          </select>
          <button onClick={exportCSV} className="nx-btn-secondary inline-flex items-center gap-1.5">
            <Download className="w-3.5 h-3.5" />
            Export CSV
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="nx-card p-5">
          <h2 className="text-sm font-semibold mb-3">Conversion Funnel</h2>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={overview.funnel}>
                <CartesianGrid stroke="var(--chart-grid)" strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="stage" stroke="var(--chart-axis)" tick={{ fontSize: 11 }} />
                <YAxis stroke="var(--chart-axis)" tick={{ fontSize: 11 }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "var(--tooltip-bg)",
                    borderColor: "var(--tooltip-border)",
                    fontSize: "12px",
                  }}
                />
                <Bar dataKey="count" fill="#6366F1" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="nx-card p-5 space-y-4">
          <h2 className="text-sm font-semibold">Operations &amp; Support Summary</h2>
          <div className="grid grid-cols-3 gap-3 text-center">
            <div className="nx-elevated p-3 rounded-lg">
              <div className="text-lg font-semibold font-mono-num">{modules.support.open}</div>
              <div className="text-[11px] text-[var(--text-muted)]">Open Tickets</div>
            </div>
            <div className="nx-elevated p-3 rounded-lg">
              <div className="text-lg font-semibold font-mono-num">{modules.tasks.done}/{modules.tasks.total}</div>
              <div className="text-[11px] text-[var(--text-muted)]">Tasks Done</div>
            </div>
            <div className="nx-elevated p-3 rounded-lg">
              <div className="text-lg font-semibold font-mono-num">{modules.automation.total_runs}</div>
              <div className="text-[11px] text-[var(--text-muted)]">Automation Runs</div>
            </div>
          </div>

{can("reports.write") && (
            <form onSubmit={saveReport} className="flex gap-2 pt-2 border-t border-[var(--border-subtle)]">
              <input
                value={reportName}
                onChange={(e) => setReportName(e.target.value)}
                placeholder="Save current view as report..."
                className="nx-input flex-1"
              />
              <button type="submit" className="nx-btn-primary inline-flex items-center gap-1.5">
                <Save className="w-3.5 h-3.5" />
                Save
              </button>
            </form>
)}

          {reports.length > 0 && (
            <div className="flex flex-wrap gap-1.5">
              {reports.map((r) => (
                <span key={r.id} className="text-[11px] px-2 py-1 rounded nx-elevated">
                  {r.name}
                </span>
              ))}
            </div>
          )}
        </div>
      </div>

      <div className="nx-card p-5">
        <h2 className="text-sm font-semibold mb-3">Campaign Performance &amp; Attribution</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[var(--border-subtle)] text-[var(--text-muted)]">
              <tr>
                <th className="py-2 px-3">Campaign</th>
                <th className="py-2 px-3">Status</th>
                <th className="py-2 px-3">Budget</th>
                <th className="py-2 px-3">Leads</th>
                <th className="py-2 px-3">Pipeline</th>
                <th className="py-2 px-3">ROI</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-subtle)]">
              {modules.campaigns.map((c) => (
                <tr key={c.id}>
                  <td className="py-2.5 px-3 font-medium">{c.name}</td>
                  <td className="py-2.5 px-3 capitalize">{c.status}</td>
                  <td className="py-2.5 px-3 font-mono-num">${c.budget.toLocaleString()}</td>
                  <td className="py-2.5 px-3 font-mono-num">{c.leads}</td>
                  <td className="py-2.5 px-3 font-mono-num text-emerald-500">${c.pipeline_value.toLocaleString()}</td>
                  <td className="py-2.5 px-3 font-mono-num">{c.roi_pct !== null ? `${c.roi_pct}%` : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
