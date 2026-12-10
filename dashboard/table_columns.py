"""The columns of the two progress tables (spec 068): which are on and in which order.

One setting per kind of table, on every page that shows it (F7): the compact table (spec 029,
F7-F11; Overzicht, Evaluaties and the page of one student) and the detailed table (spec 001;
Overzicht and Evaluaties). "Student" is always first and is not a column here; "levels" stands for
the ten skill columns and is always on (F9). Labels are Dutch: they are shown to the user.

The detailed table keeps its on/off choice where it was (overview.visible_columns, spec 001 F3 and
spec 019 F9); only its order is new. The compact table keeps both here.
"""

import json
import sqlite3

from . import overview

COMPACT, DETAILED = "compact", "detailed"
KINDS = (COMPACT, DETAILED)
LEVELS = "levels"
LEVELS_LABEL = "Behaalde niveaus (OC … RE)"

S_COMPACT = "compact_table_columns"          # {"on": [...], "order": [...]}; absent = the defaults (F10)
S_DETAILED_ORDER = "detailed_table_order"    # [...]; absent = the default order (F11)

# F10: (key, label in Instellingen, column header), in the default order.
COMPACT_COLUMNS = [
    (LEVELS, LEVELS_LABEL, ""),
    ("guild", "Gilde", "Gilde"),
    ("squad", "Project", "Project"),
    ("semester", "Semester", "Sem"),
    ("role", "Rol", "Rol"),
    ("coach", "Coach", "Coach"),
    ("coach_full", "Coach (volledig)", "Coach (volledig)"),
    ("guild_master", "Gildemeester", "Gildemeester"),
    ("guild_master_full", "Gildemeester (volledig)", "Gildemeester (volledig)"),
    ("track", "Invulling", "Invulling"),
    ("tribe", "Tribe", "Tribe"),   # spec 072, F6
]
COMPACT_DEFAULT_ON = {LEVELS, "guild", "squad", "semester", "role", "coach", "guild_master"}


def _custom(conn: sqlite3.Connection) -> list[dict]:
    """The custom columns in the order of Beheer › Kolommen (spec 024, K4)."""
    return overview.custom_columns(conn)


def _all(conn: sqlite3.Connection, kind: str) -> list[dict]:
    """Every column of a table in its default order: {key, label, header, custom}."""
    custom = [{"key": f"custom:{c['id']}", "label": f"{c['code']} · {c['name']}", "header": c["code"], "custom": c}
              for c in _custom(conn)]
    if kind == COMPACT:
        fixed = [{"key": key, "label": label, "header": header, "custom": None} for key, label, header in COMPACT_COLUMNS]
        return fixed + custom
    # F11: the ten skills, the custom columns, then the extra columns (spec 001, F3)
    extra = [{"key": key, "label": label, "header": label, "custom": None} for key, label in overview.EXTRA_COLUMNS]
    return [{"key": LEVELS, "label": LEVELS_LABEL, "header": "", "custom": None}] + custom + extra


def _read(conn: sqlite3.Connection, key: str):
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    try:
        return json.loads(row[0]) if row and row[0] else None
    except ValueError:
        return None


def _write(conn: sqlite3.Connection, key: str, value) -> None:
    with conn:
        conn.execute("INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                     (key, json.dumps(value)))


def _saved_order(conn: sqlite3.Connection, kind: str) -> list[str]:
    data = _read(conn, S_COMPACT) if kind == COMPACT else _read(conn, S_DETAILED_ORDER)
    order = data.get("order") if kind == COMPACT and isinstance(data, dict) else data
    return [k for k in order if isinstance(k, str)] if isinstance(order, list) else []


def _on(conn: sqlite3.Connection, kind: str) -> set[str]:
    if kind == DETAILED:
        return set(overview.visible_columns(conn)) | {LEVELS}
    data = _read(conn, S_COMPACT)
    on = data.get("on") if isinstance(data, dict) else None
    return (set(on) if isinstance(on, list) else set(COMPACT_DEFAULT_ON)) | {LEVELS}


def columns(conn: sqlite3.Connection, kind: str) -> list[dict]:
    """F8: every column of a table, in the user's order, each with `on`. A column the user has not
    placed yet (a new custom column, F13) comes last, in the default order."""
    every = {c["key"]: c for c in _all(conn, kind)}
    keys = [k for k in dict.fromkeys(_saved_order(conn, kind)) if k in every]
    keys += [k for k in every if k not in keys]
    on = _on(conn, kind)
    return [dict(every[k], on=k in on, fixed=k == LEVELS) for k in keys]


def shown(conn: sqlite3.Connection, kind: str) -> list[dict]:
    """The columns a table shows, in order (always with the levels, F9)."""
    return [c for c in columns(conn, kind) if c["on"]]


def move(keys: list[str], key: str, step: int) -> list[str]:
    """F8: one place to the front (-1) or back (+1)."""
    keys = list(keys)
    if key in keys:
        index = keys.index(key)
        other = index + step
        if 0 <= other < len(keys):
            keys[index], keys[other] = keys[other], keys[index]
    return keys


def save(conn: sqlite3.Connection, kind: str, on: list[str], order: list[str]) -> None:
    """F8: the ticked columns and the order (unknown keys are left out; the levels stay on)."""
    known = [c["key"] for c in columns(conn, kind)]
    order = [k for k in dict.fromkeys(order) if k in known] + [k for k in known if k not in order]
    if kind == COMPACT:
        _write(conn, S_COMPACT, {"on": [k for k in order if k in on or k == LEVELS], "order": order})
    else:
        overview.save_visible_columns(conn, [k for k in on if k != LEVELS])
        _write(conn, S_DETAILED_ORDER, order)


def save_on(conn: sqlite3.Connection, kind: str, on: list[str]) -> None:
    """F12: the button Kolommen above the detailed table switches columns on or off; the order stays."""
    save(conn, kind, on, [c["key"] for c in columns(conn, kind)])
