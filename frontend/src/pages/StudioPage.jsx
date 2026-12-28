import { useEffect, useState } from "react";
import { Calendar, Send, Sparkles, Trash2, Wand2 } from "lucide-react";
import AssignSelect from "../components/AssignSelect";
import { useAuth } from "../context/AuthContext";
import { useConfirm } from "../context/ConfirmContext";
import { useToast } from "../context/ToastContext";
import { apiRequest } from "../lib/api";
import { useTeam } from "../lib/useTeam";

export default function StudioPage() {
  const { workspaceVersion } = useAuth();
  const toast = useToast();
  const confirm = useConfirm();
  const { team, canAssign, assign } = useTeam();

  const [accounts, setAccounts] = useState([]);
  const [campaigns, setCampaigns] = useState([]);
  const [posts, setPosts] = useState([]);

  const [prompt, setPrompt] = useState("");
  const [tone, setTone] = useState("professional");
  const [platform, setPlatform] = useState("linkedin");
  const [generating, setGenerating] = useState(false);

  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [hashtags, setHashtags] = useState("");
  const [campaignId, setCampaignId] = useState("");
  const [selectedAccounts, setSelectedAccounts] = useState([]);
  const [scheduledAt, setScheduledAt] = useState("");
  const [aiGenerated, setAiGenerated] = useState(false);
  const [assignedTo, setAssignedTo] = useState(null);

  async function load() {
    const [accRes, postRes, campRes] = await Promise.all([
      apiRequest("/social/accounts"),
      apiRequest("/social/posts"),
      apiRequest("/campaigns").catch(() => ({ campaigns: [] })),
    ]);
    const connected = (accRes.accounts || []).filter((a) => a.status === "connected");
    setAccounts(connected);
    setPosts(postRes.posts || []);
    setCampaigns(campRes.campaigns || []);
    if (connected.length && selectedAccounts.length === 0) {
      setSelectedAccounts([connected[0].id]);
    }
  }

  useEffect(() => {
    load().catch((e) => toast.error(e.message));
  }, [workspaceVersion]);

  async function handleGenerate() {
    if (!prompt.trim()) return toast.error("Enter a topic or prompt first");
    setGenerating(true);
    try {
      const res = await apiRequest("/ai/generate-content", {
        method: "POST",
        body: JSON.stringify({ prompt, tone, platform }),
      });
      setTitle(prompt.slice(0, 60));
      setBody(res.content);
      setHashtags((res.hashtags || []).join(" "));
      setAiGenerated(true);
      toast.success(`Draft generated (${res.provider})`);
    } catch (err) {
      toast.error(err.message);
    } finally {
      setGenerating(false);
    }
  }

  async function handleOptimize() {
    if (!body.trim()) return toast.error("Write or generate content first");
    setGenerating(true);
    try {
      const res = await apiRequest("/ai/rewrite", {
        method: "POST",
        body: JSON.stringify({ content: body, platform, tone, instruction: "Improve hook and engagement CTA" }),
      });
      setBody(res.content);
      toast.success("Content optimized by AI");
    } catch (err) {
      toast.error(err.message);
    } finally {
      setGenerating(false);
    }
  }

  async function handleSave(action) {
    if (!body.trim()) return toast.error("Post body cannot be empty");
    if (action === "schedule" && !scheduledAt) {
      return toast.error("Pick a date & time to schedule");
    }
    try {
      await apiRequest("/social/posts", {
        method: "POST",
        body: JSON.stringify({
          title: title || "Untitled Post",
          body,
          hashtags: hashtags.split(/\s+/).filter(Boolean),
          target_account_ids: selectedAccounts,
          campaign_id: campaignId ? Number(campaignId) : null,
          assigned_to: assignedTo,
          action,
          scheduled_at: scheduledAt ? new Date(scheduledAt).toISOString() : null,
          ai_generated: aiGenerated,
          ai_prompt: prompt,
        }),
      });
      toast.success(
        action === "publish"
          ? "Post published!"
          : action === "schedule"
          ? "Post scheduled!"
          : "Draft saved!"
      );
      setTitle("");
      setBody("");
      setHashtags("");
      setScheduledAt("");
      setAssignedTo(null);
      setAiGenerated(false);
      load();
    } catch (err) {
      toast.error(err.message);
    }
  }

  async function assignPost(post, userId) {
    if (await assign(`/social/posts/${post.id}`, post.title, userId)) load().catch((e) => toast.error(e.message));
  }

  async function publishExisting(id) {
    try {
      await apiRequest(`/social/posts/${id}/publish`, { method: "POST" });
      toast.success("Post published");
      load();
    } catch (err) {
      toast.error(err.message);
    }
  }

  async function deletePost(post) {
    if (!(await confirm({ title: `Delete the post "${post.title}"?` }))) return;
    try {
      await apiRequest(`/social/posts/${post.id}`, { method: "DELETE" });
      toast.success("Post deleted");
      load();
    } catch (err) {
      toast.error(err.message);
    }
  }

  function toggleAccount(id) {
    setSelectedAccounts((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-lg font-semibold tracking-tight">Content Studio</h1>
        <p className="text-xs text-[var(--text-secondary)] mt-0.5">
          AI-assisted multi-platform composer, optimizer, and campaign publisher
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <div className="lg:col-span-2 nx-card p-5 space-y-4">
          <div className="nx-elevated p-3.5 rounded-xl space-y-3">
            <div className="flex items-center gap-2 text-xs font-semibold text-[var(--accent)]">
              <Sparkles className="w-4 h-4" />
              AI Draft &amp; Optimizer
            </div>
            <div className="flex flex-col sm:flex-row gap-2">
              <input
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                placeholder="Topic (e.g. Launch of our AI CRM workflow for agencies)"
                className="nx-input flex-1"
              />
              <select value={platform} onChange={(e) => setPlatform(e.target.value)} className="nx-input">
                <option value="linkedin">LinkedIn</option>
                <option value="instagram">Instagram</option>
                <option value="facebook">Facebook</option>
                <option value="x">X</option>
              </select>
              <select value={tone} onChange={(e) => setTone(e.target.value)} className="nx-input">
                <option value="professional">Professional</option>
                <option value="casual">Casual</option>
                <option value="bold">Bold</option>
                <option value="educational">Educational</option>
              </select>
              <button
                type="button"
                disabled={generating}
                onClick={handleGenerate}
                className="nx-btn-primary shrink-0"
              >
                {generating ? "Working..." : "Generate"}
              </button>
            </div>
          </div>

          <div className="space-y-3">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <input
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Post Title"
                className="nx-input w-full"
              />
              <select
                value={campaignId}
                onChange={(e) => setCampaignId(e.target.value)}
                className="nx-input w-full"
              >
                <option value="">Link to Campaign (optional)</option>
                {campaigns.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </select>
            </div>

            <textarea
              rows={6}
              value={body}
              onChange={(e) => setBody(e.target.value)}
              placeholder="Write your post copy..."
              className="nx-input w-full"
            />

            <div className="flex items-center justify-between gap-2">
              <input
                value={hashtags}
                onChange={(e) => setHashtags(e.target.value)}
                placeholder="#NexoraAI #Marketing"
                className="nx-input flex-1"
              />
              <button
                type="button"
                disabled={generating}
                onClick={handleOptimize}
                className="nx-btn-secondary inline-flex items-center gap-1.5"
              >
                <Wand2 className="w-3.5 h-3.5" />
                AI Optimize
              </button>
            </div>

            {canAssign && (
              <label className="block">
                <div className="text-xs text-[var(--text-secondary)] mb-1.5">Assigned to</div>
                <AssignSelect
                  team={team}
                  permission="content.read"
                  value={assignedTo}
                  onChange={setAssignedTo}
                  className="w-full"
                />
              </label>
            )}

            <div>
              <div className="text-xs text-[var(--text-secondary)] mb-1.5">Target Channels</div>
              <div className="flex flex-wrap gap-2">
                {accounts.map((acc) => {
                  const active = selectedAccounts.includes(acc.id);
                  return (
                    <button
                      type="button"
                      key={acc.id}
                      onClick={() => toggleAccount(acc.id)}
                      className={`px-3 py-1.5 rounded-lg text-xs border cursor-pointer transition ${
                        active
                          ? "bg-[var(--accent-soft)] border-[var(--accent)] text-[var(--accent)] font-medium"
                          : "nx-elevated text-[var(--text-secondary)]"
                      }`}
                    >
                      {acc.platform.toUpperCase()} · {acc.account_handle}
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-[var(--border-subtle)]">
              <div className="flex items-center gap-2">
                <Calendar className="w-3.5 h-3.5 text-[var(--text-muted)]" />
                <input
                  type="datetime-local"
                  value={scheduledAt}
                  onChange={(e) => setScheduledAt(e.target.value)}
                  className="nx-input"
                />
              </div>
              <div className="flex gap-2">
                <button type="button" onClick={() => handleSave("draft")} className="nx-btn-secondary">
                  Save Draft
                </button>
                <button type="button" onClick={() => handleSave("schedule")} className="nx-btn-secondary">
                  Schedule
                </button>
                <button type="button" onClick={() => handleSave("publish")} className="nx-btn-primary inline-flex items-center gap-1.5">
                  <Send className="w-3.5 h-3.5" />
                  Publish Now
                </button>
              </div>
            </div>
          </div>
        </div>

        {/* Post Queue / History */}
        <div className="nx-card p-5 space-y-3">
          <h2 className="text-sm font-semibold">Recent Posts ({posts.length})</h2>
          <div className="space-y-2.5 max-h-[540px] overflow-y-auto">
            {posts.map((p) => (
              <div key={p.id} className="nx-elevated p-3 rounded-lg space-y-2">
                <div className="flex items-start justify-between gap-2">
                  <div className="text-xs font-medium">{p.title}</div>
                  <span className="text-[10px] uppercase px-1.5 py-0.5 rounded nx-card text-[var(--text-secondary)]">
                    {p.status}
                  </span>
                </div>
                <p className="text-[11px] text-[var(--text-secondary)] line-clamp-2">{p.body}</p>
                {canAssign && (
                  <AssignSelect
                    team={team}
                    permission="content.read"
                    value={p.assigned_to}
                    onChange={(userId) => assignPost(p, userId)}
                    className="w-full py-1 text-[11px]"
                  />
                )}
                <div className="flex items-center justify-between pt-1">
                  <div className="flex gap-1">
                    {p.targets?.map((t) => (
                      <span key={t.id} className="text-[10px] uppercase px-1.5 py-0.5 rounded bg-[var(--accent-soft)] text-[var(--accent)]">
                        {t.platform}
                      </span>
                    ))}
                  </div>
                  <div className="flex items-center gap-2">
                    {p.status !== "published" && (
                      <button
                        onClick={() => publishExisting(p.id)}
                        className="text-[11px] text-[var(--accent)] hover:underline cursor-pointer"
                      >
                        Publish
                      </button>
                    )}
                    <button
                      onClick={() => deletePost(p)}
                      className="text-[var(--text-muted)] hover:text-rose-500 cursor-pointer"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
