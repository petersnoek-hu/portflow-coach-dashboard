"""Volledige stand van één student exporteren (spec 054): everything of one student in a period,
fetched fresh from Portflow, as one zip with pages, the files themselves and a list of contents.

How it works (spec 054, Data and technical requirements):
- a temporary copy of the database (without the Portflow token) gets the fresh evaluations, general
  texts and evidence of this student, so the progress table, weeks and requests in the zip come
  from the same code as the student page (F11); the user's own data stays as it was (V9);
- everything else (feedback items of every goal, reviews, evidence details, comments, files) is
  fetched here and turned into pages by export_pages;
- the zip is written in a temporary file in the data folder; the browser downloads it, and the
  file is removed when the panel closes or at the next start (F4).

Only GET calls, all in portflow_api; the signed S3 links are fetched without the token
(evidence_files.save_original) and never written to the zip (F27).
"""

import csv
import io
import json
import logging
import sqlite3
import threading
import uuid
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timezone
from pathlib import Path

from . import db, evidence, evidence_files, export_pages, overview, portflow_api
from .evaluation_page import mentioned_ids
from .portflow_fetch import (OPEN_REQUEST_STATUSES, Fetcher, missing_self_rows, open_reviewers,
                             parse_feedback_item, request_skills, request_status)
from .portflow_token import TOKEN_KEY
from .skills import SKILLS, skill_for_goal_name

TEMP_PREFIX = "export-tijdelijk-"
RETRY_STATUSES = {403, 410, 503}   # expired link or broken connection: try once more (seen with real data)
FILE_WORKERS = 4      # technical requirement: at most 4 files at the same time
FETCH_WORKERS = 6
STEPS = ["Evaluaties en zelfassessment", "Bewijsstukken en feedback", "Bestanden ophalen", "Pagina's en zip maken"]
# Already compressed: stored as they are (technical requirement).
STORED = {".pdf", ".jpg", ".jpeg", ".png", ".gif", ".webp", ".mp4", ".mov", ".webm", ".m4v", ".avi", ".mkv",
          ".mp3", ".m4a", ".zip", ".7z", ".rar", ".gz", ".docx", ".xlsx", ".pptx", ".odt", ".ods", ".odp",
          ".heic", ".jar"}
UNAUTHORIZED = "Portflow accepteert de verbinding niet meer. Verbind opnieuw en probeer het nog eens."
FAILED = "De evaluaties konden niet worden opgehaald uit Portflow. Probeer het later opnieuw."


class ExportError(Exception):
    """Stops the export; `message` is shown to the user (Dutch)."""

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class Stopped(Exception):
    """The user clicked Stoppen (F3)."""


def default_period(conn: sqlite3.Connection, student_id: int, today: date) -> tuple[date, date, str]:
    """F1, F7: the semester period, or the student's own period (spec 083, F6). An empty own period
    (start after end) is no use for an export: then the semester period."""
    start, end, own = overview.student_period(conn, student_id, today)
    if own and start <= end:
        return start, end, "eigen periode"
    start, end, _ = overview.semester_period(conn, today)
    return start, end, "semesterperiode"


def clean_up(database: str | Path) -> None:
    """F4: what an earlier export left behind (the dashboard keeps no copy)."""
    for path in Path(database).parent.glob(TEMP_PREFIX + "*"):
        try:
            path.unlink()
        except OSError:
            pass


# Fetching ------------------------------------------------------------------------------------

def _check(status: int) -> None:
    if status == 401:
        raise ExportError(UNAUTHORIZED)
    if status != 200:
        raise ExportError(FAILED)


def _day(value) -> date | None:
    return evidence._local_day(value) if isinstance(value, str) else None


