"""Evaluatie voorbereiden (spec 039): everything about one review request on one page.

Uses what Verversen and the evidence fetch already stored: received_requests (with the student's
note), evaluations (self-evaluations and assessments with their texts), evidence_items and
evidence_comments. No Portflow calls here. Labels are Dutch: they are shown to the user.
"""

import html
import re
import sqlite3
from datetime import date

from . import lef, review_drafts
from .evaluation_panel import _role, _staff, general_texts
from .evidence import KINDS, _local_day, _nl, safe_html
from .feedback import _remarks as feedback_remarks, _requests as feedback_requests
from .portflow_send import nl_moment
from .progress import own_period
from .requests_to_review import OPEN_STATUSES, waiting_text
from .skills import CATEGORY, NAMES, PRODUCT_SKILLS, SKILLS

_SPAN = re.compile(r"<span\b[^>]*>", re.IGNORECASE)
# The status of a request in words (export, spec 058; the AI, spec 075).
STATUS_TEXT = {"not_started": "open, nog niet begonnen", "in_progress": "open, in behandeling", "scored": "beoordeeld",
               "denied": "geweigerd", "not_scored": "nog niet beoordeeld"}
_DATA_ID = re.compile(r'data-id="(\d+)"')
_DATA_LABEL = re.compile(r'data-label="([^"]*)"')


def mentioned_ids(text: str | None) -> set[int]:
    """F8: the ids of the evidence a text mentions ("@name")."""
    ids = set()
    for tag in _SPAN.findall(text or ""):
        if 'data-mention-type="evidence"' in tag:
            match = _DATA_ID.search(tag)
            if match:
                ids.add(int(match.group(1)))
    return ids


def mentions_in_order(texts: list[str | None]) -> list[tuple[int, str]]:
    """Spec 055, F2: (id, label) of every evidence the texts mention, in the order of first mention."""
    seen, result = set(), []
    for text in texts:
        for tag in _SPAN.findall(text or ""):
            if 'data-mention-type="evidence"' not in tag:
                continue
            match = _DATA_ID.search(tag)
            if not match or int(match.group(1)) in seen:
                continue
            seen.add(int(match.group(1)))
            label = _DATA_LABEL.search(tag)
            result.append((int(match.group(1)), html.unescape(label.group(1)) if label else "Bewijsstuk"))
    return result


def _day(value: str | None) -> date | None:
    try:
        return date.fromisoformat((value or "")[:10])
    except ValueError:
        return None


def _level(value) -> int | None:
    return int(value) if isinstance(value, str) and value.isdigit() else None


def student_of(conn: sqlite3.Connection, request_id: int) -> tuple[sqlite3.Row | None, int | None]:
    """The stored request to the user (or None) and the id of the student in the dashboard (or None)."""
    received = conn.execute("SELECT * FROM received_requests WHERE review_request_id = ?", (request_id,)).fetchone()
    row = conn.execute("SELECT student_id FROM evaluations WHERE review_request_id = ? LIMIT 1", (request_id,)).fetchone()
    if row:
        return received, row["student_id"]
    if received and received["student_portflow_id"] is not None:
        student = conn.execute("SELECT id FROM students WHERE portflow_user_id = ?", (received["student_portflow_id"],)).fetchone()
        return received, student["id"] if student else None
    return received, None


