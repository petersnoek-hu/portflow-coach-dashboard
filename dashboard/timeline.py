"""The timeline of evaluations on the page Evaluaties (spec 029): per week of the semester
period the achieved and the handed-in, not yet assessed evaluations; since spec 056 shown there
as a beeswarm (swarm), one dot per evaluation.

Which evaluations count is decided by progress.py (via overview.student_rows); this module
only puts them in weeks. Labels are Dutch: they are shown to the user.
"""

import bisect
import json
import math
import sqlite3
from datetime import date, timedelta

from .progress import panel_args
from .requests_to_review import OPEN_STATUSES, waiting_text
from .skills import CATEGORY, NAMES, SKILLS

# Spec 051: the kinds in the week charts that can be switched off, one choice for every chart.
S_HIDDEN_KINDS = "week_chart_hidden"
WEEK_KINDS = [("achieved", "behaald"), ("pending_other", "ingediend bij collega (?)"), ("pending", "ingediend bij mij (?)")]
MONTHS = ["januari", "februari", "maart", "april", "mei", "juni", "juli",
          "augustus", "september", "oktober", "november", "december"]


def long_date(day: date) -> str:
    """'1 september 2026'."""
    return f"{day.day} {MONTHS[day.month - 1]} {day.year}"


def _day(value: str) -> date | None:
    try:
        return date.fromisoformat((value or "")[:10])
    except ValueError:
        return None


# Spec 056: the evaluations as a beeswarm (one dot per evaluation, on the day it was handed in) ---

SWARM_WIDTH = 1000      # the width of the SVG viewBox; the SVG scales to the card
SWARM_RADIUS = 5
SWARM_GAP = 1           # room between two dots
SWARM_LABELS = 34       # room below the swarm for the week labels
_CATEGORY_ORDER = {"product": 0, "social": 1, "personal": 2}


def _place(dots: list[dict]) -> None:
    """Gives every dot (with 'x', sorted on x) a 'y' as close to the middle line as possible
    without touching an earlier dot: the classic beeswarm, deterministic."""
    distance = 2 * SWARM_RADIUS + SWARM_GAP
    placed: list[dict] = []
    for dot in dots:
        placed = [p for p in placed if dot["x"] - p["x"] < distance]   # only the neighbours matter
        placed.sort(key=lambda p: p["y"])
        ys = [p["y"] for p in placed]
        candidates = {0.0}
        for p in placed:
            dy = math.sqrt(max(distance ** 2 - (dot["x"] - p["x"]) ** 2, 0.0))
            candidates.update((p["y"] + dy, p["y"] - dy))
        for y in sorted(candidates, key=lambda c: (abs(c), c)):
            # only the neighbours less than `distance` above or below can touch
            low, high = bisect.bisect_left(ys, y - distance), bisect.bisect_right(ys, y + distance)
            if all((dot["x"] - p["x"]) ** 2 + (y - p["y"]) ** 2 >= distance ** 2 - 1e-6 for p in placed[low:high]):
                dot["y"] = y
                break
        placed.append(dot)


def swarm(rows: list[dict], start: date, end: date, hidden: list[str] | tuple = (), href=None) -> dict:
    """F1-F4: the dots of the chosen students, with the same evaluations and the same day of
    handing in as before (spec 029, F3, F3a; progress.py decides what counts). `href`: request id -> address of its page.
    Returns the weeks (for the grid and labels), the dots with x and y in viewBox units, the
    height of the viewBox and 'all' (every dot, also of hidden kinds; spec 051, F3)."""
    first = start - timedelta(days=start.weekday())
    weeks = (end - first).days // 7 + 1
    days = weeks * 7
    day_width = SWARM_WIDTH / days
    found: list[dict] = []

    def add(value: str, code: str, kind: str, tip: str, request_id, student_id: int) -> None:
        day = _day(value)
        if day is None or not start <= day <= end:
            return
        found.append({"kind": kind, "category": CATEGORY[code], "tip": tip, "day": day, "student": student_id,   # F6
                      "x": round(((day - first).days + 0.5) * day_width, 2),
                      "href": href(request_id) if href and request_id is not None else None})

    for row in rows:
        cells = row["progress"].cells
        for code in SKILLS:
            for evaluation in cells[code].evaluations:
                handed_in, assessed = _day(evaluation.submitted), _day(evaluation.date)
                tip = f"{row['name']} · {code} {NAMES[code]} · niveau {evaluation.level} · ingediend {_nl_date(handed_in or assessed)}"
                if assessed and assessed != handed_in:
                    tip += f", beoordeeld {_nl_date(assessed)}"
                if evaluation.assessor:
                    tip += f" door {evaluation.assessor}"
                add(evaluation.submitted or evaluation.date, code, "achieved", tip, evaluation.request_id, row["id"])
            pending = cells[code].pending   # a full assessment has none (voortgangsregels.md#openstaand)
            if pending:
                tip = (f"{row['name']} · {code} {NAMES[code]} · ? · {pending.submitted_to} "
                       f"{_nl_date(_day(pending.date))}, nog niet beoordeeld" + (f" ({pending.title})" if pending.title else ""))
                add(pending.date, code, "pending" if pending.to_me else "pending_other", tip, pending.request_id, row["id"])

    dots = [d for d in found if d["kind"] not in hidden]
    dots.sort(key=lambda d: (d["day"], _CATEGORY_ORDER[d["category"]], d["tip"]))   # F2: the groups together
    _place(dots)
    half = max((abs(d["y"]) for d in dots), default=0) + SWARM_RADIUS + 4
    for d in dots:
        d["y"] = round(half + d["y"], 2)
    return {"weeks": [{"number": i + 1, "monday": first + timedelta(weeks=i), "x": round(i * 7 * day_width, 2)}
                      for i in range(weeks)],
            "dots": dots, "all": len(found), "plot_height": round(2 * half, 2),
            "height": round(2 * half + SWARM_LABELS, 2), "width": SWARM_WIDTH, "radius": SWARM_RADIUS}