def fetch_portfolio(api, token: str, portfolio_id: int, pool, stop) -> dict | None:
    """F2, F6: goals, requests, reviews and the feedback items of every goal of one portfolio.
    None when the portfolio is not shared (any more); an error stops the export."""
    status, goals = api.goals(token, portfolio_id)
    if status in (403, 404):
        return None
    _check(status)
    status, requests = api.portfolio_requests(token, portfolio_id)
    _check(status)
    status, reviews = api.reviews(token, portfolio_id)
    _check(status)
    goals = [g for g in goals or [] if isinstance(g, dict) and isinstance(g.get("id"), int)]
    items = {}
    for goal, (status, found) in zip(goals, pool.map(lambda g: api.feedback_items(token, portfolio_id, g["id"]), goals)):
        if stop.is_set():
            raise Stopped
        if status == 404:
            found = []   # no feedback items on this goal for the user
        else:
            _check(status)
        items[goal["id"]] = found or []
    return {"portfolio_id": portfolio_id, "goals": goals, "requests": [r for r in requests or [] if isinstance(r, dict)],
            "reviews": [r for r in reviews or [] if isinstance(r, dict)], "items": items, "results": {}}


def requests_in_period(portfolios: list[dict], statuses: dict[int, str], start: date, end: date) -> set[int]:
    """F7: the requests handed in during the period, and those with an evaluation dated in it."""
    wanted = set()
    for p in portfolios:
        for r in p["requests"]:
            day = _day(r.get("created_at"))
            if isinstance(r.get("id"), int) and day and start <= day <= end:
                wanted.add(r["id"])
        for goal_items in p["items"].values():
            for item in goal_items:
                row = parse_feedback_item(item, "", statuses)
                if row and row["review_request_id"] is not None and row["date"]:
                    if start <= date.fromisoformat(row["date"]) <= end:
                        wanted.add(row["review_request_id"])
    return wanted


def evaluation_rows(portfolios: list[dict], statuses_before: dict[int, str]) -> tuple[list[dict], dict[int, str]]:
    """The rows of the evaluations table for the skills, as Verversen makes them
    (portflow_fetch.Fetcher._fetch_student), and the status per request."""
    rows: list[dict] = []
    statuses = dict(statuses_before)
    for p in portfolios:
        for r in p["requests"]:
            if isinstance(r.get("id"), int) and request_status(r):
                statuses[r["id"]] = request_status(r)
    for p in portfolios:
        reviewers_of = {rid: open_reviewers(res) for rid, res in p["results"].items()
                        if statuses.get(rid) in OPEN_REQUEST_STATUSES}
        start = len(rows)
        for goal in p["goals"]:
            skill = skill_for_goal_name(goal.get("name"))
            if not skill:
                continue
            for item in p["items"].get(goal["id"], []):
                row = parse_feedback_item(item, skill, statuses)
                if row:
                    if row["kind"] == "self" and reviewers_of.get(row["review_request_id"]):
                        row["open_reviewers"] = json.dumps(reviewers_of[row["review_request_id"]])
                    rows.append(row)
        for rid, results in p["results"].items():
            if statuses.get(rid) in OPEN_REQUEST_STATUSES and isinstance(results, dict):
                for row in missing_self_rows(rows[start:], rid, results, statuses.get(rid)):
                    if reviewers_of.get(rid):
                        row["open_reviewers"] = json.dumps(reviewers_of[rid])
                    rows.append(row)
    return rows, statuses


def all_mentions(portfolios: list[dict], wanted: set[int]) -> set[int]:
    """F7, F17: the evidence mentioned in the texts of the requests of the export."""
    ids: set[int] = set()
    for p in portfolios:
        for r in p["requests"]:
            if r.get("id") in wanted:
                ids |= mentioned_ids(r.get("note"))
        for review in p["reviews"]:
            invitation = review.get("invitation") if isinstance(review.get("invitation"), dict) else {}
            if invitation.get("review_request_id") in wanted:
                ids |= mentioned_ids(review.get("comment"))
        for goal_items in p["items"].values():
            for item in goal_items:
                evaluation = item.get("evaluation") if isinstance(item.get("evaluation"), dict) else {}
                if evaluation.get("review_request_id") in wanted:
                    ids |= mentioned_ids(evaluation.get("comment"))
    return ids


