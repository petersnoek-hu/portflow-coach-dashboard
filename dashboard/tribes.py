"""Tribe as a standard field of a student (spec 072): taking over a choice column "Tribe" that the
user made before the field existed. The field itself is a choice list like Invulling (choices.py);
the filter on "my tribe" is in overview.py (own_tribes, who_options, apply_filters).
"""

import json
import sqlite3

from . import choices

S_ADOPTED = "tribe_column_adopted"   # F5: looked for once; a column made later stays the user's own
NAME = "tribe"


def adopt_own_column(conn: sqlite3.Connection) -> bool:
    """F5: the items and values of the first own choice column named "Tribe" move to the field, and
    the column goes. The items keep their ids, so remembered filters stay right. True if one moved."""
    if conn.execute("SELECT 1 FROM settings WHERE key = ?", (S_ADOPTED,)).fetchone():
        return False
    column = next((r for r in conn.execute("SELECT id, name FROM custom_columns WHERE type = 'choice' AND is_demo = 0 "
                                           "ORDER BY position, id") if " ".join(r["name"].split()).casefold() == NAME), None)
    if column is not None:
        own = conn.execute("SELECT id FROM choice_lists WHERE column_id = ?", (column["id"],)).fetchone()
        if own is not None:
            conn.execute("UPDATE choice_items SET list_id = ? WHERE list_id = ?",
                         (choices.list_id(conn, choices.TRIBE), own["id"]))
            conn.execute("UPDATE students SET tribe_id = (SELECT i.id FROM custom_values v JOIN choice_items i "
                         "ON CAST(i.id AS TEXT) = v.value WHERE v.student_id = students.id AND v.column_id = ?)",
                         (column["id"],))
        _move_settings(conn, column["id"])
        conn.execute("DELETE FROM custom_columns WHERE id = ?", (column["id"],))   # its values and list go along
    conn.execute("INSERT INTO settings (key, value) VALUES (?, '1')", (S_ADOPTED,))
    return column is not None


def _move_settings(conn: sqlite3.Connection, column_id: int) -> None:
    """F6: remembered filters, grouping and columns of the own column now mean the field."""
    from .overview import FILTER_PAGES, S_LIST_HIDDEN, S_VISIBLE_COLUMNS
    from .table_columns import S_COMPACT, S_DETAILED_ORDER

    names = {f"kolom{column_id}": NAME, f"custom:{column_id}": NAME}

    def renamed(value):
        if isinstance(value, dict):
            return {names.get(key, key): renamed(item) for key, item in value.items()}
        if isinstance(value, list):
            return [renamed(item) for item in value]
        return names.get(value, value) if isinstance(value, str) else value

    keys = [*FILTER_PAGES.values(), S_VISIBLE_COLUMNS, S_LIST_HIDDEN, S_COMPACT, S_DETAILED_ORDER]
    visible = None
    for key in keys:
        row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        try:
            data = json.loads(row["value"]) if row and row["value"] else None
        except ValueError:
            data = None
        if data is None:
            continue
        data = renamed(data)
        if key == S_VISIBLE_COLUMNS:
            visible = data
        conn.execute("UPDATE settings SET value = ? WHERE key = ?", (json.dumps(data), key))
    # An own column shows in the detailed table unless switched off, an extra column only when switched on.
    if visible is None or (isinstance(visible, dict) and NAME not in visible):
        conn.execute("INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                     (S_VISIBLE_COLUMNS, json.dumps(dict(visible or {}, tribe=True))))
