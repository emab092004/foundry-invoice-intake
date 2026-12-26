import hashlib                # Built-in tool to create unique file fingerprints (SHA-256)
import json                   # Built-in tool to convert Python dicts <-> JSON text
import sqlite3                # Built-in SQLite database engine
from datetime import datetime, timezone
from pathlib import Path      # Modern Python way to handle file paths safely

# The database will be saved as a file named "invoices.db" in your project folder
DB_PATH = Path("invoices.db")


def _get_connection() -> sqlite3.Connection:
    """Open a connection to invoices.db."""
    conn = sqlite3.connect(DB_PATH)
    # row_factory = sqlite3.Row lets us read columns by name (row["status"]) instead of numbers (row[3])
    conn.row_factory = sqlite3.Row
    return conn


def _utc_now() -> str:
    """Get the current date & time in UTC format as text."""
    return datetime.now(timezone.utc).isoformat()


def init_db() -> None:
    """Create the 'invoices' table if it does not exist yet."""
    # 'with ... as conn:' automatically closes the connection when finished
    with _get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS invoices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,   -- Auto-counting ID: 1, 2, 3...
                file_hash TEXT UNIQUE NOT NULL,         -- Fingerprint (UNIQUE blocks duplicates!)
                filename TEXT NOT NULL,                 -- Original PDF file name
                status TEXT NOT NULL,                   -- queued / approved_ready / needs_review / failed
                vendor_name TEXT,
                invoice_number TEXT,
                total_amount REAL,                      -- REAL = decimal number in SQL
                tokens_used INTEGER DEFAULT 0,
                result_json TEXT,                       -- Full JSON stored as text
                error_message TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.commit()  # .commit() permanently saves the changes to disk


def compute_file_hash(file_bytes: bytes) -> str:
    """Turn raw PDF bytes into a unique 64-character SHA-256 fingerprint."""
    return hashlib.sha256(file_bytes).hexdigest()


def get_by_hash(file_hash: str) -> dict | None:
    """Look up an invoice by its file fingerprint. Returns a dict or None."""
    with _get_connection() as conn:
        # '?' is a safe placeholder so user input can never break our SQL
        row = conn.execute(
            "SELECT * FROM invoices WHERE file_hash = ?",
            (file_hash,),  # Note the trailing comma: (item,) makes a 1-item Python tuple!
        ).fetchone()       # .fetchone() grabs 1 matching row (or None)
    return dict(row) if row else None


def get_by_id(job_id: int) -> dict | None:
    """Look up one invoice record by its numeric ID."""
    with _get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM invoices WHERE id = ?",
            (job_id,),
        ).fetchone()
    return dict(row) if row else None


def list_invoices(limit: int = 50) -> list[dict]:
    """Return the latest invoices (newest first)."""
    with _get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, filename, status, vendor_name, invoice_number,
                   total_amount, tokens_used, created_at
            FROM invoices
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()  # .fetchall() grabs a list of all matching rows
    # List comprehension: convert every SQL Row into a normal Python dict
    return [dict(r) for r in rows]


def create_job(file_hash: str, filename: str) -> int:
    """Save a brand-new job with status='queued' and return its new ID."""
    now = _utc_now()
    with _get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO invoices (file_hash, filename, status, created_at, updated_at)
            VALUES (?, ?, 'queued', ?, ?)
            """,
            (file_hash, filename, now, now),
        )
        conn.commit()
        return cursor.lastrowid  # Gives back the auto-generated ID (e.g., 1)


def update_job_result(job_id: int, result: dict) -> None:
    """Update the row once the AI pipeline finishes."""
    invoice = result.get("invoice") or {}  # .get() safely returns None instead of crashing if missing
    with _get_connection() as conn:
        conn.execute(
            """
            UPDATE invoices
            SET status = ?,
                vendor_name = ?,
                invoice_number = ?,
                total_amount = ?,
                tokens_used = ?,
                result_json = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                result["status"],
                invoice.get("vendor_name"),
                invoice.get("invoice_number"),
                invoice.get("total_amount"),
                result.get("tokens_used", 0),
                json.dumps(result),  # Convert Python dict -> JSON text string for storage
                _utc_now(),
                job_id,
            ),
        )
        conn.commit()


def mark_job_failed(job_id: int, error_message: str) -> None:
    """Save the error reason if processing crashes."""
    with _get_connection() as conn:
        conn.execute(
            """
            UPDATE invoices
            SET status = 'failed',
                error_message = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (error_message, _utc_now(), job_id),
        )
        conn.commit()


# Remember: double underscores (__name__ and "__main__")!
if __name__ == "__main__":
    init_db()
    print("Database ready at:", DB_PATH.resolve())
    print("Current invoices:", list_invoices())