export const ROLE_RANK = {
  viewer: 1,
  analyst: 2,
  support_agent: 3,
  sales_rep: 3,
  editor: 4,
  manager: 5,
  admin: 6,
  owner: 7,
};

export function hasMinRole(userRole, minRole) {
  return (ROLE_RANK[userRole] || 0) >= (ROLE_RANK[minRole] || 1);
}

export function isAdminRole(userRole) {
  return hasMinRole(userRole, "admin");
}
