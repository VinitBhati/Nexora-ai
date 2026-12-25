"""Access control for the API.

permissions.py  WHAT a role may do      (role -> list of permissions)
decorators.py   checks the permission   (runs before every protected route)
scope.py        WHICH rows a user sees  (all company data, or only their own)
"""
