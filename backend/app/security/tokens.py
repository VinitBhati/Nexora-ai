"""Rules for login tokens and for the links we send by email.

A login token has no "purpose". A link token has one ("reset" or "verify"),
and it works only on its own route. So a reset link can never be used as a login.
"""
import hashlib
from flask import jsonify, request
from app.extensions import jwt

# purpose of the link -> the only route that accepts it
LINK_ROUTES = {"reset": "auth.reset_password", "verify": "auth.verify_email"}


def password_mark(user) -> str:
    """Short mark made from the saved password hash.

    It is stored inside the reset link. When the password changes, the mark changes,
    so an old reset link stops working and each link can be used only once.
    """
    return hashlib.sha256(user.password_hash.encode("utf-8")).hexdigest()[:16]


@jwt.token_verification_loader
def _token_fits_this_route(_header, claims):
    purpose = claims.get("purpose")
    return purpose is None or LINK_ROUTES.get(purpose) == request.endpoint


@jwt.token_verification_failed_loader
def _wrong_route(_header, _claims):
    return jsonify({"error": "This link cannot be used to log in"}), 401


@jwt.expired_token_loader
def _expired(_header, claims):
    if claims.get("purpose"):
        return jsonify({"error": "This link has expired. Please ask for a new one."}), 401
    return jsonify({"error": "Your login has expired. Please sign in again."}), 401


@jwt.invalid_token_loader
def _invalid(_reason):
    return jsonify({"error": "This login or link is not valid"}), 401
