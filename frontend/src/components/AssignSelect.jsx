// "Assigned to" dropdown, shared by contacts, deals, tasks, tickets, inbox and posts.
// `permission` keeps out people who could not open the record, for example support for a deal.
export default function AssignSelect({ team, permission, value, onChange, emptyLabel = "No one yet", className = "" }) {
  const people = team.filter((m) => m.permissions?.includes(permission));
  // Still show the current person if their role changed or they left.
  if (value && !people.some((m) => m.user_id === value)) {
    const known = team.find((m) => m.user_id === value);
    const missing = team.length ? { name: "Former member", role: "no access" } : { name: "Loading", role: "..." };
    people.push(known || { user_id: value, ...missing });
  }

  return (
    <select
      aria-label="Assigned to"
      title="Assigned to"
      value={value || ""}
      onChange={(e) => onChange(e.target.value ? Number(e.target.value) : null)}
      className={`nx-input ${className}`}
    >
      <option value="">{emptyLabel}</option>
      {people.map((m) => (
        <option key={m.user_id} value={m.user_id}>
          {m.name} ({m.role.replace("_", " ")})
        </option>
      ))}
    </select>
  );
}