def build(conn: sqlite3.Connection, request_id: int, today: date, start: date, end: date, mention=None) -> dict | None:
    """F1-F12 (spec 055: no previous / next) without the shared parts (progress row, timelines): the request, its skills and per
    skill the self-evaluation, LEF texts, earlier evaluations, evidence and feedback requests.
    mention: (evidence id, label) -> link address, for mentions in texts (F6). None: no such request."""
    received, student_id = student_of(conn, request_id)
    rows = [dict(r) for r in conn.execute("SELECT * FROM evaluations WHERE review_request_id = ? ORDER BY date, id",
                                          (request_id,))]
    if received is None and not rows:
        return None
    student = conn.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone() if student_id else None
    if student is not None:   # spec 083, F4: the student's own period
        start, end = own_period((start, end), student["start_date"], student["end_date"])
    selfs = [r for r in rows if r["kind"] == "self"]
    submitted = _local_day(received["created_at"]) if received and received["created_at"] else None
    submitted = submitted or _day(min((r["date"] for r in selfs or rows if r["date"]), default=""))
    status = (received["status"] if received else None) or next((r["review_request_status"] for r in rows), None)
    codes = [c for c in SKILLS if any(r["skill"] == c for r in rows)]
    student_name = (student["name"] if student else "") or (received["student_name"] if received else "") or "Onbekende student"
    # Spec 037, F9: the general comments of the reviews, and the note of a request to someone else.
    texts = general_texts(conn, student_id, request_id, codes, student_name, mention=mention) \
        if student_id else {"note": None, "general": []}
    note = received["note"] if received else texts["note"]
    mentioned = mentioned_ids(note)
    for r in selfs:
        mentioned |= mentioned_ids(r["text"])
    for g in texts["general"]:
        mentioned |= mentioned_ids(g["raw"])

    request = {
        "id": request_id,
        "title": (received["title"] if received else "") or next((r["review_request_title"] for r in rows
                                                                   if r["review_request_title"]), "") or "Evaluatieverzoek",
        "student": student_name,
        "student_id": student_id,
        "submitted": f"{submitted.day}-{submitted.month}-{submitted.year}" if submitted else "",
        "waiting": waiting_text((today - submitted).days) if submitted else "",
        "to_me": bool(received) and received["status"] in OPEN_STATUSES,
        "open": status not in ("scored", "denied"),
        "note_known": received is not None or note is not None,               # F5: requests to the user; spec 037, F9
        "note_fetched": note is not None,                                     # not yet after the update
        "note": safe_html(note, mention) if note and re.sub(r"<[^>]+>|\s", "", note) else "",
        "general": texts["general"],                                          # spec 037, F9
    }

    # Spec 067, F10: evidence tagged in the note or the student's general comments goes along for every skill
    shared = mentions_in_order([note] + [g["raw"] for g in texts["general"] if g["self"]]) if student_id else []
    skills = [_skill(conn, student_id, code, rows, request_id, start, end, mentioned, mention, shared) for code in codes] \
        if student_id else []

    # Spec 055, F2: the evidence the student mentions, as tabs (note, general comments, then OC ... RE).
    self_texts = [next((r["text"] for r in selfs if r["skill"] == code), None) for code in codes]
    mentions = mentions_in_order([note] + [g["raw"] for g in texts["general"] if g["self"]] + self_texts) \
        if student_id else []
    # F8, F11: the own draft while the request is open to the user; otherwise what the assessors gave.
    editable = request["to_me"] and request["open"]
    draft = review_drafts.load(conn, request_id) if editable else {}
    extras = review_drafts.load_extras(conn, request_id) if editable else \
        {"general": "", "sent_at": None, "submitted_at": None}   # spec 073
    extras["sent_text"] = nl_moment(extras["sent_at"]) if extras["sent_at"] else ""
    extras["submitted_text"] = nl_moment(extras["submitted_at"]) if extras["submitted_at"] else ""   # spec 074, F6

    no_skills = None
    if not codes and received is not None:   # spec 041, F10
        from .requests_to_review import NO_SKILLS, no_skills_reason
        no_skills = NO_SKILLS.get(no_skills_reason(conn, received["student_portflow_id"], received["created_at"]))
    return {"request": request, "skills": skills, "codes": codes, "full_assessment": bool(codes) and set(codes) >= set(SKILLS),
            "no_skills": no_skills, "mentions": mentions, "editable": editable, "draft": draft, "extras": extras}


