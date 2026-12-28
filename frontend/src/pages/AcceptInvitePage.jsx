import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import AuthCard, { AuthField } from "../components/AuthCard";
import { useAuth } from "../context/AuthContext";
import { apiRequest } from "../lib/api";

const roleName = (role) => role.replace("_", " ").replace(/\b\w/g, (c) => c.toUpperCase());

// Opened from the invite link: /accept-invite?token=...
export default function AcceptInvitePage() {
  const { user, loading, login, register, acceptInvite, logout } = useAuth();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const token = params.get("token") || "";
  const [invite, setInvite] = useState(null);
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  // Ask the backend who this link is for: email, role and company.
  useEffect(() => {
    apiRequest("/auth/workspace/invite-info", { method: "POST", body: JSON.stringify({ token }) })
      .then(setInvite)
      .catch((err) => setError(err.message));
  }, [token]);

  const wrongPerson = invite && user && user.email !== invite.email;
  const isNew = invite && !user && !invite.has_account;

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      if (isNew) {
        // New person: the account is created and joins the company in one step.
        await register(name, invite.email, password, "", token);
      } else {
        // Person with an account: sign in first if needed, then join.
        if (!user) await login(invite.email, password);
        await acceptInvite(token);
      }
      navigate("/dashboard");
    } catch (err) {
      setError(err.message);
      setSubmitting(false);
    }
  }

  return (
    <AuthCard title="Team invitation" error={error}>
      {(loading || (!invite && !error)) && <p className="text-xs text-[var(--text-muted)]">Checking your invitation...</p>}

      {!loading && invite && (
        <div className="nx-elevated rounded-lg p-3 text-xs">
          Join <strong>{invite.workspace_name}</strong> as <strong>{roleName(invite.role)}</strong>
          <div className="text-[11px] text-[var(--text-muted)] mt-1">Invited email: {invite.email}</div>
        </div>
      )}

      {!loading && wrongPerson && (
        <div className="space-y-3.5 text-xs">
          <p className="text-[var(--text-secondary)]">
            You are signed in as {user.email}. Sign out to continue with the invited email.
          </p>
          <button type="button" onClick={logout} className="nx-btn-primary w-full py-2">
            Sign Out
          </button>
        </div>
      )}

      {!loading && invite && !wrongPerson && (
        <form onSubmit={handleSubmit} className="space-y-3.5 text-xs">
          {isNew && (
            <AuthField label="Full Name" autoComplete="name" value={name} onChange={(e) => setName(e.target.value)} />
          )}
          {!user && (
            <AuthField
              label={isNew ? "Create a Password" : "Your Password"}
              type="password"
              minLength={isNew ? 6 : undefined}
              autoComplete={isNew ? "new-password" : "current-password"}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          )}
          <button disabled={submitting} type="submit" className="nx-btn-primary w-full py-2">
            {submitting ? "Please wait..." : isNew ? "Create Account & Join" : user ? "Accept Invitation" : "Sign In & Join"}
          </button>
        </form>
      )}

      {!invite && error && (
        <Link to="/login" className="block text-center text-[11px] text-[var(--accent)] hover:underline">
          Go to Sign In
        </Link>
      )}
    </AuthCard>
  );
}
