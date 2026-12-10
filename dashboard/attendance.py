"""Aanwezigheid (spec 071): meetings, the status of every student in them, and the totals.

One person fills it in, in the own dashboard; nothing comes from or goes to Portflow. Who takes part
is recorded when a meeting is made. Labels are Dutch: they are shown to the user.
"""

import json
import re
import sqlite3
from datetime import date, datetime, time, timedelta

from . import notes, overview, progress

PRESENT, LATE, ONLINE, EXCUSED, SICK, STUDY, ABSENT = "present", "late", "online", "excused", "sick", "study", "absent"
# In the order of the buttons and the totals: key, full name, short name, letter (also the key to press, F14).
STATUSES = [
    {"key": PRESENT, "label": "Aanwezig", "short": "Aanwezig", "letter": "A"},
    {"key": LATE, "label": "Te laat", "short": "Te laat", "letter": "L"},
    {"key": ONLINE, "label": "Online", "short": "Online", "letter": "O"},
    {"key": EXCUSED, "label": "Afgemeld", "short": "Afgemeld", "letter": "F"},
    {"key": SICK, "label": "Ziekgemeld", "short": "Ziek", "letter": "Z"},
    {"key": STUDY, "label": "Studieactiviteit", "short": "Studie", "letter": "S"},
    {"key": ABSENT, "label": "Kwijt", "short": "Kwijt", "letter": "K"},
]
STATUS = {s["key"]: s for s in STATUSES}

S_ENABLED = "attendance_enabled"   # F2: "0" is off; no value (or anything else) is on
S_TIMES = "attendance_times"       # F2a: {"morning": ["09:00", "12:00"], "afternoon": [...]}
S_VIEW = "attendance_view"         # the remembered choices: group, grouping per group, letters, headings

PARTS = {"morning": "Ochtend", "afternoon": "Middag"}
DEFAULT_TIMES = {"morning": ("09:00", "12:00"), "afternoon": ("13:30", "16:30")}

HEADINGS = {"month": "Maand en datum (sep / 03)", "week": "Week en dag (45 / wo)",
            "day": "Datum (01)", "upright": "Datum verticaal (3-sep)"}   # F4a

EVERYONE, BY_HAND = "iedereen", "hand"
PROJECT_PREFIX = "project-"
PLAIN_NAME = "Bijeenkomst"
MAX_NAME, MAX_NOTE, MAX_MINUTES = 80, 200, 600

DAYS = ["maandag", "dinsdag", "woensdag", "donderdag", "vrijdag", "zaterdag", "zondag"]
MONTHS = ["januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus", "september", "oktober",
          "november", "december"]
SHORT_MONTHS = ["jan", "feb", "mrt", "apr", "mei", "jun", "jul", "aug", "sep", "okt", "nov", "dec"]


def now() -> datetime:
    """The clock of this laptop; one place, so that tests can set it."""
    return datetime.now()


# Settings ------------------------------------------------------------------------------------

def _get(conn: sqlite3.Connection, key: str) -> str | None:
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else None


def _set(conn: sqlite3.Connection, key: str, value: str) -> None:
    with conn:
        conn.execute("INSERT INTO settings (key, value) VALUES (?, ?) "
                     "ON CONFLICT(key) DO UPDATE SET value = excluded.value", (key, value))


def _get_dict(conn: sqlite3.Connection, key: str) -> dict:
    try:
        data = json.loads(_get(conn, key) or "{}")
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def enabled(conn: sqlite3.Connection) -> bool:
    """F2: whether attendance is on; the one place that decides it."""
    return _get(conn, S_ENABLED) != "0"


def settings_summary(conn: sqlite3.Connection) -> str:
    """The line in the closed section Aanwezigheid at Instellingen."""
    if enabled(conn):
        return "Aan · " + ", ".join(f"{PARTS[part].lower()} {begin} – {end}" for part, (begin, end) in times(conn).items())
    count = conn.execute("SELECT COUNT(*) FROM meetings").fetchone()[0]
    return f"Uit · {count} bijeenkomst{'en' if count != 1 else ''} bewaard" if count else "Uit"


def valid_time(value: str) -> str | None:
    """'9:05' -> '09:05'; None when it is not a time."""
    match = re.fullmatch(r"(\d{1,2}):(\d{2})(?::\d{2})?", (value or "").strip())
    if not match or int(match[1]) > 23 or int(match[2]) > 59:
        return None
    return f"{int(match[1]):02d}:{match[2]}"


