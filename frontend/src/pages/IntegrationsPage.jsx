import { useEffect, useState } from "react";
import { CheckCircle2, Link2, Plug, Trash2 } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useConfirm } from "../context/ConfirmContext";
import { useToast } from "../context/ToastContext";
import { apiRequest } from "../lib/api";

const CATALOG = [
  { key: "linkedin", name: "LinkedIn Pages", category: "Social Media", desc: "Publish posts and sync comment/DM signals." },
  { key: "instagram", name: "Instagram Business", category: "Social Media", desc: "Schedule reels/posts and capture DM leads." },
  { key: "facebook", name: "Facebook Pages", category: "Social Media", desc: "Page publishing and Messenger inbox sync." },
  { key: "x", name: "X (Twitter)", category: "Social Media", desc: "Post updates and monitor brand mentions." },
];

export default function IntegrationsPage() {
  const { workspaceVersion } = useAuth();
  const toast = useToast();
  const confirm = useConfirm();
  const [accounts, setAccounts] = useState([]);

  async function load() {
    const res = await apiRequest("/social/accounts");
    setAccounts(res.accounts || []);
  }

  useEffect(() => {
    load().catch((e) => toast.error(e.message));
  }, [workspaceVersion]);

  async function connectDemo(platform) {
    try {
      await apiRequest("/social/accounts/connect-demo", {
        method: "POST",
        body: JSON.stringify({ platform }),
      });
      toast.success(`Connected ${platform} (Demo Adapter)`);
      load();
    } catch (err) {
      toast.error(err.message);
    }
  }

  async function disconnect(acc) {
    const yes = await confirm({
      title: `Disconnect ${acc.account_handle || acc.platform}?`,
      message: "You can connect it again later.",
      action: "Disconnect",
    });
    if (!yes) return;
    try {
      await apiRequest(`/social/accounts/${acc.id}`, { method: "DELETE" });
      toast.success("Account disconnected");
      load();
    } catch (err) {
      toast.error(err.message);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-lg font-semibold tracking-tight flex items-center gap-2">
          <Link2 className="w-5 h-5 text-[var(--accent)]" />
          Integrations Marketplace
        </h1>
        <p className="text-xs text-[var(--text-secondary)] mt-0.5">
          Connect social channels, email SMTP, and AI providers. Demo adapters are clearly labeled.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {CATALOG.map((item) => {
          const connected = accounts.filter((a) => a.platform === item.key && a.status === "connected");
          return (
            <div key={item.key} className="nx-card p-5 space-y-3">
              <div className="flex items-start justify-between">
                <div>
                  <div className="text-sm font-semibold">{item.name}</div>
                  <div className="text-[11px] text-[var(--text-muted)]">{item.category}</div>
                </div>
                {connected.length > 0 ? (
                  <span className="inline-flex items-center gap-1 text-[11px] px-2 py-0.5 rounded-full bg-emerald-500/15 text-emerald-500">
                    <CheckCircle2 className="w-3 h-3" />
                    Connected ({connected.length})
                  </span>
                ) : (
                  <span className="text-[11px] px-2 py-0.5 rounded-full nx-elevated text-[var(--text-muted)]">
                    Not connected
                  </span>
                )}
              </div>
              <p className="text-xs text-[var(--text-secondary)]">{item.desc}</p>

              {connected.length > 0 && (
                <div className="space-y-1.5">
                  {connected.map((acc) => (
                    <div key={acc.id} className="flex items-center justify-between px-3 py-1.5 rounded-lg nx-elevated text-xs">
                      <span>
                        {acc.account_handle}{" "}
                        {acc.is_mock && <span className="text-[10px] text-amber-500">(Demo Mode)</span>}
                      </span>
                      <button onClick={() => disconnect(acc)} className="text-rose-500 hover:opacity-80 cursor-pointer">
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  ))}
                </div>
              )}

              <div className="pt-1 flex justify-end">
                <button onClick={() => connectDemo(item.key)} className="nx-btn-secondary inline-flex items-center gap-1.5">
                  <Plug className="w-3.5 h-3.5" />
                  Connect Demo Account
                </button>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
