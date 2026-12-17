"""The progress rules of docs/voortgangsregels.md, in one place and without any HTML.

Input: rows of the `evaluations` table (dicts), the names of excluded assessors
(spec 019, F12) and the semester period. Output: per student the
cells OC … RE, the full-assessment marker and the signals (spec 001, F6-F12, F18).
"""

import json
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date

from .skills import COACH_SKILLS, PRODUCT_SKILLS, SKILLS

COUNTED_EXCLUDED_STATUSES = {"not_scored"}       # request not yet scored as a whole (console app)
NOT_PENDING_STATUSES = {"scored", "denied"}


def normalize_name(name: str | None) -> str:
    """Compare names without case and extra spaces."""
    return " ".join((name or "").split()).casefold()


def name_key(name: str | None) -> str:
    """Compare person names without case, extra spaces and accents ("André" = "Andre").
    Used by the Excel import (spec 013) and linking to Portflow (spec 015)."""
    decomposed = unicodedata.normalize("NFKD", normalize_name(name))
    return "".join(c for c in decomposed if not unicodedata.combining(c))


# Semester period (spec 001, F22) ----------------------------------------------------------

def default_semester_period(today: date) -> tuple[date, date]:
    """The running semester: 1 September - 31 January, or 1 February - 31 August."""
    if today.month >= 9:
        return date(today.year, 9, 1), date(today.year + 1, 1, 31)
    if today.month == 1:
        return date(today.year - 1, 9, 1), date(today.year, 1, 31)
    return date(today.year, 2, 1), date(today.year, 8, 31)


def own_period(period: tuple[date, date], start_date: str | None = None,
               end_date: str | None = None) -> tuple[date, date]:
    """Spec 083, F3: the period of one student: his own start and end date (gegevensmodel.md),
    otherwise those of the semester period. The start may lie after the end: an empty period."""
    start, end = period
    for value, index in ((start_date, 0), (end_date, 1)):
        if value:
            try:
                own = date.fromisoformat(str(value)[:10])
            except ValueError:
                continue
            start, end = (own, end) if index == 0 else (start, own)
    return start, end


def in_period(day: str, start: date, end: date) -> bool:
    """An evaluation without a recognisable date counts (voortgangsregels.md, rule 3)."""
    if not day:
        return True
    try:
        moment = date.fromisoformat(day[:10])
    except ValueError:
        return True
    return start <= moment <= end


# Cells ------------------------------------------------------------------------------------

@dataclass
class Evaluation:
    level: str
    date: str
    assessor: str | None
    submitted: str = ""   # when the student handed it in: the self-evaluation of the same request (spec 029, F3a)
    request_id: int | None = None   # spec 037: to open the whole request in the side panel
    row_id: int | None = None       # spec 037: for an evaluation without a request


@dataclass
class Pending:
    title: str | None
    date: str
    request_id: int | None = None   # spec 032, F4: to group the open skills per request
    to_me: bool = True              # spec 046, F1: sent to the user (blue) or to a colleague (purple)
    reviewers: list[str] = field(default_factory=list)   # spec 046, F11: who it still waits for ("jou" = the user)

    @property
    def submitted_to(self) -> str:
        """Spec 046, F3, F11: 'ingediend bij Ruben de Haan', 'ingediend bij jou en Ruben de Haan', or without
        names 'ingediend bij jou' / 'ingediend bij een collega'."""
        if self.reviewers:
            names = self.reviewers
            return "ingediend bij " + (names[0] if len(names) == 1 else ", ".join(names[:-1]) + " en " + names[-1])
        return "ingediend bij jou" if self.to_me else "ingediend bij een collega"

    @property
    def kind(self) -> str:
        """Spec 046: the legend item of this open evaluation: 'pending' (to me) or 'pending_other'."""
        return "pending" if self.to_me else "pending_other"


def panel_args(evaluations: list[Evaluation], pending: Pending | None = None) -> dict | None:
    """Spec 037: 'verzoeken' (request ids) and 'losse' (evaluation ids without a request)."""
    requests, loose = [], []
    for e in evaluations:
        if e.request_id is not None:
            requests.append(e.request_id)
        elif e.row_id is not None:
            loose.append(e.row_id)
    if pending and pending.request_id is not None:
        requests.append(pending.request_id)
    args = {}
    if requests:
        args["verzoeken"] = ",".join(str(i) for i in dict.fromkeys(requests))
    if loose:
        args["losse"] = ",".join(str(i) for i in dict.fromkeys(loose))
    return args or None


