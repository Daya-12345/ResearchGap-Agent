"""Add processing_status and processing_error columns to the papers table."""

from app.db.session import engine
from sqlalchemy import text

with engine.connect() as conn:
    conn.execute(
        text(
            "ALTER TABLE papers "
            "ADD COLUMN IF NOT EXISTS processing_status VARCHAR(20) NOT NULL DEFAULT 'UPLOADED'"
        )
    )
    conn.execute(
        text(
            "ALTER TABLE papers "
            "ADD COLUMN IF NOT EXISTS processing_error TEXT"
        )
    )
    conn.commit()
    print("Columns added successfully")