def _earlier_evaluations(conn, student_id: int, code: str, request_id: int, start: date, end: date,
                         until: date | None, show) -> list[dict]:
    """Spec 075, F1: the earlier evaluations of one skill in the semester, newest first: per other
    request the self-evaluation, the evidence the student mentioned in it or in the note and own general
    comment of that request (as spec 067, F10), and the assessments. An assessment without a request
    is an evaluation of its own. Only those up to `until` (the day of the current self-evaluation)."""
    groups: dict = {}
    for r in conn.execute("SELECT * FROM evaluations WHERE student_id = ? AND skill = ? "
                          "AND (review_request_id IS NULL OR review_request_id != ?) ORDER BY date, id",
                          (student_id, code, request_id)):
        key = ("r", r["review_request_id"]) if r["review_request_id"] is not None else ("e", r["id"])
        groups.setdefault(key, []).append(dict(r))
    result = []
    for (kind, key), rows in groups.items():
        self_row = next((r for r in rows if r["kind"] == "self"), None)
        day = _day(self_row["date"]) if self_row else min((d for r in rows if (d := _day(r["date"]))), default=None)
        if day is None or not start <= day <= end or (until and day > until):
            continue
        texts = [self_row["text"]] if self_row else []
        if kind == "r":
            note = conn.execute("SELECT note FROM request_notes WHERE review_request_id = ? AND student_id = ?",
                                (key, student_id)).fetchone() \
                or conn.execute("SELECT note FROM received_requests WHERE review_request_id = ?", (key,)).fetchone()
            texts.append(note["note"] if note else None)
            texts += [c["text"] for c in conn.execute(
                "SELECT text FROM review_comments WHERE review_request_id = ? AND student_id = ? AND role = 'self'",
                (key, student_id))]
        evidence = []
        for evidence_id, label in mentions_in_order(texts):
            item = conn.execute("SELECT name FROM evidence_items WHERE student_id = ? AND evidence_id = ?",
                                (student_id, evidence_id)).fetchone()
            evidence.append({"id": evidence_id, "name": (item["name"] if item else "") or label or "Bewijsstuk"})
        result.append({
            "request_id": key if kind == "r" else None, "day": day, "date": _nl(day),
            "title": next((r["review_request_title"] for r in rows if r["review_request_title"]), "") or "Evaluatieverzoek",
            "status": STATUS_TEXT.get(rows[0]["review_request_status"] or "", "") if kind == "r" else "",
            "claimed": _level(self_row["level"]) if self_row else None,
            "self_text": self_row["text"] or "" if self_row else None,
            "evidence": evidence, "evidence_ids": {e["id"] for e in evidence},
            "assessments": [show(r) | {"raw": r["text"] or ""} for r in reversed(rows) if r["kind"] == "assessed"]})
    result.sort(key=lambda p: p["day"], reverse=True)
    return result