# Spec 051: which kinds the week charts show ----------------------------------------------------

def hidden_kinds(conn: sqlite3.Connection) -> list[str]:
    """F4: the kinds switched off, the same for every week chart."""
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (S_HIDDEN_KINDS,)).fetchone()
    try:
        saved = json.loads(row["value"]) if row and row["value"] else []
    except ValueError:
        saved = []
    return [kind for kind, _ in WEEK_KINDS if isinstance(saved, list) and kind in saved]


def save_shown_kinds(conn: sqlite3.Connection, shown: list[str]) -> None:
    """F4, F5: keep the kinds that are not ticked."""
    with conn:
        conn.execute("INSERT INTO settings (key, value) VALUES (?, ?) "
                     "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                     (S_HIDDEN_KINDS, json.dumps([kind for kind, _ in WEEK_KINDS if kind not in shown])))


# One student (spec 032) ------------------------------------------------------------------------------

def _nl_date(day: date | None) -> str:
    return f"{day.day}-{day.month}-{day.year}" if day else "datum onbekend"


def student_weeks(row: dict, start: date, end: date, hidden: list[str] | tuple = ()) -> list[dict]:
    """F3: the weeks of the period with a block per evaluation: achieved first (in skill order),
    then handed in and not yet assessed, sent to a colleague (purple) below those sent to me.
    The same rules as swarm (week of handing in). Spec 051: hidden kinds have no blocks;
    'all' counts every block."""
    first = start - timedelta(days=start.weekday())
    weeks = [{"number": i + 1, "monday": first + timedelta(weeks=i), "achieved": [], "pending_other": [], "pending": []}
             for i in range((end - first).days // 7 + 1)]

    def week_of(value: str):
        day = _day(value)
        return weeks[(day - first).days // 7] if day is not None and start <= day <= end else None

    cells = row["progress"].cells
    for code in SKILLS:
        for evaluation in cells[code].evaluations:
            week = week_of(evaluation.submitted or evaluation.date)
            if week is not None:
                handed_in, assessed = _day(evaluation.submitted), _day(evaluation.date)
                tip = f"{NAMES[code]}: niveau {evaluation.level}, ingediend {_nl_date(handed_in)}"
                if assessed and assessed != handed_in:
                    tip += f", beoordeeld {_nl_date(assessed)}"
                if evaluation.assessor:
                    tip += f" door {evaluation.assessor}"
                week["achieved"].append({"code": code, "label": f"{code} {evaluation.level}",
                                         "category": CATEGORY[code], "tip": tip,
                                         "panel": panel_args([evaluation])})   # spec 037, F3
        pending = cells[code].pending
        if pending:   # spec 046, F7: sent to a colleague is purple again (2026-12-02)
            week = week_of(pending.date)
            if week is not None:
                kind = "pending" if pending.to_me else "pending_other"
                week[kind].append({"code": code, "label": f"{code} ?", "category": kind,   # spec 046, F11
                                        "tip": f"{NAMES[code]}: {pending.submitted_to} {_nl_date(_day(pending.date))}, nog niet beoordeeld"
                                               + (f" ({pending.title})" if pending.title else ""),
                                        "panel": panel_args([], pending)})
    for week in weeks:
        week["sunday"] = week["monday"] + timedelta(days=6)
        week["all"] = len(week["achieved"]) + len(week["pending_other"]) + len(week["pending"])
        for kind in hidden:
            week[kind] = []
        week["blocks"] = week["achieved"] + week["pending_other"] + week["pending"]   # bottom to top
    return weeks


def student_open_requests(conn: sqlite3.Connection, row: dict, today: date) -> list[dict]:
    """F4: the open requests of the student, one per request, oldest first; "aan jou" for the ones
    sent to the user (spec 030)."""
    to_me = {r[0] for r in conn.execute(
        "SELECT review_request_id FROM received_requests WHERE status IN (?, ?)", OPEN_STATUSES)}
    grouped: dict = {}
    progress = row["progress"]
    for code in SKILLS:
        pending = progress.cells[code].pending
        if pending:
            key = pending.request_id if pending.request_id is not None else (pending.title, pending.date)
            item = grouped.setdefault(key, {"request_id": pending.request_id, "title": pending.title,
                                            "date": pending.date, "skills": [], "full_assessment": False})
            item["skills"].append(code)
    for full in progress.full_requests:
        grouped[full.request_id] = {"request_id": full.request_id, "title": full.title, "date": full.date,
                                    "skills": [], "full_assessment": True}
    result = []
    for item in grouped.values():
        day = _day(item["date"])
        result.append(dict(item, title=item["title"] or "Evaluatieverzoek", submitted=day,
                           submitted_text=_nl_date(day) if day else "",
                           waiting=waiting_text((today - day).days) if day else "",
                           to_me=item["request_id"] in to_me))
    return sorted(result, key=lambda r: (r["date"] or "~", r["title"]))


def student_assessed_requests(conn: sqlite3.Connection, student_id: int, start: date, end: date) -> list[dict]:
    """Spec 032, F7: the review requests of the student assessed in the period, newest assessment
    first; per skill the level, who and when. Assessments of an excluded assessor stay hidden
    (voortgangsregels.md#welke-evaluaties-tellen); one that does not count otherwise (no level, or
    the request not scored as a whole) is shown with "telt niet mee"."""
    from .portflow_connection import S_USER_NAME
    from .progress import _counts, normalize_name
    excluded = {r[0] for r in conn.execute("SELECT name_key FROM excluded_assessors")}
    me = normalize_name(next((r[0] for r in conn.execute("SELECT value FROM settings WHERE key = ?", (S_USER_NAME,))), ""))
    rows = [dict(r) for r in conn.execute(
        "SELECT * FROM evaluations WHERE student_id = ? AND review_request_id IS NOT NULL ORDER BY date, id", (student_id,))]
    submitted = {}
    for r in rows:
        if r["kind"] == "self" and r["date"]:
            submitted.setdefault(r["review_request_id"], r["date"])
    grouped: dict[int, dict] = {}
    for r in rows:
        if r["kind"] != "assessed" or r["skill"] not in SKILLS or normalize_name(r["assessor"]) in excluded:
            continue
        day = _day(r["date"] or "")
        if day is None or not start <= day <= end:
            continue
        item = grouped.setdefault(r["review_request_id"], {
            "request_id": r["review_request_id"], "title": r["review_request_title"] or "Evaluatieverzoek",
            "skills": {}, "assessed": day})
        item["assessed"] = max(item["assessed"], day)
        item["skills"][r["skill"]] = {
            "code": r["skill"], "level": r["level"] if r["level"] not in (None, "") else None,
            "assessor": r["assessor"] or "Onbekend", "by_me": bool(me) and normalize_name(r["assessor"]) == me,
            "counts": _counts(r, excluded, start, end)}
    result = []
    for item in grouped.values():
        skills = [item["skills"][c] for c in SKILLS if c in item["skills"]]
        sent = _day(submitted.get(item["request_id"]) or "")
        result.append({
            "request_id": item["request_id"], "title": item["title"], "skills": skills,
            "full_assessment": len(skills) == len(SKILLS),
            "assessors": list(dict.fromkeys(s["assessor"] for s in skills)),
            "by_me": any(s["by_me"] for s in skills),
            "assessed": item["assessed"], "assessed_text": _nl_date(item["assessed"]),
            "submitted_text": _nl_date(sent) if sent else ""})
    return sorted(result, key=lambda r: (r["assessed"], r["request_id"]), reverse=True)
