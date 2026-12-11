"""SQLite persistence layer for MEMORA AI notes and PDF documents."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "memora.db"


@contextmanager
def _connect(db_path: str | Path = DEFAULT_DB_PATH) -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def init_db(db_path: str | Path = DEFAULT_DB_PATH) -> None:
    """Create tables if they do not exist."""
    with _connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                tags TEXT NOT NULL DEFAULT '',
                pinned INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        # Migrate older databases that lack the pinned column.
        cols = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(notes)").fetchall()
        }
        if "pinned" not in cols:
            conn.execute("ALTER TABLE notes ADD COLUMN pinned INTEGER NOT NULL DEFAULT 0")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                content TEXT NOT NULL,
                page_count INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


def add_note(
    title: str,
    content: str,
    tags: str = "",
    db_path: str | Path = DEFAULT_DB_PATH,
) -> int:
    """Insert a new note and return its ID."""
    now = _utc_now_iso()
    with _connect(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO notes (title, content, tags, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (title.strip(), content.strip(), tags.strip(), now, now),
        )
        conn.commit()
        return int(cur.lastrowid)


def get_notes(
    search: str = "",
    tag: str = "",
    db_path: str | Path = DEFAULT_DB_PATH,
) -> list[dict[str, Any]]:
    """Return all notes ordered pinned-first then newest, optionally filtered by search or tag."""
    query = "SELECT id, title, content, tags, pinned, created_at, updated_at FROM notes"
    clauses: list[str] = []
    params: list[Any] = []

    term = search.strip()
    if term:
        like = f"%{term}%"
        clauses.append("(title LIKE ? OR content LIKE ? OR tags LIKE ?)")
        params.extend([like, like, like])

    tag_term = tag.strip()
    if tag_term:
        clauses.append("(',' || REPLACE(LOWER(tags), ' ', '') || ',' LIKE ?)")
        params.append(f"%,{tag_term.lower()},%")

    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    query += " ORDER BY pinned DESC, id DESC"
    with _connect(db_path) as conn:
        rows = conn.execute(query, tuple(params)).fetchall()
    return [dict(row) for row in rows]


def toggle_pin_note(note_id: int, db_path: str | Path = DEFAULT_DB_PATH) -> bool:
    """Toggle the pinned status of a note. Returns True if updated."""
    with _connect(db_path) as conn:
        cur = conn.execute(
            "UPDATE notes SET pinned = CASE WHEN pinned = 1 THEN 0 ELSE 1 END WHERE id = ?",
            (note_id,),
        )
        conn.commit()
        return cur.rowcount > 0


def get_all_tags(db_path: str | Path = DEFAULT_DB_PATH) -> list[str]:
    """Return a sorted list of unique tags across all notes."""
    with _connect(db_path) as conn:
        rows = conn.execute("SELECT tags FROM notes WHERE tags != ''").fetchall()
    unique: set[str] = set()
    for row in rows:
        for part in row["tags"].split(","):
            cleaned = part.strip()
            if cleaned:
                unique.add(cleaned)
    return sorted(unique, key=str.lower)


def update_note(
    note_id: int,
    title: str,
    content: str,
    tags: str = "",
    db_path: str | Path = DEFAULT_DB_PATH,
) -> bool:
    """Update an existing note. Returns True if a row was modified."""
    now = _utc_now_iso()
    with _connect(db_path) as conn:
        cur = conn.execute(
            """
            UPDATE notes
            SET title = ?, content = ?, tags = ?, updated_at = ?
            WHERE id = ?
            """,
            (title.strip(), content.strip(), tags.strip(), now, note_id),
        )
        conn.commit()
        return cur.rowcount > 0


def delete_note(note_id: int, db_path: str | Path = DEFAULT_DB_PATH) -> bool:
    """Delete a note by ID. Returns True if a row was deleted."""
    with _connect(db_path) as conn:
        cur = conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))
        conn.commit()
        return cur.rowcount > 0


def add_document(
    filename: str,
    content: str,
    page_count: int,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> int:
    """Insert an extracted PDF document and return its ID."""
    now = _utc_now_iso()
    with _connect(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO documents (filename, content, page_count, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (filename.strip(), content.strip(), int(page_count), now),
        )
        conn.commit()
        return int(cur.lastrowid)


def get_documents(db_path: str | Path = DEFAULT_DB_PATH) -> list[dict[str, Any]]:
    """Return all uploaded PDF documents ordered newest first."""
    with _connect(db_path) as conn:
        rows = conn.execute(
            "SELECT id, filename, content, page_count, created_at FROM documents ORDER BY id DESC"
        ).fetchall()
    return [dict(row) for row in rows]


def delete_document(doc_id: int, db_path: str | Path = DEFAULT_DB_PATH) -> bool:
    """Delete a PDF document by ID. Returns True if a row was deleted."""
    with _connect(db_path) as conn:
        cur = conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
        conn.commit()
        return cur.rowcount > 0


def get_all_knowledge_items(
    db_path: str | Path = DEFAULT_DB_PATH,
) -> list[dict[str, Any]]:
    """Return all notes and PDF documents in a unified format for search and AI."""
    items: list[dict[str, Any]] = []
    for note in get_notes(db_path=db_path):
        items.append(
            {
                "source_type": "note",
                "id": note["id"],
                "title": note["title"],
                "content": note["content"],
                "tags": note["tags"],
                "created_at": note["created_at"],
            }
        )
    for doc in get_documents(db_path=db_path):
        items.append(
            {
                "source_type": "pdf",
                "id": doc["id"],
                "title": doc["filename"],
                "content": doc["content"],
                "tags": f"{doc['page_count']} pages",
                "created_at": doc["created_at"],
            }
        )
    return items