def times(conn: sqlite3.Connection) -> dict[str, tuple[str, str]]:
    """F2a: the standard times of the morning and the afternoon."""
    saved = _get_dict(conn, S_TIMES)
    result = {}
    for part, default in DEFAULT_TIMES.items():
        pair = saved.get(part)
        ok = isinstance(pair, list) and len(pair) == 2 and all(isinstance(t, str) and valid_time(t) for t in pair)
        result[part] = (pair[0], pair[1]) if ok else default
    return result


def save_settings(conn: sqlite3.Connection, on: bool, form: dict) -> str | None:
    """F2, F2a: `form` holds morning_start, morning_end, afternoon_start, afternoon_end. Returns an
    error (Dutch), and then nothing is saved, or None."""
    chosen = {}
    for part, label in PARTS.items():
        begin, end = valid_time(form.get(f"{part}_start", "")), valid_time(form.get(f"{part}_end", ""))
        if begin is None or end is None:
            return f"Vul bij {label} een begin- en eindtijd in."
        if end <= begin:
            return f"Bij {label} ligt de eindtijd niet na de begintijd."
        chosen[part] = [begin, end]
    _set(conn, S_TIMES, json.dumps(chosen))
    _set(conn, S_ENABLED, "1" if on else "0")
    return None


def view(conn: sqlite3.Connection) -> dict:
    """The remembered choices of the page (F3a, F4a)."""
    saved = _get_dict(conn, S_VIEW)
    grouping = saved.get("grouping")
    return {"group": saved.get("group") if isinstance(saved.get("group"), str) else "",
            "grouping": grouping if isinstance(grouping, dict) else {},
            "letters": bool(saved.get("letters")),
            "headings": saved.get("headings") if saved.get("headings") in HEADINGS else "month"}


def save_view(conn: sqlite3.Connection, **changes) -> None:
    _set(conn, S_VIEW, json.dumps(dict(view(conn), **changes)))


def by_project(conn: sqlite3.Connection, group: str) -> bool:
    """F3a: grouped by project? The choice per group is remembered; on by default for the tribe and
    the own coach students."""
    return bool(view(conn)["grouping"].get(group, group == "coach" or group.startswith(overview.TRIBE_PREFIX)))


def save_by_project(conn: sqlite3.Connection, group: str, on: bool) -> None:
    save_view(conn, grouping=dict(view(conn)["grouping"], **{group: bool(on)}))


# Groups of students (F3) -----------------------------------------------------------------------

def is_stopped(row: dict) -> bool:
    """F16: a student in a project in brackets, such as "(Gestopt)"."""
    return overview.is_bracketed(row["squad_name"])


def groups(conn: sqlite3.Connection, user: str | None, rows: list[dict] | None = None) -> list[dict]:
    """F3: {key, label, project, ids, name}: the groups to choose from. `ids` are the students a new
    meeting gets (without the ones who stopped, F16), `name` the name it gets (F9a)."""
    rows = overview.basic_rows(conn) if rows is None else rows
    own = [(value, label) for value, label in overview.who_options(conn, user)
           if value in ("coach", "gilde") or value.startswith((overview.TRIBE_PREFIX, overview.GUILD_PREFIX))]
    found = [{"key": key, "label": label, "project": False} for key, label in own + [(EVERYONE, "Alle studenten")]]
    bracketed = {r["id"] for r in conn.execute("SELECT id, name FROM squads") if overview.is_bracketed(r["name"])}
    found += [{"key": p["key"], "label": p["label"], "project": True} for p in notes.subjects(conn, user)["projects"]
              if int(p["key"][len(PROJECT_PREFIX):]) not in bracketed]
    for group in found:
        group["ids"] = [r["id"] for r in members(rows, group["key"], user) if not is_stopped(r)]
        group["name"] = automatic_name(conn, user, group["key"])
    return found


def members(rows: list[dict], group: str, user: str | None) -> list[dict]:
    """The students of a group, by name."""
    if group.startswith(PROJECT_PREFIX):
        return [r for r in rows if str(r["squad_id"]) == group[len(PROJECT_PREFIX):]]
    return overview.apply_filters(rows, {"wie": group}, user)


