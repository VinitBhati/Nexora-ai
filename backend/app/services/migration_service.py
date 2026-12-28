"""Idempotent schema migration helper for SQLite and MySQL."""
import logging
from sqlalchemy import inspect, text
from app.extensions import db

logger = logging.getLogger(__name__)

# Columns added to existing tables after initial MVP release.
COLUMN_MIGRATIONS = {
    "workspaces": [
        ("industry", "VARCHAR(80)"),
        ("timezone", "VARCHAR(60) DEFAULT 'UTC'"),
        ("brand_color", "VARCHAR(20) DEFAULT '#6366F1'"),
        ("logo_url", "VARCHAR(500)"),
        ("plan", "VARCHAR(30) DEFAULT 'growth'"),
    ],
    "campaigns": [
        ("objective", "VARCHAR(80) DEFAULT 'lead_generation'"),
        ("target_audience", "VARCHAR(255)"),
        ("budget", "FLOAT DEFAULT 0"),
        ("owner_id", "INTEGER"),
    ],
    "posts": [
        ("category", "VARCHAR(60)"),
        ("tags", "JSON"),
        ("approval_status", "VARCHAR(30) DEFAULT 'approved'"),
        ("version", "INTEGER DEFAULT 1"),
        ("error_message", "TEXT"),
        ("assigned_to", "INTEGER"),
    ],
    "contacts": [
        ("company_id", "INTEGER"),
        ("tags", "JSON"),
        ("custom_fields", "JSON"),
        ("communication_pref", "VARCHAR(30) DEFAULT 'email'"),
        ("churn_risk", "VARCHAR(20) DEFAULT 'low'"),
    ],
    "leads": [
        ("campaign_id", "INTEGER"),
        ("company_id", "INTEGER"),
        ("source", "VARCHAR(40) DEFAULT 'manual'"),
        ("probability", "INTEGER DEFAULT 25"),
        ("notes", "TEXT"),
    ],
}


# Runs once, right after a column is added, to fill it for the rows that already exist.
COLUMN_BACKFILLS = {
    # An editor's old posts stay with that editor. Without this they would disappear for them.
    ("posts", "assigned_to"): (
        "UPDATE posts SET assigned_to = created_by WHERE created_by IN ("
        "SELECT user_id FROM workspace_members WHERE workspace_members.workspace_id = posts.workspace_id "
        "AND role NOT IN ('owner', 'admin', 'manager'))"
    ),
}


def ensure_schema_updates():
    """Create new tables and safely add any missing columns to existing tables."""
    db.create_all()
    inspector = inspect(db.engine)
    existing_tables = set(inspector.get_table_names())

    for table_name, columns in COLUMN_MIGRATIONS.items():
        if table_name not in existing_tables:
            continue
        existing_cols = {col["name"] for col in inspector.get_columns(table_name)}
        for col_name, col_def in columns:
            if col_name not in existing_cols:
                stmt = text(f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_def}")
                try:
                    db.session.execute(stmt)
                    backfill = COLUMN_BACKFILLS.get((table_name, col_name))
                    if backfill:
                        db.session.execute(text(backfill))
                    db.session.commit()
                    logger.info("Added column %s.%s", table_name, col_name)
                except Exception as exc:
                    db.session.rollback()
                    logger.warning("Could not add column %s.%s: %s", table_name, col_name, exc)
