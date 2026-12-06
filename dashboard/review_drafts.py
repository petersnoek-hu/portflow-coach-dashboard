"""Spec 055, F8: the user's own draft assessment of a review request, kept on the laptop.

Per requested skill a level (0-4) and a comment. Nothing goes
to Portflow (F9); the user copies the texts. Separate from the own judgment of the AI advice
(spec 040, ai_judgment), as chosen on 2026-12-06.
"""

import sqlite3
from datetime import datetime, timezone

from .skills import SKILLS

def load(conn: sqlite3.Connection, request_id: int) -> dict[str, dict]:
    """{skill: {'level': int | None, 'text': str}} of what was kept for this request."""
    return {r["skill"]: {"level": r["level"], "text": r["text"]}
            for r in conn.execute("SELECT skill, level, text FROM review_drafts WHERE review_request_id = ?", (request_id,))}


def _level(value) -> int | None:
    value = (value or "").strip() if isinstance(value, str) else value
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    return number if 0 <= number <= 4 else None


def from_form(codes: list[str], form) -> dict[str, dict]:
    """The draft as sent by the form: fields niveau-<code> and tekst-<code>.
    Only the requested skills; anything else is ignored."""
    return {code: {"level": _level(form.get(f"niveau-{code}")), "text": (form.get(f"tekst-{code}") or "").strip()}
            for code in codes if code in SKILLS}


def save(conn: sqlite3.Connection, request_id: int, draft: dict[str, dict]) -> None:
    """Replaces the draft of this request. An empty draft leaves no rows behind."""
    now = datetime.now(timezone.utc).isoformat()
    with conn:
        conn.execute("DELETE FROM review_drafts WHERE review_request_id = ?", (request_id,))
        conn.executemany(
            "INSERT INTO review_drafts (review_request_id, skill, level, text, updated_at) VALUES (?, ?, ?, ?, ?)",
            [(request_id, skill, part["level"], part["text"], now) for skill, part in draft.items()
             if part["level"] is not None or part["text"]])
