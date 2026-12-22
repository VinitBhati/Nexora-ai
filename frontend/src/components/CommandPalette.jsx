import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Search, ArrowRight, Plus, X } from "lucide-react";
import { apiRequest } from "../lib/api";

const QUICK_ROUTES = [
  { label: "Command Center (Overview)", path: "/dashboard" },
  { label: "Nexora AI Brain", path: "/ai-brain" },
  { label: "Content Studio", path: "/studio" },
  { label: "Unified Social Inbox", path: "/marketing/inbox" },
  { label: "Contacts & Customer 360", path: "/crm/contacts" },
  { label: "Sales Pipeline", path: "/crm/pipeline" },
  { label: "Campaigns", path: "/marketing/campaigns" },
  { label: "Support Tickets", path: "/operations/tickets" },
  { label: "Tasks & Collaboration", path: "/operations/tasks" },
  { label: "Automation Workflows", path: "/operations/automation" },
];

export default function CommandPalette({ open, onClose }) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    if (!open) {
      setQuery("");
      setResults([]);
      return;
    }
    if (!query.trim()) {
      setResults([]);
      return;
    }
    const timer = setTimeout(async () => {
      setLoading(true);
      try {
        const data = await apiRequest(`/search?q=${encodeURIComponent(query.trim())}`);
        setResults(data.results || []);
      } catch {
        setResults([]);
      } finally {
        setLoading(false);
      }
    }, 180);
    return () => clearTimeout(timer);
  }, [query, open]);

  if (!open) return null;

  const filteredRoutes = QUICK_ROUTES.filter((r) =>
    r.label.toLowerCase().includes(query.toLowerCase())
  );

  function go(path) {
    navigate(path);
    onClose();
  }

  return (
    <div
      className="fixed inset-0 z-50 bg-black/50 backdrop-blur-xs flex items-start justify-center pt-20 px-4"
      onClick={onClose}
    >
      <div
        className="nx-card w-full max-w-xl shadow-2xl overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center gap-2.5 px-4 py-3 border-b border-[var(--border-subtle)]">
          <Search className="w-4 h-4 text-[var(--text-muted)]" />
          <input
            autoFocus
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search contacts, leads, posts, campaigns, tickets, or jump to module..."
            className="flex-1 bg-transparent text-sm text-[var(--text-primary)] placeholder:text-[var(--text-muted)] focus:outline-none"
          />
          <button
            onClick={onClose}
            className="p-1 rounded text-[var(--text-muted)] hover:text-[var(--text-primary)] cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="max-h-80 overflow-y-auto p-2 space-y-3">
          {loading && (
            <div className="px-3 py-2 text-xs text-[var(--text-muted)]">Searching workspace...</div>
          )}

          {results.length > 0 && (
            <div>
              <div className="px-3 py-1 text-[10px] font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                Workspace Records
              </div>
              {results.map((r) => (
                <button
                  key={`${r.type}-${r.id}`}
                  onClick={() => go(r.link)}
                  className="w-full flex items-center justify-between px-3 py-2 rounded-lg text-left hover:bg-[var(--bg-elevated)] cursor-pointer"
                >
                  <div>
                    <div className="text-xs font-medium text-[var(--text-primary)]">{r.title}</div>
                    <div className="text-[11px] text-[var(--text-muted)]">{r.subtitle}</div>
                  </div>
                  <span className="text-[10px] uppercase px-1.5 py-0.5 rounded bg-[var(--accent-soft)] text-[var(--accent)]">
                    {r.type}
                  </span>
                </button>
              ))}
            </div>
          )}

          <div>
            <div className="px-3 py-1 text-[10px] font-semibold uppercase tracking-wider text-[var(--text-muted)]">
              Quick Navigation
            </div>
            {filteredRoutes.slice(0, 6).map((rt) => (
              <button
                key={rt.path}
                onClick={() => go(rt.path)}
                className="w-full flex items-center justify-between px-3 py-2 rounded-lg text-xs text-[var(--text-primary)] hover:bg-[var(--bg-elevated)] cursor-pointer"
              >
                <span>{rt.label}</span>
                <ArrowRight className="w-3.5 h-3.5 text-[var(--text-muted)]" />
              </button>
            ))}
          </div>

          <div className="border-t border-[var(--border-subtle)] pt-2 flex flex-wrap gap-1.5 px-2 pb-1">
            {[
              { label: "New Post", path: "/studio" },
              { label: "New Contact", path: "/crm/contacts" },
              { label: "New Task", path: "/operations/tasks" },
              { label: "New Ticket", path: "/operations/tickets" },
            ].map((qa) => (
              <button
                key={qa.label}
                onClick={() => go(qa.path)}
                className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md text-[11px] nx-elevated hover:bg-[var(--bg-hover)] text-[var(--text-secondary)] cursor-pointer"
              >
                <Plus className="w-3 h-3" />
                {qa.label}
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
