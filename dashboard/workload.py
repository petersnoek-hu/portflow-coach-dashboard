"""Mijn werkvoorraad (spec 057): per week of the semester period how many review requests to the
user came in and how many were assessed, and per day how many were still open.

Only requests to the user (received_requests), one per request, whatever the choice "wie". No
Portflow calls. Labels are Dutch: they are shown to the user.
"""

import math
import sqlite3
from datetime import date, timedelta

from .evidence import _local_day
from .progress import name_key
from .requests_to_review import OPEN_STATUSES
from .timeline import SWARM_WIDTH

HEIGHT = 200          # of the plot in the SVG viewBox (above and below the zero line together)
LABELS = 34           # room below for the week labels, as the beeswarm


def _day(value: str | None) -> date | None:
    try:
        return date.fromisoformat((value or "")[:10])
    except ValueError:
        return None


def assessed_day(conn: sqlite3.Connection, request_id: int, user_name: str | None) -> date | None:
    """F2: when a request was assessed: the assessment in that request (the user's own first),
    otherwise the general comment of an assessor. None if unknown."""
    rows = conn.execute("SELECT date, assessor FROM evaluations WHERE kind = 'assessed' AND review_request_id = ? "
                        "AND date != ''", (request_id,)).fetchall()
    own = [r for r in rows if user_name and name_key(r["assessor"]) == name_key(user_name)]
    days = [_day(r["date"]) for r in own or rows]
    if not any(days):
        comments = conn.execute("SELECT date, author FROM review_comments WHERE review_request_id = ? AND role != 'self'",
                                (request_id,)).fetchall()
        own = [r for r in comments if user_name and name_key(r["author"]) == name_key(user_name)]
        days = [_local_day(r["date"]) for r in own or comments]
    days = [d for d in days if d]
    return max(days) if days else None


def _requests(conn: sqlite3.Connection, user_name: str | None) -> list[tuple[date, date | None]]:
    """F2: (handed in, assessed or None while open) per request to the user. A finished request
    without a known date is left out: it is never open and never assessed."""
    result = []
    for r in conn.execute("SELECT review_request_id, status, created_at FROM received_requests"):
        created = _local_day(r["created_at"])
        if created is None:
            continue
        if r["status"] in OPEN_STATUSES:
            done = None
        else:
            done = assessed_day(conn, r["review_request_id"], user_name) if r["status"] != "denied" else None
            if done is None:
                continue
        result.append((created, done))
    return result


def _open_on(requests: list[tuple[date, date | None]], day: date) -> int:
    return sum(1 for created, done in requests if created <= day and (done is None or done > day))


def weeks(conn: sqlite3.Connection, start: date, end: date, today: date, user_name: str | None = None) -> dict:
    """F2: per week (Monday to Sunday, as the beeswarm) the requests in and assessed, and open at
    the end of the week (for the hover; None for weeks after today); and the open ones per day from
    the start of the period up to today (the black line)."""
    requests = _requests(conn, user_name)
    first = start - timedelta(days=start.weekday())
    result = [{"number": i + 1, "monday": first + timedelta(weeks=i), "in": 0, "assessed": 0, "open": None}
              for i in range((end - first).days // 7 + 1)]
    for week in result:
        sunday = week["monday"] + timedelta(days=6)
        week["sunday"] = sunday
        for created, done in requests:
            if week["monday"] <= created <= sunday and start <= created <= end:
                week["in"] += 1
            if done and week["monday"] <= done <= sunday and start <= done <= end:
                week["assessed"] += 1
        if week["monday"] <= today:
            week["open"] = _open_on(requests, min(sunday, today))
    days = [start + timedelta(days=i) for i in range((min(end, today) - start).days + 1)]
    return {"weeks": result, "first": first, "daily_open": [(day, _open_on(requests, day)) for day in days]}


def chart(data: dict) -> dict:
    """F3: the SVG geometry: green area above the zero line (in, per week), red below (assessed,
    per week), black line for open (per day). The same scale above and below, each part as high as
    it needs (the zero line is not in the middle); x as the beeswarm."""
    weeks_ = data["weeks"]
    if not weeks_:
        return {}
    week_width = SWARM_WIDTH / len(weeks_)
    day_width = week_width / 7
    daily = data["daily_open"]
    # F3: the same scale above and below, but each part only as high as it needs to be
    up = max([w["in"] for w in weeks_] + [n for _, n in daily] + [1])
    down = max([w["assessed"] for w in weeks_] + [0])
    step = next(s for s in (1, 2, 5, 10, 20, 50, 100, 200, 500) if max(up, down) / s <= 4)
    up, down = math.ceil(up / step) * step, math.ceil(down / step) * step
    scale = HEIGHT / (up + down)
    half = round(up * scale, 2)          # the zero line
    plot_height = HEIGHT
    def x(i):
        return round((i + 0.5) * week_width, 2)

    def area(values, sign):
        points = [f"{x(i)},{round(half - sign * v * scale, 2)}" for i, v in enumerate(values)]
        return f"{x(0)},{half} " + " ".join(points) + f" {x(len(values) - 1)},{half}"

    line = [f"{round(((day - data['first']).days + 0.5) * day_width, 2)},{round(half - n * scale, 2)}" for day, n in daily]
    for i, w in enumerate(weeks_):
        w["x"] = round(i * week_width, 2)
        w["width"] = round(week_width, 2)
    ticks = [{"value": v, "y": round(half - v * scale, 2)} for v in range(step, up + 1, step)] \
        + [{"value": v, "y": round(half + v * scale, 2)} for v in range(step, down + 1, step)]
    return {"width": SWARM_WIDTH, "plot_height": plot_height, "height": plot_height + LABELS, "zero": half,
            "in_area": area([w["in"] for w in weeks_], 1), "assessed_area": area([w["assessed"] for w in weeks_], -1),
            "open_line": " ".join(line), "ticks": ticks, "weeks": weeks_,
            "any": any(w["in"] or w["assessed"] for w in weeks_) or any(n for _, n in daily)}