def chosen_group(found: list[dict], wanted: str) -> dict:
    """The wanted group, or else the first one with students: the tribe, the own coach students,
    the guild, and at last everyone."""
    by_key = {g["key"]: g for g in found}
    if wanted in by_key:
        return by_key[wanted]
    order = [g for g in found if g["key"].startswith(overview.TRIBE_PREFIX)] + [by_key["coach"]] \
        + [g for g in found if g["key"].startswith(overview.GUILD_PREFIX)] + [by_key["gilde"]]
    return next((g for g in order if g["ids"]), by_key[EVERYONE])


def automatic_name(conn: sqlite3.Connection, user: str | None, group: str) -> str:
    """F9a: the name of a new meeting for this group."""
    if group == "coach" or group.startswith(overview.TRIBE_PREFIX):
        tribes = overview.own_tribes(conn, user)
        if group != "coach":
            tribes = [t for t in tribes if str(t["id"]) == group[len(overview.TRIBE_PREFIX):]]
        if len(tribes) == 1:
            code = tribes[0]["code"]
            return code if code.casefold().startswith("tribe") else f"Tribe {code}"
    if group.startswith(overview.GUILD_PREFIX):
        row = conn.execute("SELECT code, name FROM guilds WHERE id = ?", (group[len(overview.GUILD_PREFIX):],)).fetchone()
        if row:
            bare = " ".join(re.sub(r"\bgilde\b", " ", row["name"], flags=re.I).split())
            return f"Gilde {bare or row['code']}"
    return PLAIN_NAME


# Meetings -----------------------------------------------------------------------------------------

def check(name: str, day: str, begin: str, end: str) -> tuple[dict | None, str | None]:
    """(clean values, None) or (None, Dutch error)."""
    values = {"name": " ".join((name or "").split())[:MAX_NAME] or PLAIN_NAME,
              "start_time": valid_time(begin), "end_time": valid_time(end)}
    try:
        values["date"] = date.fromisoformat((day or "").strip()).isoformat()
    except ValueError:
        return None, "Vul een geldige datum in."
    if values["start_time"] is None or values["end_time"] is None:
        return None, "Vul een begin- en eindtijd in."
    if values["end_time"] <= values["start_time"]:
        return None, "De eindtijd ligt niet na de begintijd."
    return values, None


def existing(conn: sqlite3.Connection, ids: list[int]) -> list[int]:
    known = {r[0] for r in conn.execute("SELECT id FROM students")}
    return [i for i in dict.fromkeys(ids) if i in known]


def create(conn: sqlite3.Connection, values: dict, group: str, student_ids: list[int], until: date | None = None) -> int:
    """F9, F9d: a meeting for these students, all without a status; with `until` the same one every
    next week up to and including that day. Returns the id of the first."""
    day, first = date.fromisoformat(values["date"]), None
    with conn:
        while first is None or (until is not None and day <= until):
            meeting_id = conn.execute("INSERT INTO meetings (name, date, start_time, end_time, group_key) VALUES (?, ?, ?, ?, ?)",
                                      (values["name"], day.isoformat(), values["start_time"], values["end_time"], group)).lastrowid
            conn.executemany("INSERT INTO attendance (meeting_id, student_id) VALUES (?, ?)", [(meeting_id, s) for s in student_ids])
            first = first or meeting_id
            day += timedelta(days=7)
    return first


def find(conn: sqlite3.Connection, meeting_id: int) -> dict | None:
    row = conn.execute("SELECT * FROM meetings WHERE id = ?", (meeting_id,)).fetchone()
    return dict(row) if row else None


def update(conn: sqlite3.Connection, meeting_id: int, values: dict) -> None:
    with conn:
        conn.execute("UPDATE meetings SET name = :name, date = :date, start_time = :start_time, end_time = :end_time "
                     "WHERE id = :id", dict(values, id=meeting_id))


def delete(conn: sqlite3.Connection, meeting_id: int) -> None:
    """F9e: its statuses go along."""
    with conn:
        conn.execute("DELETE FROM meetings WHERE id = ?", (meeting_id,))