@dataclass
class Cell:
    skill: str
    evaluations: list[Evaluation] = field(default_factory=list)
    # Spec 044, F4-F6: every assessment in the period, also without a level (HCAI: start, 1 or 2),
    # in order of date: the peilmomenten. Only for showing; what counts stays `evaluations`.
    moments: list[Evaluation] = field(default_factory=list)
    pending: Pending | None = None
    no_access: bool = False
    early_semester: bool = False     # semester 1, 2 or unknown: an empty cell is grey

    @property
    def count(self) -> int:
        return len(self.evaluations)

    @property
    def highest(self) -> int:
        levels = [int(e.level) for e in self.evaluations if e.level.isdigit()]
        return max(levels) if levels else -1

    @property
    def text(self) -> str:
        """voortgangsregels.md#weergave-per-vaardigheid: '-/-', '', '0', '1/2', '1/?', 'n/b'."""
        if self.no_access:
            return "n/b"
        parts = [e.level for e in self.evaluations]
        if self.pending:
            parts.append("?")
        if parts:
            return "/".join(parts)
        return "" if self.early_semester else "-/-"

    @property
    def colour(self) -> str:
        """F7: by number of counted evaluations; 'grey' for an empty early-semester cell."""
        if self.no_access:
            return "na"
        if self.count >= 2:
            return "n2"
        if self.count == 1:
            return "n1"
        return "grey" if self.early_semester else "n0"

    @property
    def slots(self) -> list[dict]:
        """Spec 044, F4: the cell in the scheme HCAI: per peilmoment a place, at least three (four or
        more when there were more); a place has `kind` pm1 ... pm4 (a fifth or later: pm4), 'pending'
        (the open request, on the next free place) or 'empty', and the text to show."""
        result = [{"kind": f"pm{min(i, 4)}", "text": m.level if m.level not in (None, "") else "–",
                   "level": m.level or "", "moment": i, "date": m.date, "assessor": m.assessor}
                  for i, m in enumerate(self.moments, start=1)]
        if self.pending:
            result.append({"kind": "pending", "text": "?", "moment": len(result) + 1})
        while len(result) < 3:
            result.append({"kind": "empty", "text": "", "moment": len(result) + 1})
        return result

    @property
    def panel(self) -> dict | None:
        """Spec 037, F3: the arguments of the side panel for this cell: the requests of its evaluations
        (and of the open one), and loose evaluations without a request. None for an empty cell."""
        return panel_args(self.evaluations or self.moments, self.pending)

    @property
    def sort_key(self) -> tuple[int, int]:
        """F18: number of evaluations, then the highest level."""
        return (self.count, self.highest)


@dataclass
class Progress:
    cells: dict[str, Cell]
    full_assessment: bool = False
    full_requests: list[Pending] = field(default_factory=list)   # spec 032, F4: the open full assessments
    signals: list[tuple[str, str]] = field(default_factory=list)   # (colour, label)


def full_assessment_requests(rows: list[dict]) -> set[int]:
    """voortgangsregels.md#assessment, spec 059: the requests in which the student hands in all
    ten skills (the self-assessment). Every row of the request counts, self-evaluation or not;
    professional tasks do not."""
    found: dict[int, set[str]] = {}
    for row in rows:
        if row.get("review_request_id") is not None and row.get("skill") in SKILLS:
            found.setdefault(row["review_request_id"], set()).add(row["skill"])
    return {rid for rid, skills in found.items() if skills >= set(SKILLS)}


def not_counted_reason(row: dict, excluded: set[str], start: date, end: date,
                       full_requests: set[int] = frozenset()) -> str | None:
    """voortgangsregels.md#welke-evaluaties-tellen: None when the row counts, otherwise why not
    (Dutch, shown as "telt niet mee: …" in the export, spec 054, F8). `excluded`: normalized names;
    `full_requests`: the self-assessments of the student (`full_assessment_requests`, spec 059)."""
    if row["kind"] != "assessed":
        return "zelfevaluatie"
    if row["skill"] not in SKILLS:
        return "geen vaardigheid"
    if row.get("level") in (None, ""):
        return "zonder niveau"
    if row.get("review_request_status") in COUNTED_EXCLUDED_STATUSES:
        return "verzoek nog niet afgerond"
    if normalize_name(row.get("assessor")) in excluded:   # spec 019, F10, F12
        return "uitgesloten beoordelaar"
    if not in_period(row.get("date") or "", start, end):
        return "buiten de periode"
    if row.get("review_request_id") is not None and row["review_request_id"] in full_requests:
        return "zelfassessment"
    return None


