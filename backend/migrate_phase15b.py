import sqlite3
import os
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DB_PATH = os.path.join(os.path.dirname(__file__), "test.db")

def migrate():
    if not os.path.exists(DB_PATH):
        logger.warning(f"Database not found at {DB_PATH}. Is it initialized?")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    try:
        # Add gap_details JSON column to research_gaps
        cursor.execute("ALTER TABLE research_gaps ADD COLUMN gap_details JSON DEFAULT NULL")
        conn.commit()
        logger.info("Successfully added gap_details to research_gaps.")
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e).lower() or "already exists" in str(e).lower():
            logger.info("Column 'gap_details' already exists in research_gaps. Nothing to do.")
        else:
            logger.error(f"Migration failed: {e}")
            raise
    finally:
        conn.close()

if __name__ == "__main__":
    migrate()