def set_students(conn: sqlite3.Connection, meeting_id: int, student_ids: list[int]) -> None:
    """F9c: who takes part; whoever stays keeps the status, whoever goes loses it."""
    have = {r[0] for r in conn.execute("SELECT student_id FROM attendance WHERE meeting_id = ?", (meeting_id,))}
    wanted = set(student_ids)
    with conn:
        conn.executemany("DELETE FROM attendance WHERE meeting_id = ? AND student_id = ?",
                         [(meeting_id, s) for s in have - wanted])
        conn.executemany("INSERT INTO attendance (meeting_id, student_id) VALUES (?, ?)", [(meeting_id, s) for s in wanted - have])


def close(conn: sqlite3.Connection, meeting_id: int, moment: datetime) -> None:
    """F15."""
    with conn:
        conn.execute("UPDATE meetings SET closed_at = ? WHERE id = ?", (moment.isoformat(timespec="seconds"), meeting_id))


def reopen(conn: sqlite3.Connection, meeting_id: int) -> None:
    with conn:
        conn.execute("UPDATE meetings SET closed_at = NULL WHERE id = ?", (meeting_id,))


# The status of a student (F10-F13) ------------------------------------------------------------------

def entries(conn: sqlite3.Connection, meeting_id: int) -> dict[int, dict]:
    """student id -> status, minutes_late, left_early and note."""
    return {r["student_id"]: dict(r) for r in conn.execute("SELECT * FROM attendance WHERE meeting_id = ?", (meeting_id,))}