def _counts(row: dict, excluded: set[str], start: date, end: date, full_requests: set[int] = frozenset()) -> bool:
    """voortgangsregels.md#welke-evaluaties-tellen: all five conditions."""
    return not_counted_reason(row, excluded, start, end, full_requests) is None


def _is_moment(row: dict, excluded: set[str], start: date, end: date, full_requests: set[int] = frozenset()) -> bool:
    """Spec 044, F4-F6: a peilmoment (scheme HCAI): like `_counts`, but a level is not needed."""
    return _counts(dict(row, level=row.get("level") or "-"), excluded, start, end, full_requests)


def reviewer_names(row: dict, user_name: str | None) -> list[str]:
    """Spec 046, F11: the stored names an open request still waits for, the user as "jou" (first)."""
    try:
        names = json.loads(row.get("open_reviewers") or "[]")
    except ValueError:
        return []
    names = [n for n in names if isinstance(n, str) and n.strip()] if isinstance(names, list) else []
    me = normalize_name(user_name)
    mine = [n for n in names if me and normalize_name(n) == me]
    return (["jou"] if mine else []) + [n for n in names if n not in mine]


def sent_to_me(request_id: int | None, requests_to_me: set[int] | None) -> bool:
    """Spec 046, F1: an open evaluation is sent to the user when its request is among the requests
    to the user that Verversen fetched; otherwise it lies with a colleague. Never fetched (None):
    to the user, as before."""
    return requests_to_me is None or request_id in requests_to_me


def student_progress(
    rows: list[dict],
    *,
    semester: int | None,
    excluded_assessors: set[str] = frozenset(),
    period: tuple[date, date],
    start_date: str | None = None,
    end_date: str | None = None,
    has_access: bool = True,
    requests_to_me: set[int] | None = None,
    user_name: str | None = None,
) -> Progress:
    """`requests_to_me`: the review requests sent to the user (spec 046, F1); None when they were
    never fetched, then every open evaluation counts as sent to the user."""
    start, end = own_period(period, start_date, end_date)   # spec 083, F3
    excluded = {normalize_name(name) for name in excluded_assessors}
    early = semester is None or semester <= 2
    cells = {skill: Cell(skill, no_access=not has_access, early_semester=early) for skill in SKILLS}
    if not has_access:
        return Progress(cells)

    ordered = sorted(rows, key=lambda r: (r.get("date") or "", r.get("id") or 0))
    self_assessments = full_assessment_requests(ordered)   # spec 059, F1
    handed_in: dict[tuple, str] = {}   # (request, skill) -> date of the student's self-evaluation
    for row in ordered:
        if row["kind"] == "self" and row.get("review_request_id") is not None and row.get("date"):
            handed_in.setdefault((row["review_request_id"], row["skill"]), row["date"])
    for row in ordered:
        day = row.get("date") or ""
        submitted = handed_in.get((row.get("review_request_id"), row["skill"]), day)
        evaluation = Evaluation(row["level"] or "", day, row.get("assessor"), submitted, row.get("review_request_id"),
                                row.get("id"))
        if _counts(row, excluded, start, end, self_assessments):
            cells[row["skill"]].evaluations.append(evaluation)
        if _is_moment(row, excluded, start, end, self_assessments):   # spec 044: also without a level
            cells[row["skill"]].moments.append(evaluation)

    # Open requests (voortgangsregels.md#openstaand).
    assessed_dates: dict[str, list[str]] = {skill: [] for skill in SKILLS}
    for row in ordered:
        # Only an assessment with a level answers a request; one without a level (not yet scored)
        # must not hide a newer open request of the same skill (voortgangsregels.md#openstaand).
        if row["kind"] == "assessed" and row["skill"] in SKILLS and row.get("level") not in (None, ""):
            assessed_dates[row["skill"]].append(row.get("date") or "")
    candidates: dict[str, list[dict]] = {skill: [] for skill in SKILLS}
    for row in ordered:
        if (row["kind"] == "self" and row["skill"] in SKILLS
                and row.get("review_request_status") not in NOT_PENDING_STATUSES
                and in_period(row.get("date") or "", start, end)
                and not any(d >= (row.get("date") or "") for d in assessed_dates[row["skill"]])):
            candidates[row["skill"]].append(row)

    by_request: dict[int, set[str]] = {}
    for skill, items in candidates.items():
        for row in items:
            if row.get("review_request_id") is not None:
                by_request.setdefault(row["review_request_id"], set()).add(skill)
    full_requests = {rid for rid, skills in by_request.items() if skills >= set(SKILLS)}

    for skill, items in candidates.items():
        items = [row for row in items if row.get("review_request_id") not in full_requests]
        if items:
            newest = items[-1]
            cells[skill].pending = Pending(newest.get("review_request_title"), newest.get("date") or "",
                                           newest.get("review_request_id"),
                                           sent_to_me(newest.get("review_request_id"), requests_to_me),
                                           reviewer_names(newest, user_name))

    full = {}
    for items in candidates.values():
        for row in items:
            if row.get("review_request_id") in full_requests:
                full.setdefault(row["review_request_id"], Pending(row.get("review_request_title"), row.get("date") or "",
                                                                  row["review_request_id"],
                                                                  sent_to_me(row["review_request_id"], requests_to_me),
                                                                  reviewer_names(row, user_name)))
    return Progress(cells, full_assessment=bool(full_requests), full_requests=list(full.values()),
                    signals=signals(cells, semester))


