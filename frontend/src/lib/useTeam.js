import { useEffect, useState } from "react";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { apiRequest } from "./api";

// Team list and one shared "give this to someone" action.
// Only owner, admin and manager have "records.assign". For everyone else the list stays empty.
export function useTeam() {
  const { can, workspaceVersion } = useAuth();
  const toast = useToast();
  const canAssign = can("records.assign");
  const [team, setTeam] = useState([]);

  useEffect(() => {
    if (!canAssign) {
      setTeam([]);
      return;
    }
    apiRequest("/auth/workspace/members")
      .then((data) => setTeam(data.members || []))
      .catch((e) => toast.error(e.message));
  }, [canAssign, workspaceVersion]);

  function nameOf(userId) {
    if (!userId) return "No one yet";
    if (!team.length) return "..."; // still loading
    return team.find((m) => m.user_id === userId)?.name || "Former member";
  }

  // Returns the server answer, or null if it failed.
  async function assign(path, label, userId) {
    try {
      const res = await apiRequest(path, {
        method: "PATCH",
        body: JSON.stringify({ assigned_to: userId }),
      });
      toast.success(userId ? `${label} is now assigned to ${nameOf(userId)}` : `${label} is not assigned to anyone`);
      return res;
    } catch (err) {
      toast.error(err.message);
      return null;
    }
  }

  return { team, canAssign, nameOf, assign };
}