def minutes_since_start(meeting: dict, moment: datetime) -> int | None:
    """F11: whole minutes since the start, only during the meeting; otherwise None: fill it in yourself."""
    start = datetime.combine(date.fromisoformat(meeting["date"]), time.fromisoformat(meeting["start_time"]))
    end = datetime.combine(start.date(), time.fromisoformat(meeting["end_time"]))
    return min(MAX_MINUTES, max(1, int((moment - start).total_seconds() // 60))) if start <= moment < end else None


def set_status(conn: sqlite3.Connection, meeting: dict, student_id: int, status: str, moment: datetime) -> bool:
    """F10, F11: an empty status clears. Minutes belong to "late" and leaving early to "present"; the
    note stays. False when the status does not exist or the student does not take part."""
    current = entries(conn, meeting["id"]).get(student_id)
    if current is None or (status and status not in STATUS):
        return False
    if (current["status"] or "") == status:
        return True   # the minutes do not run on (F11)
    with conn:
        conn.execute("UPDATE attendance SET status = ?, minutes_late = ?, left_early = 0 WHERE meeting_id = ? AND student_id = ?",
                     (status or None, minutes_since_start(meeting, moment) if status == LATE else None, meeting["id"], student_id))
    return True


def set_minutes(conn: sqlite3.Connection, meeting_id: int, student_id: int, raw: str) -> bool:
    """F11: empty means unknown ("?")."""
    raw = raw.strip()
    if raw and (not raw.isdecimal() or not 0 < int(raw) <= MAX_MINUTES):
        return False
    with conn:
        conn.execute("UPDATE attendance SET minutes_late = ? WHERE meeting_id = ? AND student_id = ? AND status = ?",
                     (int(raw) if raw else None, meeting_id, student_id, LATE))
    return True


def set_left_early(conn: sqlite3.Connection, meeting_id: int, student_id: int, on: bool) -> None:
    with conn:
        conn.execute("UPDATE attendance SET left_early = ? WHERE meeting_id = ? AND student_id = ? AND status = ?",
                     (int(on), meeting_id, student_id, PRESENT))


def set_note(conn: sqlite3.Connection, meeting_id: int, student_id: int, text: str) -> None:
    with conn:
        conn.execute("UPDATE attendance SET note = ? WHERE meeting_id = ? AND student_id = ?",
                     (" ".join(text.split())[:MAX_NOTE], meeting_id, student_id))


def fill_rest(conn: sqlite3.Connection, meeting_id: int, status: str) -> None:
    """F12: everyone without a status."""
    if status in STATUS and status != LATE:
        with conn:
            conn.execute("UPDATE attendance SET status = ? WHERE meeting_id = ? AND status IS NULL", (status, meeting_id))


# Totals (F5, F5a) -------------------------------------------------------------------------------------

def tally(records) -> dict:
    """The number per status, the minutes late, how many are filled in or still empty, and the
    percentage at school: present and late, of everything filled in without study activities."""
    counts = {s["key"]: 0 for s in STATUSES}
    empty = minutes = 0
    for record in records:
        if record["status"] is None:
            empty += 1
            continue
        counts[record["status"]] += 1
        minutes += record["minutes_late"] or 0
    filled = sum(counts.values())
    relevant = filled - counts[STUDY]
    at_school = counts[PRESENT] + counts[LATE]
    return {"counts": counts, "minutes": minutes, "filled": filled, "empty": empty, "total": filled + empty,
            "at_school": at_school, "percentage": percent(at_school, relevant)}


def percent(part: int, whole: int) -> int | None:
    return int(100 * part / whole + 0.5) if whole else None


def minutes_text(minutes: int) -> str:
    """The sum for a whole group: "35m", or from two hours on "17 uur"."""
    return f"{minutes}m" if minutes < 120 else f"{int(minutes / 60 + 0.5)} uur"


# Dates ----------------------------------------------------------------------------------------------------

def long_day(day: date) -> str:
    """'donderdag 10 december 2026'."""
    return f"{DAYS[day.weekday()]} {day.day} {MONTHS[day.month - 1]} {day.year}"


def short_day(day: date) -> str:
    """'do 10 dec'."""
    return f"{DAYS[day.weekday()][:2]} {day.day} {SHORT_MONTHS[day.month - 1]}"


def title(meeting: dict) -> str:
    return f"{meeting['name']}, {short_day(date.fromisoformat(meeting['date']))}"


def periods(conn: sqlite3.Connection, today: date) -> list[dict]:
    """The semesters to choose from: the current period of Instellingen first, then the ones of
    meetings outside it, newest first."""
    start, end, _ = overview.semester_period(conn, today)
    spans = {progress.default_semester_period(date.fromisoformat(r[0])) for r in conn.execute(
        "SELECT DISTINCT date FROM meetings WHERE date < ? OR date > ?", (start.isoformat(), end.isoformat()))}
    return [{"key": s.isoformat(), "start": s, "end": e, "current": i == 0,
             "label": f"Semester {SHORT_MONTHS[s.month - 1]} {s.year}"}
            for i, (s, e) in enumerate([(start, end)] + sorted(spans - {(start, end)}, reverse=True))]


def in_period(conn: sqlite3.Connection, chosen: dict, current: dict) -> list[dict]:
    """The meetings of a semester, in order of time. A meeting in the current period is only there."""
    found = [dict(r) for r in conn.execute("SELECT * FROM meetings WHERE date BETWEEN ? AND ? ORDER BY date, start_time, id",
                                           (chosen["start"].isoformat(), chosen["end"].isoformat()))]
    if chosen is current:
        return found
    return [m for m in found if not current["start"].isoformat() <= m["date"] <= current["end"].isoformat()]


# The page Aanwezigheid ---------------------------------------------------------------------------------------

def today_open(conn: sqlite3.Connection, moment: datetime) -> list[dict]:
    """F7: the meetings of today that are not closed and whose end has not passed, of every group."""
    clock, result = moment.strftime("%H:%M"), []
    for row in conn.execute("SELECT * FROM meetings WHERE date = ? AND closed_at IS NULL AND end_time > ? "
                            "ORDER BY start_time, id", (moment.date().isoformat(), clock)).fetchall():
        result.append(dict(row, begun=row["start_time"] <= clock, tally=tally(entries(conn, row["id"]).values())))
    return result


def planned(conn: sqlite3.Connection, today: date) -> list[dict]:
    """F9d: every meeting after today, of every group."""
    return [dict(r, day=long_day(date.fromisoformat(r["date"]))) for r in conn.execute(
        "SELECT m.*, COUNT(a.status) AS filled FROM meetings m LEFT JOIN attendance a ON a.meeting_id = m.id "
        "WHERE m.date > ? GROUP BY m.id ORDER BY m.date, m.start_time, m.id", (today.isoformat(),))]


def cell_text(student: str, meeting: dict, record: dict, today: date) -> str:
    """F6: what pointing at a box says."""
    day = date.fromisoformat(meeting["date"])
    if record["status"] is None:
        what = "Nog niet geweest" if day > today else "Nog niet ingevuld"
    else:
        what = STATUS[record["status"]]["label"]
        if record["status"] == LATE:
            what += f", {record['minutes_late']} minuten" if record["minutes_late"] else ", aantal minuten onbekend"
        if record["left_early"]:
            what += ", eerder weg"
    lines = [student, f"{short_day(day)}, {meeting['name']} {meeting['start_time']}", what]
    return "\n".join(lines + ([record["note"]] if record["note"] else []))


def table(conn: sqlite3.Connection, user: str | None, group: str, period: dict, current: dict, today: date,
          name: str | None, rows: list[dict] | None = None) -> dict:
    """F3-F6: everything for the table of one group. `name` None chooses the group's own name when it
    has meetings with it (F3b), "" shows every meeting."""
    rows = overview.basic_rows(conn) if rows is None else rows
    students = members(rows, group, user)
    meetings = in_period(conn, period, current)
    records: dict[int, dict[int, dict]] = {m["id"]: {} for m in meetings}   # meeting -> student -> record
    for r in conn.execute("SELECT a.* FROM attendance a JOIN meetings m ON m.id = a.meeting_id WHERE m.date BETWEEN ? AND ?",
                          (period["start"].isoformat(), period["end"].isoformat())):
        if r["meeting_id"] in records:
            records[r["meeting_id"]][r["student_id"]] = dict(r)
    ids = {s["id"] for s in students}
    if group != EVERYONE:
        meetings = [m for m in meetings if ids & records[m["id"]].keys()]
    names = sorted({m["name"] for m in meetings}, key=str.casefold)
    if name is None:
        own = automatic_name(conn, user, group) if group.startswith((overview.TRIBE_PREFIX, overview.GUILD_PREFIX)) else ""
        name = own if own in names else ""
    elif name not in names:
        name = ""
    iso = today.isoformat()
    # F9d: a meeting to come has a column once something is filled in for a student of this group.
    shown = [m for m in meetings if (not name or m["name"] == name)
             and (m["date"] <= iso or any(r["status"] for s, r in records[m["id"]].items() if s in ids))]
    past = [m for m in shown if m["date"] <= iso]

    def keep(student: dict) -> bool:
        mine = [records[m["id"]][student["id"]] for m in shown if student["id"] in records[m["id"]]]
        if is_stopped(student):
            return any(r["status"] for r in mine)   # F16
        return bool(mine) or group != EVERYONE

    students = [s for s in students if keep(s)]
    weeks = _weeks(shown, today)
    for student in students:
        student["tally"] = tally(records[m["id"]][student["id"]] for m in past if student["id"] in records[m["id"]])
        student["cells"] = [[_cell(student, m, records[m["id"]].get(student["id"]), today) for m in week["meetings"]]
                            for week in weeks]
    for week in weeks:
        for m in week["meetings"]:
            m["tally"] = tally(records[m["id"]][s["id"]] for s in students if s["id"] in records[m["id"]])
    return {"students": students, "weeks": weeks, "names": names, "name": name, "count": len(shown), "meetings": len(meetings),
            "tally": tally(records[m["id"]][s["id"]] for m in past for s in students if s["id"] in records[m["id"]])}


def _cell(student: dict, meeting: dict, record: dict | None, today: date) -> dict | None:
    if record is None:
        return None   # did not take part
    status = record["status"]
    if status == LATE:
        text = str(record["minutes_late"] or "?")
    else:
        text = STATUS[status]["letter"] if status else ""
    return {"meeting": meeting["id"], "text": text, "title": cell_text(student["name"], meeting, record, today),
            "kind": status or ("planned" if date.fromisoformat(meeting["date"]) > today else "empty")}


def _weeks(meetings: list[dict], today: date) -> list[dict]:
    """F4, F4a: the meetings per ISO week, each with the texts for the four kinds of headings."""
    weeks: list[dict] = []
    last_month = None
    for m in meetings:
        day = date.fromisoformat(m["date"])
        year, number, _ = day.isocalendar()
        if not weeks or weeks[-1]["key"] != (year, number):
            weeks.append({"key": (year, number), "number": number, "meetings": []})
        month = SHORT_MONTHS[day.month - 1]
        weeks[-1]["meetings"].append(dict(
            m, day=f"{day.day:02d}", weekday=DAYS[day.weekday()][:2], upright=f"{day.day}-{month}",
            month=month if (day.year, day.month) != last_month else "", today=day == today, future=day > today,
            guild=m["group_key"].startswith(overview.GUILD_PREFIX),
            title=f"{long_day(day)}\n{m['name']}, {m['start_time']} – {m['end_time']} · week {number}"))
        last_month = (day.year, day.month)
    return weeks
