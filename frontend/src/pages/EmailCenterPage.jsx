import { useEffect, useState } from "react";
import { Mail, Send } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { apiRequest } from "../lib/api";

export default function EmailCenterPage() {
  const { workspaceVersion } = useAuth();
  const toast = useToast();
  const [templates, setTemplates] = useState([]);
  const [logs, setLogs] = useState([]);
  const [toEmail, setToEmail] = useState("");
  const [subject, setSubject] = useState("");
  const [bodyHtml, setBodyHtml] = useState("");

  async function load() {
    const [tRes, lRes] = await Promise.all([
      apiRequest("/email/templates"),
      apiRequest("/email/logs"),
    ]);
    setTemplates(tRes.templates || []);
    setLogs(lRes.logs || []);
  }

  useEffect(() => {
    load().catch((e) => toast.error(e.message));
  }, [workspaceVersion]);

  async function sendEmail(e) {
    e.preventDefault();
    try {
      await apiRequest("/email/send", {
        method: "POST",
        body: JSON.stringify({ to_email: toEmail, subject, body_html: bodyHtml }),
      });
      toast.success("Email sent / logged");
      setToEmail("");
      setSubject("");
      setBodyHtml("");
      load();
    } catch (err) {
      toast.error(err.message);
    }
  }

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-lg font-semibold tracking-tight flex items-center gap-2">
          <Mail className="w-5 h-5 text-[var(--accent)]" />
          Email &amp; Communication Center
        </h1>
        <p className="text-xs text-[var(--text-secondary)] mt-0.5">
          Send CRM outbound emails using reusable templates and inspect delivery logs
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <form onSubmit={sendEmail} className="lg:col-span-2 nx-card p-5 space-y-3">
          <div className="text-sm font-semibold">Compose Outbound Email</div>
          <div className="flex flex-wrap gap-2">
            {templates.map((t) => (
              <button
                type="button"
                key={t.id}
                onClick={() => {
                  setSubject(t.subject);
                  setBodyHtml(t.body_html);
                }}
                className="text-[11px] px-2.5 py-1 rounded-md nx-elevated hover:bg-[var(--bg-hover)] cursor-pointer"
              >
                Use: {t.name}
              </button>
            ))}
          </div>
          <input required type="email" placeholder="Recipient Email *" value={toEmail} onChange={(e) => setToEmail(e.target.value)} className="nx-input w-full" />
          <input required placeholder="Subject *" value={subject} onChange={(e) => setSubject(e.target.value)} className="nx-input w-full" />
          <textarea required rows={6} placeholder="Email HTML or message body..." value={bodyHtml} onChange={(e) => setBodyHtml(e.target.value)} className="nx-input w-full" />
          <div className="flex justify-end">
            <button type="submit" className="nx-btn-primary inline-flex items-center gap-1.5">
              <Send className="w-3.5 h-3.5" />
              Send Email
            </button>
          </div>
        </form>

        <div className="nx-card p-5 space-y-3">
          <div className="text-sm font-semibold">Sent Email Log ({logs.length})</div>
          <div className="space-y-2 max-h-96 overflow-y-auto">
            {logs.length === 0 && <div className="text-xs text-[var(--text-muted)]">No emails sent yet.</div>}
            {logs.map((l) => (
              <div key={l.id} className="nx-elevated p-3 rounded-lg text-xs space-y-1">
                <div className="flex justify-between">
                  <span className="font-medium truncate">{l.to_email}</span>
                  <span className="text-[10px] uppercase px-1.5 py-0.5 rounded nx-card">{l.status}</span>
                </div>
                <div className="text-[11px] text-[var(--text-secondary)] truncate">{l.subject}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