def _skill(conn, student_id: int, code: str, rows: list[dict], request_id: int, start: date, end: date,
           mentioned: set[int], mention, shared: list[tuple[int, str]] = ()) -> dict:
    staff = _staff(conn)
    own = [r for r in rows if r["skill"] == code]
    self_row = next((r for r in own if r["kind"] == "self"), None)
    assessed_here = [r for r in own if r["kind"] == "assessed"]
    earlier = [dict(r) for r in conn.execute(
        "SELECT * FROM evaluations WHERE student_id = ? AND skill = ? AND kind = 'assessed' "
        "AND (review_request_id IS NULL OR review_request_id != ?) ORDER BY date DESC, id DESC",
        (student_id, code, request_id))]
    levels = [lv for lv in (_level(r["level"]) for r in earlier) if lv is not None]
    current = max(levels) if levels else None
    claimed = _level(self_row["level"]) if self_row else None
    last_assessed = _day(earlier[0]["date"]) if earlier else None

    def show(r):
        return {"author": r["assessor"] or "Onbekend", "role": _role(r["assessor"], code, staff), "level": r["level"],
                "date": _nl(_day(r["date"])), "title": r["review_request_title"] or "",
                "text": safe_html(r["text"] or "", mention)}

    previous = _earlier_evaluations(conn, student_id, code, request_id, start, end,
                                    _day(self_row["date"]) if self_row else None, show)   # spec 075, F1

    evidence, ids = [], []
    for item in conn.execute("SELECT * FROM evidence_items WHERE student_id = ? ORDER BY created_at DESC, evidence_id DESC",
                             (student_id,)):
        if code not in (item["skills"] or "").split(","):
            continue
        created, updated = _local_day(item["created_at"]), _local_day(item["updated_at"])
        if not any(d and start <= d <= end for d in (created, updated)):
            continue
        newest = max(d for d in (created, updated) if d)
        evidence.append({"id": item["evidence_id"], "name": item["name"] or "Bewijsstuk",
                         "kind": KINDS.get(item["kind"], item["kind"] or "onbekend"), "raw_kind": item["kind"] or "",
                         "collections": item["collections"] or "", "created": _nl(created),
                         "updated": _nl(updated) if updated and updated != created else "",
                         "new": bool(last_assessed and newest > last_assessed),     # F8
                         "mentioned": item["evidence_id"] in mentioned, "requests": 0, "replies": 0, "remarks": 0})
        ids.append(item["evidence_id"])

    by_evidence = {e["id"]: e for e in evidence}
    threads = []
    # F12; spec 043, F4: the feedback requests and the remarks on this evidence, in the period
    for r in feedback_requests(conn, student_id, start, end) + feedback_remarks(conn, student_id, start, end):
        item = by_evidence.get(r["evidence_id"])
        if item is None:
            continue
        is_request = r["kind"] == "feedback_request"
        if is_request:
            item["requests"] += 1
            item["replies"] += len(r["from_others"])
        else:
            item["remarks"] += 1
        threads.append({"id": r["comment_id"], "evidence": item["name"], "author": r["author_name"] or "Onbekend",
                        "date": _nl(r["day"]), "replies": len(r["from_others"]), "is_request": is_request,
                        "role": r["role"], "sort": (r["created_at"], r["comment_id"]),
                        "roles": sorted({reply["role"] for reply in r["from_others"]})})
    threads.sort(key=lambda t: t["sort"], reverse=True)   # newest first

    # Spec 067, F10: for the AI only the evidence the student tags (@) in the self-evaluation of this
    # skill or in the general note and comments, with all feedback on it (whenever it was written).
    tagged = {}
    for evidence_id, label in mentions_in_order([self_row["text"] if self_row else None]) + list(shared):
        if evidence_id in tagged:
            continue
        item = conn.execute("SELECT * FROM evidence_items WHERE student_id = ? AND evidence_id = ?",
                            (student_id, evidence_id)).fetchone()
        created = _local_day(item["created_at"]) if item else None
        tagged[evidence_id] = {"id": evidence_id, "name": (item["name"] if item else "") or label or "Bewijsstuk",
                               "kind": KINDS.get(item["kind"], item["kind"] or "onbekend") if item else "onbekend",
                               "raw_kind": (item["kind"] or "") if item else "",
                               "created": _nl(created) if created else "onbekend"}
        # Spec 075, F2: mentioned before at an earlier evaluation of this skill, and changed since?
        uses = [p for p in previous if p["request_id"] is not None and evidence_id in p["evidence_ids"]]
        if uses:
            last = max(p["day"] for p in uses)
            changed = _local_day(item["updated_at"]) if item and item["updated_at"] else None
            tagged[evidence_id]["used_before"] = [{"title": p["title"], "date": p["date"]} for p in uses]
            tagged[evidence_id]["changed_after"] = _nl(changed) if changed and changed > last else ""
    tagged_threads = sorted(
        ({"id": r["comment_id"], "is_request": r["kind"] == "feedback_request", "replies": len(r["from_others"]),
          "sort": (r["created_at"], r["comment_id"])}
         for r in feedback_requests(conn, student_id, None, None) + feedback_remarks(conn, student_id)
         if r["evidence_id"] in tagged), key=lambda t: t["sort"], reverse=True)

    return {
        "code": code, "name": NAMES[code], "category": CATEGORY[code],
        "assessor": "gildemeester" if code in PRODUCT_SKILLS else "coach",
        "current": current, "claimed": claimed,
        "self_text": safe_html(self_row["text"] or "", mention) if self_row and self_row["text"] else "",
        "self_date": _nl(_day(self_row["date"])) if self_row else "",
        "assessed_here": [show(r) for r in assessed_here],
        "earlier": [show(r) for r in earlier],
        # Spec 067, F8: for the AI only the earlier assessments of the current semester
        "earlier_in_period": [show(r) for r in earlier if (d := _day(r["date"])) and start <= d <= end],
        "earlier_evaluations": previous,   # spec 075, F1: for the AI, whole evaluations
        "last_assessed": _nl(last_assessed) if last_assessed else "",
        "lef_claimed": lef.level_text(code, claimed),
        "lef_current": lef.level_text(code, current) if current != claimed else None,
        "lef_levels": {level: lef.level_text(code, level) for level in range(1, 5)},   # spec 055, F5
        "tagged_evidence": list(tagged.values()), "tagged_threads": tagged_threads,   # spec 067, F10
        "evidence": evidence, "threads": threads, "thread_ids": ",".join(str(t["id"]) for t in threads),
        "request_count": sum(1 for t in threads if t["is_request"]),
        "remark_count": sum(1 for t in threads if not t["is_request"]),
    }
