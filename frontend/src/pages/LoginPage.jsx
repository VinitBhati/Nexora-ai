import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Moon, Sparkles, Sun } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import { apiRequest } from "../lib/api";

export default function LoginPage() {
  const { login, register } = useAuth();
  const { resolvedTheme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const [mode, setMode] = useState("login"); // login, register, forgot
  const [name, setName] = useState("");
  const [workspaceName, setWorkspaceName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [repeat, setRepeat] = useState("");
  const [demoReset, setDemoReset] = useState(false); // true = set the password right here (demo only)
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function openForgot() {
    setError("");
    setInfo("");
    setPassword("");
    setRepeat("");
    // The backend setting decides: three fields (demo) or an email link (real use).
    const res = await apiRequest("/auth/reset-options").catch(() => ({}));
    setDemoReset(Boolean(res.demo_reset));
    setMode("forgot");
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setInfo("");
    if (mode === "forgot" && demoReset && password !== repeat) {
      setError("The two passwords are not the same");
      return;
    }
    setSubmitting(true);
    try {
      if (mode === "login") {
        await login(email, password);
        navigate("/dashboard");
      } else if (mode === "register") {
        await register(name, email, password, workspaceName);
        navigate("/dashboard");
      } else if (demoReset) {
        const res = await apiRequest("/auth/demo-reset-password", {
          method: "POST",
          body: JSON.stringify({ email, password }),
        });
        setPassword("");
        setRepeat("");
        setMode("login");
        setInfo(res.message);
      } else {
        const res = await apiRequest("/auth/forgot-password", {
          method: "POST",
          body: JSON.stringify({ email }),
        });
        setInfo(res.message);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="min-h-screen bg-[var(--bg-app)] text-[var(--text-primary)] flex items-center justify-center p-4 relative">
      <button
        onClick={toggleTheme}
        className="absolute top-5 right-5 p-2 rounded-lg nx-card text-[var(--text-secondary)] hover:text-[var(--text-primary)] cursor-pointer"
        title="Toggle theme"
      >
        {resolvedTheme === "dark" ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
      </button>

      <div className="w-full max-w-md nx-card p-6 space-y-6 shadow-xl">
        <div className="flex items-center gap-3">
          <span className="w-9 h-9 rounded-xl bg-[var(--accent)] flex items-center justify-center">
            <Sparkles className="w-4 h-4 text-white" />
          </span>
          <div>
            <h1 className="text-base font-semibold">Nexora AI</h1>
            <p className="text-xs text-[var(--text-secondary)]">
              Unified AI Business, Marketing &amp; CRM Platform
            </p>
          </div>
        </div>

        <div className="grid grid-cols-2 nx-elevated p-1 rounded-lg text-xs">
          <button
            type="button"
            onClick={() => {
              setMode("login");
              setError("");
              setInfo("");
            }}
            className={`py-1.5 rounded-md font-medium cursor-pointer ${
              mode === "login"
                ? "bg-[var(--bg-surface)] text-[var(--text-primary)] shadow-xs"
                : "text-[var(--text-secondary)]"
            }`}
          >
            Sign In
          </button>
          <button
            type="button"
            onClick={() => {
              setMode("register");
              setError("");
              setInfo("");
            }}
            className={`py-1.5 rounded-md font-medium cursor-pointer ${
              mode === "register"
                ? "bg-[var(--bg-surface)] text-[var(--text-primary)] shadow-xs"
                : "text-[var(--text-secondary)]"
            }`}
          >
            Create Account
          </button>
        </div>

        {error && (
          <div className="text-xs text-rose-500 bg-rose-500/10 border border-rose-500/30 rounded-md px-3 py-2">
            {error}
          </div>
        )}
        {info && (
          <div className="text-xs text-emerald-500 bg-emerald-500/10 border border-emerald-500/30 rounded-md px-3 py-2">
            {info}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-3.5 text-xs">
          {mode === "register" && (
            <>
              <div>
                <label className="block text-[var(--text-secondary)] mb-1">Full Name</label>
                <input
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Aarav Sharma"
                  className="nx-input w-full"
                />
              </div>
              <div>
                <label className="block text-[var(--text-secondary)] mb-1">Workspace Name</label>
                <input
                  value={workspaceName}
                  onChange={(e) => setWorkspaceName(e.target.value)}
                  placeholder="Acme Growth Studio"
                  className="nx-input w-full"
                />
              </div>
            </>
          )}

          <div>
            <label className="block text-[var(--text-secondary)] mb-1">Email</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="nx-input w-full"
            />
          </div>

          {mode === "forgot" && demoReset && (
            <>
              <div>
                <label className="block text-[var(--text-secondary)] mb-1">New Password</label>
                <input
                  type="password"
                  required
                  minLength={6}
                  autoComplete="new-password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="nx-input w-full"
                />
              </div>
              <div>
                <label className="block text-[var(--text-secondary)] mb-1">Repeat Password</label>
                <input
                  type="password"
                  required
                  autoComplete="new-password"
                  value={repeat}
                  onChange={(e) => setRepeat(e.target.value)}
                  className="nx-input w-full"
                />
              </div>
            </>
          )}

          {mode !== "forgot" && (
            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="text-[var(--text-secondary)]">Password</label>
                {mode === "login" && (
                  <button
                    type="button"
                    onClick={openForgot}
                    className="text-[11px] text-[var(--accent)] hover:underline cursor-pointer"
                  >
                    Forgot password?
                  </button>
                )}
              </div>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="nx-input w-full"
              />
            </div>
          )}

          <button disabled={submitting} type="submit" className="nx-btn-primary w-full py-2">
            {submitting
              ? "Please wait..."
              : mode === "login"
              ? "Sign In"
              : mode === "register"
              ? "Create Workspace"
              : demoReset
              ? "Change Password"
              : "Send Reset Link"}
          </button>
        </form>
      </div>
    </div>
  );
}
