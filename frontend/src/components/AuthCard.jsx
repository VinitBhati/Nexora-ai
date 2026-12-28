import { Moon, Sparkles, Sun } from "lucide-react";
import { useTheme } from "../context/ThemeContext";

// The centered card used by the Reset Password and Accept Invite pages. Same look as the login page.
export default function AuthCard({ title, error, info, children }) {
  const { resolvedTheme, toggleTheme } = useTheme();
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
            <p className="text-xs text-[var(--text-secondary)]">{title}</p>
          </div>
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
        {children}
      </div>
    </div>
  );
}

export function AuthField({ label, ...input }) {
  return (
    <label className="block">
      <span className="block text-[var(--text-secondary)] mb-1">{label}</span>
      <input required className="nx-input w-full" {...input} />
    </label>
  );
}
