import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import AuthCard, { AuthField } from "../components/AuthCard";
import { apiRequest } from "../lib/api";

// Opened from the reset link: /reset-password?token=...
export default function ResetPasswordPage() {
  const [params] = useSearchParams();
  const token = params.get("token") || "";
  const [password, setPassword] = useState("");
  const [repeat, setRepeat] = useState("");
  const [error, setError] = useState(token ? "" : "This link is not complete. Please ask for a new one.");
  const [info, setInfo] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    if (password !== repeat) {
      setError("The two passwords are not the same");
      return;
    }
    setSubmitting(true);
    try {
      await apiRequest("/auth/reset-password", {
        method: "POST",
        // The token from the link is sent here, not the token of someone already logged in.
        headers: { Authorization: `Bearer ${token}` },
        body: JSON.stringify({ password }),
      });
      setInfo("Password updated. You can sign in now.");
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AuthCard title="Set a new password" error={error} info={info}>
      {token && !info && (
        <form onSubmit={handleSubmit} className="space-y-3.5 text-xs">
          <AuthField
            label="New Password"
            type="password"
            minLength={6}
            autoComplete="new-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
          <AuthField
            label="Repeat New Password"
            type="password"
            autoComplete="new-password"
            value={repeat}
            onChange={(e) => setRepeat(e.target.value)}
          />
          <button disabled={submitting} type="submit" className="nx-btn-primary w-full py-2">
            {submitting ? "Please wait..." : "Save New Password"}
          </button>
        </form>
      )}
      <Link to="/login" className="block text-center text-[11px] text-[var(--accent)] hover:underline">
        Go to Sign In
      </Link>
    </AuthCard>
  );
}
