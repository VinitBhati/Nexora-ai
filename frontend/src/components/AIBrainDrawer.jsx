import { useState } from "react";
import { Bot, Check, Send, Sparkles, X } from "lucide-react";
import { apiRequest } from "../lib/api";
import { useToast } from "../context/ToastContext";

const SUGGESTED_PROMPTS = [
  "Give me an executive business summary",
  "Which leads should I contact today?",
  "Which campaign performed best?",
  "What are customers complaining about?",
  "Create a follow-up task for my top lead",
];

export default function AIBrainDrawer({ open, onClose }) {
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      text: "Hi! I'm **Nexora AI Brain**. Ask me anything about your workspace leads, campaigns, social engagement, tickets, or tasks.",
      sources: [],
    },
  ]);
  const [loading, setLoading] = useState(false);
  const toast = useToast();

  if (!open) return null;

  async function ask(qText) {
    const q = (qText ?? question).trim();
    if (!q || loading) return;
    setMessages((prev) => [...prev, { role: "user", text: q }]);
    setQuestion("");
    setLoading(true);
    try {
      const res = await apiRequest("/ai/brain/chat", {
        method: "POST",
        body: JSON.stringify({ question: q }),
      });
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: res.answer,
          data_period: res.data_period,
          sources: res.sources || [],
          proposed_action: res.proposed_action || null,
          model: res.model,
        },
      ]);
    } catch (err) {
      toast.error(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function executeAction(action, idx) {
    try {
      const res = await apiRequest("/ai/brain/execute", {
        method: "POST",
        body: JSON.stringify(action),
      });
      toast.success(res.message);
      setMessages((prev) =>
        prev.map((m, i) => (i === idx ? { ...m, actionExecuted: true } : m))
      );
    } catch (err) {
      toast.error(err.message);
    }
  }

  return (
    <div className="fixed inset-y-0 right-0 z-50 w-full max-w-md nx-card rounded-none border-l border-[var(--border-subtle)] shadow-2xl flex flex-col">
      <div className="h-14 px-4 border-b border-[var(--border-subtle)] flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className="w-7 h-7 rounded-lg bg-[var(--accent-soft)] text-[var(--accent)] flex items-center justify-center">
            <Bot className="w-4 h-4" />
          </span>
          <div>
            <div className="text-xs font-semibold">Nexora AI Brain</div>
            <div className="text-[10px] text-[var(--text-muted)]">Workspace-grounded business intelligence</div>
          </div>
        </div>
        <button
          onClick={onClose}
          className="p-1.5 rounded-md text-[var(--text-muted)] hover:text-[var(--text-primary)] cursor-pointer"
        >
          <X className="w-4 h-4" />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-3">
        {messages.map((m, idx) => (
          <div
            key={idx}
            className={`p-3 rounded-xl text-xs leading-relaxed whitespace-pre-wrap ${
              m.role === "user"
                ? "ml-8 bg-[var(--accent)] text-white"
                : "mr-4 nx-elevated text-[var(--text-primary)]"
            }`}
          >
            <div>{m.text}</div>
            {m.data_period && (
              <div className="mt-2 pt-2 border-t border-[var(--border-subtle)] text-[10px] text-[var(--text-muted)]">
                Period: {m.data_period} · Sources: {(m.sources || []).join(", ")}
              </div>
            )}
            {m.proposed_action && !m.actionExecuted && (
              <div className="mt-2 pt-2 border-t border-[var(--border-subtle)]">
                <button
                  onClick={() => executeAction(m.proposed_action, idx)}
                  className="nx-btn-primary inline-flex items-center gap-1.5 text-[11px]"
                >
                  <Check className="w-3 h-3" />
                  Confirm: {m.proposed_action.label}
                </button>
              </div>
            )}
            {m.actionExecuted && (
              <div className="mt-2 text-[11px] text-emerald-500 font-medium">
                ✓ Action executed
              </div>
            )}
          </div>
        ))}
        {loading && (
          <div className="mr-4 nx-elevated p-3 rounded-xl text-xs text-[var(--text-muted)] flex items-center gap-2">
            <Sparkles className="w-3.5 h-3.5 animate-pulse text-[var(--accent)]" />
            Analyzing workspace data...
          </div>
        )}
      </div>

      <div className="px-4 py-2 border-t border-[var(--border-subtle)] flex flex-wrap gap-1.5">
        {SUGGESTED_PROMPTS.slice(0, 3).map((sp) => (
          <button
            key={sp}
            onClick={() => ask(sp)}
            className="text-[11px] px-2 py-1 rounded-md nx-elevated hover:bg-[var(--bg-hover)] text-[var(--text-secondary)] cursor-pointer"
          >
            {sp}
          </button>
        ))}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          ask();
        }}
        className="p-3 border-t border-[var(--border-subtle)] flex gap-2"
      >
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask Nexora AI Brain..."
          className="nx-input flex-1"
        />
        <button type="submit" disabled={loading} className="nx-btn-primary inline-flex items-center gap-1">
          <Send className="w-3.5 h-3.5" />
        </button>
      </form>
    </div>
  );
}
