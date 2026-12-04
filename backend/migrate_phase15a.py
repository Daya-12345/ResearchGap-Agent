"""
Phase 15A Migration: Add research_context JSON column to paper_analyses table.

Run: python migrate_phase15a.py

Backward-compatible: existing rows get NULL research_context.
"""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "test.db")


def migrate():
    if not os.path.exists(DB_PATH):
        print(f"Database not found at {DB_PATH}. Skipping migration.")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Check if column already exists
    cursor.execute("PRAGMA table_info(paper_analyses)")
    columns = [row[1] for row in cursor.fetchall()]

    if "research_context" in columns:
        print("Column 'research_context' already exists in paper_analyses. Nothing to do.")
    else:
        cursor.execute("ALTER TABLE paper_analyses ADD COLUMN research_context JSON DEFAULT NULL")
        conn.commit()
        print("Added 'research_context' column to paper_analyses table.")

    conn.close()


if __name__ == "__main__":
    migrate()
