"""Email service for verification, password reset, and workspace invitations."""
import logging
import re
import smtplib
from email.message import EmailMessage
from flask import current_app

logger = logging.getLogger(__name__)


def send_email(to_email: str, subject: str, html_body: str) -> bool:
    """Send an email via SMTP if configured, otherwise show it in the backend terminal."""
    smtp_host = current_app.config.get("SMTP_HOST")
    smtp_user = current_app.config.get("SMTP_USER")
    smtp_pass = current_app.config.get("SMTP_PASS")
    smtp_port = current_app.config.get("SMTP_PORT", 587)

    if not smtp_host or not smtp_user:
        # "warning" level, because "info" is hidden when debug mode is off.
        text = re.sub(r"<[^>]+>", "", html_body)
        logger.warning("[EMAIL NOT SENT - no mail server] To: %s | %s | %s", to_email, subject, text)
        return True

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = smtp_user
    msg["To"] = to_email
    msg.set_content(html_body, subtype="html")

    with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
        server.starttls()
        if smtp_pass:
            server.login(smtp_user, smtp_pass)
        server.send_message(msg)
    return True


def send_verification_email(to_email: str, token: str) -> bool:
    frontend_url = current_app.config.get("FRONTEND_URL", "http://localhost:5173")
    link = f"{frontend_url}/verify-email?token={token}"
    return send_email(
        to_email,
        "Verify your Nexora AI account",
        f"<p>Welcome to Nexora AI. Verify your email: <a href='{link}'>{link}</a></p>",
    )


def send_password_reset_email(to_email: str, token: str) -> bool:
    frontend_url = current_app.config.get("FRONTEND_URL", "http://localhost:5173")
    link = f"{frontend_url}/reset-password?token={token}"
    return send_email(
        to_email,
        "Reset your Nexora AI password",
        f"<p>Reset your password using this link: <a href='{link}'>{link}</a></p>",
    )


def send_workspace_invite_email(to_email: str, workspace_name: str, role: str, token: str) -> bool:
    frontend_url = current_app.config.get("FRONTEND_URL", "http://localhost:5173")
    link = f"{frontend_url}/accept-invite?token={token}"
    return send_email(
        to_email,
        f"You're invited to {workspace_name} on Nexora AI",
        f"<p>You have been invited as <b>{role}</b> to <b>{workspace_name}</b>. "
        f"Accept here: <a href='{link}'>{link}</a></p>",
    )