def in_scope(item: dict, comments: list[dict], mentioned: set[int], start: date, end: date) -> bool:
    """F7: added or a new version in the period, feedback in the period, or mentioned."""
    if item["evidence_id"] in mentioned:
        return True
    if any(day and start <= day <= end for day in (_day(item["created_at"]), _day(item["updated_at"]))):
        return True
    return any((day := _day(c["created_at"])) and start <= day <= end for c in comments)


# The export --------------------------------------------------------------------------------------

class Exports:
    """One export at a time (F3); the panel asks `status()` while it runs."""

    def __init__(self, database: str, connection, *, api=portflow_api, spawn=None, now=None, download=None):
        self.database = database
        self.download = download or evidence_files.save_original
        self.connection = connection
        self.api = api
        self.spawn = spawn or (lambda target: threading.Thread(target=target, daemon=True).start())
        self.now = now or (lambda: datetime.now(timezone.utc))
        self._lock = threading.Lock()
        self.job: dict | None = None
        self.stop_event = threading.Event()

    # The panel -----------------------------------------------------------------------------

    def status(self, student_id: int | None = None) -> dict:
        """The state for the panel and the button: idle, running, done, stopped or failed."""
        job = self.job
        if job is None or (student_id is not None and job["student_id"] != student_id):
            return {"state": "idle", "running": False}
        result = {key: job[key] for key in ("state", "student_id", "student_name", "file_name", "step", "done",
                                            "total", "message", "summary", "missing", "run", "counts")}
        result["running"] = job["state"] == "running"
        result["steps"] = [{"label": label, "state": "done" if i < job["step"] else "busy" if i == job["step"] and
                            job["state"] == "running" else "todo"} for i, label in enumerate(STEPS)]
        result["percent"] = self._percent(job)
        return result

    @staticmethod
    def _percent(job: dict) -> int:
        """F3: the bar: the first two steps a quarter, the files half, the pages the last quarter."""
        if job["state"] == "done":
            return 100
        base = {0: 0, 1: 15, 2: 25, 3: 90}.get(job["step"], 0)
        if job["step"] == 2 and job["total"]:
            base += round(65 * job["done"] / job["total"])
        return base

    def running_for(self) -> str | None:
        job = self.job
        return job["student_name"] if job and job["state"] == "running" else None

    def start(self, student_id: int, start: date, end: date, source: str, today: date | None = None,
              notes: bool = False) -> str | None:
        """F1-F3: start an export; returns a message (Dutch) when it cannot start. `notes`: the notes
        of the period go along (spec 058, F15)."""
        token = self.connection.token
        if not token:
            return "Eerst verbinden met Portflow."
        if start > end:
            return "De begindatum ligt na de einddatum."
        conn = db.connect(self.database)
        try:
            student = conn.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()
            portfolios = [r[0] for r in conn.execute(
                "SELECT portfolio_id FROM student_portfolios WHERE student_id = ? ORDER BY portfolio_id", (student_id,))]
        finally:
            conn.close()
        if student is None:
            return "Deze student bestaat niet (meer)."
        if not portfolios:
            return "Deze student is niet gekoppeld aan een Portflow-portfolio."
        if not (student["student_number"] or "").strip():
            return "Vul eerst het studentnummer in."
        today = today or datetime.now().date()
        with self._lock:
            if self.job and self.job["state"] == "running":
                return f"Er loopt al een export ({self.job['student_name']}). Wacht tot die klaar is of stop hem."
            self._discard_file()
            self.stop_event = threading.Event()
            run = uuid.uuid4().hex[:12]
            self.job = {"state": "running", "run": run, "student_id": student_id, "student_name": student["name"],
                        "file_name": export_pages.zip_name(student["name"], student["student_number"].strip(), today) + ".zip",
                        "step": 0, "done": 0, "total": 0, "message": "", "summary": "", "missing": [], "counts": {},
                        "path": None}
        stop = self.stop_event
        self.spawn(lambda: self._run(run, token, student_id, portfolios, start, end, source, today, stop, notes))
        return None

    def stop(self) -> None:
        self.stop_event.set()

    def file(self) -> tuple[Path, str] | None:
        """F4: the finished zip and its name, as long as the panel is open."""
        job = self.job
        if job and job["state"] == "done" and job["path"] and Path(job["path"]).exists():
            return Path(job["path"]), job["file_name"]
        return None

    def discard(self) -> None:
        """F4: the panel closed: the dashboard keeps no copy."""
        with self._lock:
            if self.job and self.job["state"] != "running":
                self._discard_file()
                self.job = None

    def _discard_file(self) -> None:
        if self.job and self.job.get("path"):
            Path(self.job["path"]).unlink(missing_ok=True)
            self.job["path"] = None

    # Work ----------------------------------------------------------------------------------

    def _set(self, run: str, **values) -> None:
        if self.job and self.job["run"] == run:
            self.job.update(values)

    def _run(self, run, token, student_id, portfolio_ids, start, end, source, today, stop, notes=False) -> None:
        folder = Path(self.database).parent
        temp_db = folder / f"{TEMP_PREFIX}{run}.sqlite3"
        part = folder / f"{TEMP_PREFIX}{run}.zip.deel"
        target = folder / f"{TEMP_PREFIX}{run}.zip"
        snapshot: dict = {}
        try:
            snapshot = self._collect(run, token, student_id, portfolio_ids, start, end, temp_db, stop)
            snapshot.update(period={"start": start, "end": end, "source": source}, today=today,
                            made_at=self.now().astimezone(),
                            made_by=getattr(self.connection, "user_name", None) or "onbekend",
                            notes=notes)   # spec 058, F15: the notes come from the copy of the own database
            counts = self._write(run, token, snapshot, part, stop)
            part.replace(target)
            self._set(run, state="done", path=str(target), counts=counts, missing=counts["missing_files"],
                      summary=counts["summary"])
        except Stopped:
            self._set(run, state="stopped", message="Gestopt. Er is geen zip gemaakt.")
        except ExportError as error:
            self._set(run, state="failed", message=error.message)
        except Exception:   # noqa: BLE001 - shown to the user; the export must never crash the app
            logging.getLogger(__name__).exception("Export van student %s mislukt", student_id)
            self._set(run, state="failed", message="Er ging iets mis bij het exporteren. Probeer het opnieuw.")
        finally:
            if snapshot.get("conn") is not None:
                snapshot["conn"].close()
            part.unlink(missing_ok=True)
            temp_db.unlink(missing_ok=True)
            if self.job is None or self.job["run"] != run or self.job["state"] != "done":
                target.unlink(missing_ok=True)

    def _temp_database(self, temp_db: Path, student_id: int, start: date, end: date) -> sqlite3.Connection:
        """A copy of the database without the token, with the period of this export (F7)."""
        source = sqlite3.connect(self.database)
        copy = sqlite3.connect(temp_db)
        try:
            source.backup(copy)
        finally:
            source.close()
            copy.close()
        conn = db.connect(str(temp_db))
        with conn:
            conn.execute("DELETE FROM settings WHERE key = ?", (TOKEN_KEY,))
            for key, value in ((overview.S_SEMESTER_START, start), (overview.S_SEMESTER_END, end)):
                conn.execute("INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET "
                             "value = excluded.value", (key, value.isoformat()))
            conn.execute("UPDATE students SET start_date = NULL, end_date = NULL WHERE id = ?",
                         (student_id,))   # the period says it (spec 083)
        return conn

    def _collect(self, run, token, student_id, portfolio_ids, start, end, temp_db, stop) -> dict:
        api = self.api
        conn = self._temp_database(temp_db, student_id, start, end)
        try:
            # Step 1: evaluations and the self-assessment (F6: an error here stops the export).
            with ThreadPoolExecutor(max_workers=FETCH_WORKERS) as pool:
                portfolios = [p for p in (fetch_portfolio(api, token, pid, pool, stop) for pid in portfolio_ids) if p]
                if not portfolios:
                    raise ExportError("Deze student deelt zijn portfolio niet (meer) met jou.")
                received = {r[0]: r[1] for r in conn.execute("SELECT review_request_id, status FROM received_requests")}
                _, statuses = evaluation_rows(portfolios, received)
                wanted = requests_in_period(portfolios, statuses, start, end)
                for p in portfolios:
                    ids = [r["id"] for r in p["requests"] if r.get("id") in wanted]
                    for rid, (status, results) in zip(ids, pool.map(
                            lambda rid, pid=p["portfolio_id"]: api.request_results(token, pid, rid), ids)):
                        if status == 401:
                            raise ExportError(UNAUTHORIZED)
                        if status == 200 and isinstance(results, dict):
                            p["results"][rid] = results   # without it a page just misses the names
                    if stop.is_set():
                        raise Stopped
            rows, statuses = evaluation_rows(portfolios, received)
            fetcher = Fetcher(str(temp_db), None, now=self.now)
            fetcher._save(student_id, "ok", rows)
            for p in portfolios:
                fetcher._save_general_texts(student_id, p["portfolio_id"], p["requests"], p["reviews"])
            self._set(run, step=1, counts={"requests": len(wanted)})

            # Step 2: evidence, comments and details.
            found, collections, message = evidence.collect(api, token, [p["portfolio_id"] for p in portfolios])
            if message:
                raise ExportError(message)
            if stop.is_set():
                raise Stopped
            comments = evidence._fetch_comments(api, token, list(found.values()))
            by_evidence: dict[int, list[dict]] = {}
            for c in comments:
                by_evidence.setdefault(c["evidence_id"], []).append(c)
            mentioned = all_mentions(portfolios, wanted)
            scope = {eid for eid, item in found.items() if in_scope(item, by_evidence.get(eid, []), mentioned, start, end)}
            details = self._details(token, found, scope | mentioned, [p["portfolio_id"] for p in portfolios], stop)
            for eid in mentioned - set(found):   # mentioned, but in no collection the user can see
                detail = details.get(eid)
                if detail:
                    found[eid] = {"evidence_id": eid, "portfolio_id": detail["portfolio_id"],
                                  "name": str(detail.get("name") or ""), "kind": str(detail.get("latest_version_type") or ""),
                                  "created_at": str(detail.get("created_at") or ""),
                                  "updated_at": str(detail.get("latest_version_created_at") or ""),
                                  "collections": [], "skills": set(), "goals": []}
                    scope.add(eid)
            evidence.store(conn, student_id, found, comments, self.now().isoformat(), collections)
            return {"conn": conn, "student_id": student_id, "portfolios": portfolios, "statuses": statuses,
                    "wanted": wanted, "evidence": {eid: found[eid] for eid in scope if eid in found},
                    "details": details, "comments": by_evidence, "mentioned": mentioned}
        except BaseException:
            conn.close()
            raise

    def _details(self, token, found: dict, ids: set[int], portfolio_ids: list[int], stop) -> dict[int, dict]:
        """F22: the details of each piece of evidence (description, text, files); an error leaves
        it out (the page says so)."""
        def one(eid):
            if stop.is_set():
                return eid, None
            order = [found[eid]["portfolio_id"]] if eid in found else portfolio_ids
            for pid in order:
                status, data = self.api.evidence_detail(token, pid, eid)
                if status == 200 and isinstance(data, dict):
                    return eid, dict(data, portfolio_id=pid)
            return eid, None
        with ThreadPoolExecutor(max_workers=FETCH_WORKERS) as pool:
            result = {eid: data for eid, data in pool.map(one, sorted(ids)) if data}
        if stop.is_set():
            raise Stopped
        return result

    def _write(self, run, token, snapshot: dict, part: Path, stop) -> dict:
        """Steps 3 and 4: the files, then the pages, gegevens.json and inhoud.csv."""
        model = export_pages.Model(snapshot)
        root = model.root
        contents: list[tuple[str, int, str]] = []
        files = model.files
        self._set(run, step=2, total=len(files), done=0,
                  counts=dict(self.job["counts"] if self.job else {}, evidence=len(model.evidence)))
        with zipfile.ZipFile(part, "w", compression=zipfile.ZIP_DEFLATED, allowZip64=True) as archive:
            folder = part.parent
            with ThreadPoolExecutor(max_workers=FILE_WORKERS) as pool:
                futures = {pool.submit(self._fetch_file, token, f, folder / f"{TEMP_PREFIX}{run}-{i}.bestand", stop): f
                           for i, f in enumerate(files)}
                try:
                    for done, future in enumerate(as_completed(futures), start=1):
                        if stop.is_set():
                            raise Stopped
                        f = futures[future]
                        path, size, sha, missing = future.result()
                        if path:
                            name = f"{root}/{f['path']}"
                            kind = zipfile.ZIP_STORED if Path(f["path"]).suffix.lower() in STORED else zipfile.ZIP_DEFLATED
                            archive.write(path, name, compress_type=kind)
                            path.unlink(missing_ok=True)
                            f.update(size=size, sha256=sha)
                            contents.append((name, size, sha))
                        else:
                            f["missing"] = missing
                        self._set(run, done=done)
                except BaseException:
                    stop.set()
                    pool.shutdown(wait=True, cancel_futures=True)
                    for i in range(len(files)):
                        (folder / f"{TEMP_PREFIX}{run}-{i}.bestand").unlink(missing_ok=True)
                    raise
            if stop.is_set():
                raise Stopped
            self._set(run, step=3)
            for name, html in model.pages():
                contents.append(self._add(archive, f"{root}/{name}", html.encode("utf-8")))
            contents.append(self._add(archive, f"{root}/gegevens.json",
                                      json.dumps(model.data(), ensure_ascii=False, indent=1, default=str).encode("utf-8")))
            archive.writestr(f"{root}/inhoud.csv", contents_csv(contents, root))
        missing = model.missing_files()
        return {"summary": model.summary(), "files": len(files), "evidence": len(model.evidence),
                "requests": len(model.requests), "missing_files": [{"evidence": f["evidence_name"], "reason": f["missing"]}
                                                                   for f in missing]}

    @staticmethod
    def _add(archive: zipfile.ZipFile, name: str, data: bytes) -> tuple[str, int, str]:
        import hashlib
        archive.writestr(name, data)
        return name, len(data), hashlib.sha256(data).hexdigest()

    def _fetch_file(self, token: str, f: dict, target: Path, stop) -> tuple[Path | None, int, str, str]:
        """F23: a fresh signed link right before the download (valid 30 minutes), then the original.
        Returns (path, size, sha256, '') or (None, 0, '', the reason it failed: F6)."""
        for attempt in range(2):
            if stop.is_set():
                return None, 0, "", "gestopt"
            try:
                return self._fetch_file_once(token, f, target, stop)
            except evidence_files.FileError as error:
                # A broken connection or an expired link: one more try, with a fresh link.
                if attempt or error.status not in RETRY_STATUSES:
                    return None, 0, "", error.message
        return None, 0, "", "gestopt"

    def _fetch_file_once(self, token: str, f: dict, target: Path, stop) -> tuple[Path | None, int, str, str]:
        url = f.get("url")
        if not url:
            status, info = self.api.preview_url(token, f["portfolio_id"], f["file_id"])
            if status == 401:
                return None, 0, "", "Portflow accepteerde de verbinding niet meer."
            if status != 200 or not isinstance(info, dict):
                return None, 0, "", "het bestand is niet (meer) te openen in Portflow."
            url = info.get("download_url")
            if not isinstance(url, str):
                return None, 0, "", "Portflow gaf geen downloadlink voor dit bestand."
        size, sha = self.download(url, target, stop=stop)   # FileError: handled by _fetch_file
        return target, size, sha, ""


def contents_csv(contents: list[tuple[str, int, str]], root: str) -> bytes:
    """F26: every file in the zip with its path, size and SHA-256 (semicolons, UTF-8 with BOM so
    Excel reads it right), except itself."""
    out = io.StringIO()
    writer = csv.writer(out, delimiter=";", lineterminator="\r\n")
    writer.writerow(["pad", "grootte in bytes", "sha256"])
    for name, size, sha in sorted(contents):
        writer.writerow([name[len(root) + 1:] if name.startswith(root + "/") else name, size, sha])
    return ("﻿" + out.getvalue()).encode("utf-8")
