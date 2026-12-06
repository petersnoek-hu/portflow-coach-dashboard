"""Notities (spec 058): short notes about one student or one project (squad), kept on the laptop.

A note is about exactly one subject. In forms and links the subject is a key: "student-12" or
"project-3". Labels are Dutch: they are shown to the user.
"""

import sqlite3
from datetime import datetime, timezone

from . import projects, staff

STUDENT, PROJECT = "student", "project"


def subject_key(kind: str, subject_id: int) -> str:
    return f"{kind}-{subject_id}"


def parse_key(key: str | None) -> tuple[str, int] | None:
    """("student" | "project", id), or None for an empty or unknown key."""
    kind, _, number = (key or "").partition("-")
    if kind in (STUDENT, PROJECT) and number.isdigit():
        return kind, int(number)
    return None


def _my_students(conn: sqlite3.Connection, user_name: str | None) -> list[sqlite3.Row]:
    """F11: the students the user coaches (coach = the user, found by name as in spec 021): those in
    the user's projects and, for example, interns without a project."""
    me = staff._by_name(conn, user_name) if user_name else None
    if me is None:
        return []
    return conn.execute("SELECT id, squad_id FROM students WHERE coach_id = ?", (me["id"],)).fetchall()


def subjects(conn: sqlite3.Connection, user_name: str | None, chosen: str = "") -> dict[str, list[dict]]:
    """F2, F4, F11: the choices, in two groups: the projects the user coaches (a squad has no coach of
    its own, docs/begrippen.md: it is the user's if a student in it is) and the students the user
    coaches. A chosen project or student that is not the user's stays in the list, so that its
    notes can still be read."""
    mine = _my_students(conn, user_name)
    chosen_key = parse_key(chosen)
    my_squads = {s["squad_id"] for s in mine if s["squad_id"] is not None}
    my_students = {s["id"] for s in mine}
    if chosen_key:
        (my_squads if chosen_key[0] == PROJECT else my_students).add(chosen_key[1])
    project_rows = [{"key": subject_key(PROJECT, p["id"]), "label": p["display_name"] or p["full_name"]}
                    for p in conn.execute("SELECT id, display_name, full_name FROM squads "
                                          "ORDER BY number IS NULL, number, name COLLATE NOCASE")
                    if p["id"] in my_squads]
    student_rows = [{"key": subject_key(STUDENT, s["id"]), "label": s["name"]}
                    for s in conn.execute("SELECT id, name FROM students ORDER BY name COLLATE NOCASE")
                    if s["id"] in my_students]
    return {"projects": project_rows, "students": student_rows}


def subject_label(conn: sqlite3.Connection, key: str | None) -> str | None:
    """The name of the chosen project or student, or None if it does not exist (any more)."""
    parsed = parse_key(key)
    if parsed is None:
        return None
    kind, subject_id = parsed
    if kind == PROJECT:
        row = projects.find(conn, subject_id)
        return (row["display_name"] or row["full_name"]) if row else None
    row = conn.execute("SELECT name FROM students WHERE id = ?", (subject_id,)).fetchone()
    return row["name"] if row else None


def _column(kind: str) -> str:
    return "student_id" if kind == STUDENT else "squad_id"


def _shown(value: str | None) -> str:
    """F3, F7: '4-12-2026 14:05' in local time."""
    if not value:
        return ""
    moment = datetime.fromisoformat(value).astimezone()
    return f"{moment.day}-{moment.month}-{moment.year} {moment:%H:%M}"


def _now(now: datetime | None) -> str:
    return (now or datetime.now(timezone.utc)).isoformat()


def add(conn: sqlite3.Connection, key: str, text: str, now: datetime | None = None) -> int:
    """F2, F3: a new note with the current moment. The caller checks the text and the subject."""
    kind, subject_id = parse_key(key)
    with conn:
        return conn.execute(f"INSERT INTO notes ({_column(kind)}, text, created_at) VALUES (?, ?, ?)",
                            (subject_id, text, _now(now))).lastrowid


def find(conn: sqlite3.Connection, note_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()


def key_of(note: sqlite3.Row) -> str:
    """The subject key of a note."""
    if note["student_id"] is not None:
        return subject_key(STUDENT, note["student_id"])
    return subject_key(PROJECT, note["squad_id"])


def update(conn: sqlite3.Connection, note_id: int, text: str, now: datetime | None = None) -> None:
    """F7: new text and the moment of the change; the subject stays."""
    with conn:
        conn.execute("UPDATE notes SET text = ?, updated_at = ? WHERE id = ?", (text, _now(now), note_id))


def delete(conn: sqlite3.Connection, note_id: int) -> None:
    """F8."""
    with conn:
        conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))


def about(conn: sqlite3.Connection, key: str) -> list[dict]:
    """F4: the notes about one subject, newest first. For a project only the notes about the
    project itself, not those about its students."""
    parsed = parse_key(key)
    if parsed is None:
        return []
    kind, subject_id = parsed
    rows = conn.execute(f"SELECT * FROM notes WHERE {_column(kind)} = ? ORDER BY created_at DESC, id DESC",
                        (subject_id,)).fetchall()
    return [{"id": r["id"], "text": r["text"], "created": _shown(r["created_at"]),
             "updated": _shown(r["updated_at"])} for r in rows]


def count_for_project(conn: sqlite3.Connection, squad_id: int) -> int:
    """F9: how many notes go with a project when it is deleted."""
    return conn.execute("SELECT COUNT(*) FROM notes WHERE squad_id = ?", (squad_id,)).fetchone()[0]