# Signals (voortgangsregels.md#signalen) --------------------------------------------------------

def signals(cells: dict[str, Cell], semester: int | None) -> list[tuple[str, str]]:
    if semester is None or semester < 3 or any(cell.no_access for cell in cells.values()):
        return []
    result = []
    if all(cells[s].count == 0 for s in PRODUCT_SKILLS):
        result.append(("red", "Product nog leeg"))
    empty_coach = sum(1 for s in COACH_SKILLS if cells[s].count == 0)
    if empty_coach == 6:
        result.append(("orange", "Coach nog leeg"))
    elif empty_coach >= 4:
        result.append(("yellow", "Coach nog leeg"))
    return result


# Toetsprogramma (voortgangsregels.md#semester-behaald) -----------------------------------------

_REQUIREMENT = re.compile(r"(\d+)\s*(?:van\s*\d+\s*)?op\s*(\d)", re.IGNORECASE)
_KPM = re.compile(r"KPM\s*op\s*(\d)", re.IGNORECASE)


def parse_requirement(min_level: str | None, kpm_level: str | None) -> tuple[list[tuple[int, int]], int | None]:
    """'4 op 2, 6 op 1' -> [(2, 4), (1, 6)] (level, number of skills), highest level first;
    'Minimaal KPM op 2' -> 2 ('Nvt' or empty: None). Spec 054, F12."""
    levels: dict[int, int] = {}
    for number, level in _REQUIREMENT.findall(min_level or ""):
        levels[int(level)] = levels.get(int(level), 0) + int(number)
    kpm = _KPM.search(kpm_level or "")
    return sorted(levels.items(), reverse=True), int(kpm.group(1)) if kpm else None


def semester_check(cells: dict[str, Cell], min_level: str | None, kpm_level: str | None) -> dict | None:
    """voortgangsregels.md#semester-behaald, steps 1-4: only skills with at least two counted
    evaluations take part, with their highest level; a higher level also counts for a lower one;
    KPM has its own minimum. None when the semester has no requirement the dashboard can read
    (semester 8, BOKSA, or an empty programme). A calculation, not the semester verdict."""
    levels, kpm_needed = parse_requirement(min_level, kpm_level)
    if not levels:
        return None
    highest = {code: cells[code].highest for code in SKILLS if cells[code].count >= 2}
    rows, needed = [], 0
    for level, number in levels:
        needed += number   # cumulative: "8 op 2, 2 op 1" asks 10 skills on 1 or higher
        have = sum(1 for value in highest.values() if value >= level)
        rows.append({"level": level, "number": number, "needed": needed, "have": have, "met": have >= needed})
    kpm_have = highest.get("KPM")
    kpm_met = kpm_needed is None or (kpm_have is not None and kpm_have >= kpm_needed)
    return {"levels": rows, "kpm_needed": kpm_needed, "kpm_have": kpm_have, "kpm_met": kpm_met,
            "counted": highest, "met": all(r["met"] for r in rows) and kpm_met}
