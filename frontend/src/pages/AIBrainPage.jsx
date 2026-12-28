import { useState } from "react";
import { Bot, Check, Send, Sparkles } from "lucide-react";
import BoldText from "../components/BoldText";
import { apiRequest } from "../lib/api";
import { useToast } from "../context/ToastContext";

const QUESTIONS = [
  "Give me an executive business summary",
  "Which campaign performed best this month?",
  "Which leads should I contact today?",
  "What are customers complaining about?",
  "Create a follow-up task for my top lead",
];

export default function AIBrainPage() {
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      text: "Welcome to **Nexora AI Brain**. I query your authorized workspace data across CRM, Campaigns, Social Analytics, Support Tickets, and Tasks to give grounded answers and propose safe actions.",
      sources: [],
    },
  ]);
  const [loading, setLoading] = useState(false);
  const toast = useToast();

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
    <div className="space-y-4">
      <div>
        <h1 className="text-lg font-semibold tracking-tight flex items-center gap-2">
          <Bot className="w-5 h-5 text-[var(--accent)]" />
          Nexora AI Brain
        </h1>
        <p className="text-xs text-[var(--text-secondary)] mt-0.5">
          Natural-language business analytics, lead prioritization, and confirmation-gated actions
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
        <div className="lg:col-span-3 nx-card flex flex-col h-[70vh]">
          <div className="flex-1 overflow-y-auto p-5 space-y-4">
            {messages.map((m, idx) => (
              <div
                key={idx}
                className={`p-3.5 rounded-xl text-xs leading-relaxed whitespace-pre-wrap ${
                  m.role === "user"
                    ? "ml-16 bg-[var(--accent)] text-white"
                    : "mr-10 nx-elevated text-[var(--text-primary)]"
                }`}
              >
                <div>{m.role === "user" ? m.text : <BoldText text={m.text} />}</div>
                {m.data_period && (
                  <div className="mt-2.5 pt-2 border-t border-[var(--border-subtle)] text-[10px] text-[var(--text-muted)] flex flex-wrap gap-2">
                    <span>Period: {m.data_period}</span>
                    <span>·</span>
                    <span>Sources: {(m.sources || []).join(", ")}</span>
                    {m.model && <span>· Model: {m.model}</span>}
                  </div>
                )}
                {m.proposed_action && !m.actionExecuted && (
                  <div className="mt-2.5">
                    <button
                      onClick={() => executeAction(m.proposed_action, idx)}
                      className="nx-btn-primary inline-flex items-center gap-1.5"
                    >
                      <Check className="w-3.5 h-3.5" />
                      Confirm: {m.proposed_action.label}
                    </button>
                  </div>
                )}
                {m.actionExecuted && (
                  <div className="mt-2 text-[11px] text-emerald-500 font-medium">
                    ✓ Action confirmed &amp; executed
                  </div>
                )}
              </div>
            ))}
            {loading && (
              <div className="nx-elevated p-3 rounded-xl text-xs text-[var(--text-muted)] flex items-center gap-2 w-fit">
                <Sparkles className="w-3.5 h-3.5 animate-pulse text-[var(--accent)]" />
                Querying workspace intelligence...
              </div>
            )}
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
              placeholder="Ask about campaigns, leads, engagement, support tickets, or tasks..."
              className="nx-input flex-1"
            />
            <button type="submit" disabled={loading} className="nx-btn-primary inline-flex items-center gap-1.5">
              <Send className="w-3.5 h-3.5" />
              Ask Brain
            </button>
          </form>
        </div>

        <div className="nx-card p-4 space-y-3 h-fit">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
            Suggested Questions
          </h2>
          <div className="space-y-2">
            {QUESTIONS.map((q) => (
              <button
                key={q}
                onClick={() => ask(q)}
                className="w-full text-left p-2.5 rounded-lg nx-elevated hover:bg-[var(--bg-hover)] text-xs text-[var(--text-primary)] cursor-pointer transition"
              >
                {q}
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
