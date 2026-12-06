"""Vergelijkbare eerdere evaluaties (spec 060): embeddings of the user's own assessments.

Only evaluations the user assessed are kept, plus requests to the user that are still open (3B,
marked as not assessed and never shown as comparable work). Per review request and skill the
student's material (self-evaluation and evidence) becomes one profile vector; similar work is the
nearest profile of the same skill. Everything stays on the laptop: the vectors come from an
embedding model in Ollama and live in plain tables in the database (see db.py).

Distances use sqlite-vec's vec_distance_cosine; when the extension cannot be loaded, a Python
function with the same name takes over. Labels are Dutch: they are shown to the user.
"""

import array
import hashlib
import json
import logging
import math
import random
import sqlite3
import threading
import time
from datetime import date, datetime, timezone

from . import ai_advice, db, evidence, evidence_files, file_text, ollama
from .evidence import _local_day, _nl, plain_text
from .hide_names import anonymize
from .overview import semester_period
from .portflow_connection import S_USER_NAME
from .progress import default_semester_period, name_key
from .requests_to_review import OPEN_STATUSES
from .skills import NAMES, SKILLS

DEFAULT_MODEL = "bge-m3"
S_MODEL = "ai_embedding_model"          # F9: the chosen embedding model
S_UPDATED = "ai_embedding_updated"      # F9: when F1/F2 last finished
THEME_SIGNATURE = "ai_themes_{}"        # F8: what the themes of a skill were made from
THEME_OWN = "ai_themes_own_{}"          # spec 062, F6: set once the user changed the themes of a skill
# F9: the models offered in the wizard (spec 060, Technische eisen).
MODELS = [
    {"name": DEFAULT_MODEL, "size": "1,2 GB", "note": "Aangeraden: meertalig, vindt ook met Engelse woorden Nederlandse tekst."},
    {"name": "qwen3-embedding:0.6b", "size": "0,6 GB", "note": "Kleiner alternatief, om te vergelijken."},
]
NEIGHBOURS = 5          # F3
LOOKALIKE = 0.90        # F7: cosine similarity from which a piece of evidence "lijkt op" an earlier one
MIN_THEME = 10          # F8: fewer assessments of a skill give no themes
THEME_SIMILARITY = 0.40  # spec 062, F5: the loose bound for an explanation to fall under a theme
THEME_TOP = 5            # spec 062, F8: shown before "Toon alle"
CHUNK_CHARS = 1600      # about 400 tokens
OVERLAP_CHARS = 200
MAX_ASSESSMENT_CHARS = 4000
BATCH = 8

log = logging.getLogger(__name__)


def model_name(database: str) -> str:
    return db.get_setting(database, S_MODEL) or DEFAULT_MODEL


# Vectors --------------------------------------------------------------------------------------------

def pack(vector) -> bytes:
    """A float32 BLOB of the vector, normalized: the cosine similarity is then the dot product."""
    norm = math.sqrt(sum(x * x for x in vector)) or 1.0
    return array.array("f", (x / norm for x in vector)).tobytes()


def unpack(blob: bytes) -> list[float]:
    values = array.array("f")
    values.frombytes(blob)
    return values.tolist()


def mean(vectors: list[list[float]]) -> list[float] | None:
    vectors = [v for v in vectors if v]
    if not vectors:
        return None
    return [sum(column) / len(vectors) for column in zip(*vectors)]


def _py_distance(a: bytes | None, b: bytes | None) -> float | None:
    if a is None or b is None:
        return None
    x, y = unpack(a), unpack(b)
    if len(x) != len(y):
        return None
    return 1.0 - sum(p * q for p, q in zip(x, y))


def use_vectors(conn: sqlite3.Connection) -> None:
    """Make vec_distance_cosine available on this connection: sqlite-vec, or the Python fallback."""
    probe = pack([1.0])
    try:
        conn.execute("SELECT vec_distance_cosine(?, ?)", (probe, probe))
        return
    except sqlite3.OperationalError:
        pass
    try:
        import sqlite_vec
        conn.enable_load_extension(True)
        try:
            sqlite_vec.load(conn)
        finally:
            conn.enable_load_extension(False)
        return
    except Exception:   # no package, or this Python cannot load SQLite extensions
        log.info("sqlite-vec not available; using the Python distance function")
    conn.create_function("vec_distance_cosine", 2, _py_distance, deterministic=True)


# Text ------------------------------------------------------------------------------------------------

def chunks(text: str, size: int = CHUNK_CHARS, overlap: int = OVERLAP_CHARS) -> list[str]:
    """Pieces of about `size` characters, split at paragraphs where possible; a long paragraph is
    cut with some overlap."""
    text = (text or "").strip()
    if not text:
        return []
    result, current = [], ""
    for paragraph in [p.strip() for p in text.split("\n\n") if p.strip()]:
        while len(paragraph) > size:
            if current:
                result.append(current)
                current = ""
            result.append(paragraph[:size])
            paragraph = paragraph[size - overlap:]
        if current and len(current) + len(paragraph) + 2 > size:
            result.append(current)
            current = ""
        current = f"{current}\n\n{paragraph}" if current else paragraph
    if current:
        result.append(current)
    return result


def _day(value: str | None) -> date | None:
    try:
        return date.fromisoformat((value or "")[:10])
    except ValueError:
        return None


def period_for(conn: sqlite3.Connection, day: date | None) -> tuple[date, date]:
    """The semester period of a request: the saved period when the day falls in it, else the
    semester of that day (1 September - 31 January, 1 February - 31 August)."""
    today = date.today()
    start, end, saved = semester_period(conn, today)
    day = day or today
    if saved and start <= day <= end:
        return start, end
    return default_semester_period(day)


def evidence_text(conn: sqlite3.Connection, token: str | None, student_id: int, evidence_id: int, *,
                  detail=evidence.detail, files=evidence_files) -> str | None:
    """The text of one piece of evidence: description, free text and readable files (pdf, Word,
    PowerPoint, Excel); images are not read. None when nothing could be read."""
    details, _ = detail(conn, student_id, evidence_id, token)
    if not details:
        return None
    parts = [plain_text(details.get("description") or ""), plain_text(details.get("text") or "")]
    for f in details.get("files") or []:
        if not file_text.readable(f["mime"]):
            continue
        try:
            raw = files.original_bytes(conn, token, student_id, details["portfolio_id"], f["id"])
        except evidence_files.FileError:
            continue
        text = file_text.text_of(raw, f["mime"])
        if text:
            parts.append(f"[bestand {f['name']}]\n{text}")
    text = "\n\n".join(p for p in parts if p and p.strip())
    return text or None


# What to embed (F1, F2, 3B) -------------------------------------------------------------------------

def is_me(name: str | None, me: str | None) -> bool:
    return bool(name and me) and name_key(name) == name_key(me)


def full_assessments(conn: sqlite3.Connection) -> set[int]:
    """Spec 060: the eindassessments (docs/begrippen.md: a request with all ten skills, the end of a
    semester), which are not embedded: they are no comparable work for one skill. Counted over all
    rows of the request (the student's and every assessor's), so a coach who assesses only some of
    the skills still recognises one."""
    return {r[0] for r in conn.execute(
        f"SELECT review_request_id FROM evaluations WHERE review_request_id IS NOT NULL "
        f"AND skill IN ({', '.join('?' * len(SKILLS))}) GROUP BY review_request_id "
        f"HAVING COUNT(DISTINCT skill) >= ?", (*SKILLS, len(SKILLS)))}


def forget_full_assessments(conn: sqlite3.Connection) -> int:
    """Spec 060: removes what was embedded of eindassessments before they were left out, also from the
    themes; at the start of every round, also "Opnieuw indelen" (spec 062). Returns how many requests."""
    found = [r[0] for r in conn.execute("SELECT DISTINCT review_request_id FROM emb_evaluations")]
    full = full_assessments(conn) & set(found)
    if not full:
        return 0
    with conn:
        for request_id in full:
            conn.execute("DELETE FROM emb_evaluations WHERE review_request_id = ?", (request_id,))
            conn.execute("DELETE FROM emb_chunks WHERE review_request_id = ?", (request_id,))
        for t in conn.execute("SELECT skill, number, members FROM emb_themes").fetchall():
            members = json.loads(t["members"])
            kept = [m for m in members if (m[0] if isinstance(m, list) else m) not in full]
            if len(kept) != len(members):
                conn.execute("UPDATE emb_themes SET members = ? WHERE skill = ? AND number = ?",
                             (json.dumps(kept), t["skill"], t["number"]))
    return len(full)


def targets(conn: sqlite3.Connection, me: str) -> dict[tuple[int, str], dict]:
    """(request id, skill) -> what to embed: the user's own assessments, then the requests to the
    user that are still open (3B); never an eindassessment."""
    result: dict[tuple[int, str], dict] = {}
    full = full_assessments(conn)
    for r in conn.execute("SELECT e.*, s.name AS student_name FROM evaluations e JOIN students s ON s.id = e.student_id "
                          "WHERE e.kind = 'assessed' AND e.review_request_id IS NOT NULL AND e.is_demo = 0 "
                          "ORDER BY e.date, e.id"):
        if not is_me(r["assessor"], me) or r["review_request_id"] in full:
            continue
        result[(r["review_request_id"], r["skill"])] = {
            "request_id": r["review_request_id"], "skill": r["skill"], "student_id": r["student_id"],
            "student": r["student_name"], "assessed": 1, "level": int(r["level"]) if (r["level"] or "").isdigit() else None,
            "date": r["date"] or "", "text": r["text"] or ""}
    open_ids = [r[0] for r in conn.execute(
        f"SELECT review_request_id FROM received_requests WHERE status IN ({', '.join('?' * len(OPEN_STATUSES))})",
        OPEN_STATUSES)]
    for request_id in open_ids:
        if request_id in full:
            continue
        for r in conn.execute("SELECT e.*, s.name AS student_name FROM evaluations e JOIN students s ON s.id = e.student_id "
                              "WHERE e.review_request_id = ? AND e.kind = 'self' AND e.is_demo = 0", (request_id,)):
            key = (request_id, r["skill"])
            if key not in result:
                result[key] = {"request_id": request_id, "skill": r["skill"], "student_id": r["student_id"],
                               "student": r["student_name"], "assessed": 0, "level": None, "date": r["date"] or "", "text": ""}
    return result


def _self_text(conn: sqlite3.Connection, request_id: int, skill: str) -> str:
    row = conn.execute("SELECT text FROM evaluations WHERE review_request_id = ? AND skill = ? AND kind = 'self' "
                       "ORDER BY id LIMIT 1", (request_id, skill)).fetchone()
    return plain_text(row["text"] or "") if row else ""


def _base_signature(model: str, target: dict, self_text: str) -> str:
    raw = json.dumps([model, target["assessed"], target["level"], target["text"], self_text], ensure_ascii=False)
    return hashlib.sha1(raw.encode()).hexdigest()


def _linked_evidence(conn: sqlite3.Connection, student_id: int, skill: str, day: date | None) -> list[sqlite3.Row]:
    """The evidence of this skill added or updated in the semester period of the request (as on the
    evaluation page, spec 039, F8), but not added after the evaluation: that cannot have been part of it."""
    start, end = period_for(conn, day)
    result = []
    for item in conn.execute("SELECT * FROM evidence_items WHERE student_id = ? ORDER BY created_at DESC, evidence_id DESC",
                             (student_id,)):
        if skill not in (item["skills"] or "").split(","):
            continue
        created = _local_day(item["created_at"])
        if day and created and created > day:
            continue
        if any(d and start <= d <= end for d in (created, _local_day(item["updated_at"]))):
            result.append(item)
    return result


# Running in the background (F1, F2) --------------------------------------------------------------------

class Stopped(Exception):
    pass


class Indexer:
    """One round at a time: fetch what is missing, embed it, and make the themes (F8)."""

    def __init__(self, database: str, token_source, *, embed=ollama.embed, chat=ollama.chat, has_model=ollama.has_model,
                 detail=evidence.detail, files=evidence_files, fetch=evidence.fetch_for_student, spawn=None):
        self.database = database
        self.token_source = token_source
        self.embed, self.chat, self.has_model = embed, chat, has_model
        self.detail, self.files, self.fetch = detail, files, fetch
        self.spawn = spawn or (lambda target: threading.Thread(target=target, daemon=True).start())
        self.lock = threading.Lock()
        self.cancel = threading.Event()
        self.state = {"running": False, "step": "", "done": 0, "total": 0, "error": "", "only": None}

    def status(self) -> dict:
        with self.lock:
            return dict(self.state)

    def start(self, only: list[int] | None = None, quiet: bool = False, regroup: bool = False) -> bool:
        """F1: everything (only=None); 3B: only these requests. `quiet` (after a refresh, F2): only
        when F1 was done once and the model is in Ollama; no error when not. `regroup` (spec 062, F5):
        only group the explanations under the user's own themes again."""
        if quiet:
            url = ai_advice.settings(self.database)[0]
            try:
                if not db.get_setting(self.database, S_UPDATED) or not self.has_model(url, model_name(self.database)):
                    return False
            except ollama.OllamaError:
                return False
        with self.lock:
            if self.state["running"]:
                return False
            self.cancel.clear()
            self.state = {"running": True, "step": "Starten…", "done": 0, "total": 0, "error": "", "only": only}
        self.spawn(lambda: self._run(only, regroup))
        return True

    def stop(self) -> None:
        with self.lock:
            if self.state["running"]:
                self.cancel.set()
                self.state["step"] = "Stoppen…"

    def _set(self, **values) -> None:
        with self.lock:
            self.state.update(values)

    def _step(self, text: str, **values) -> None:
        if self.cancel.is_set():
            raise Stopped
        self._set(step=text, **values)

    def _run(self, only: list[int] | None, regroup: bool = False) -> None:
        conn = db.connect(self.database)
        try:
            forget_full_assessments(conn)   # spec 060: also for a round that only regroups the themes
            if regroup:   # spec 062, F5
                self._regroup(conn)
                self._set(step="Klaar")
                return
            self._index(conn, only)
            if only is None:
                self._themes(conn)
                db.set_setting(self.database, S_UPDATED, datetime.now(timezone.utc).isoformat())
            self._set(step="Klaar")
        except Stopped:
            self._set(step="", error="Gestopt. Wat al klaar was, blijft bewaard; de volgende keer gaat het verder.")
        except ollama.OllamaError as error:
            self._set(step="", error=error.message)
        except Exception:
            log.exception("Embedding round failed")
            self._set(step="", error="Er ging iets mis bij het voorbereiden van vergelijkbaar werk.")
        finally:
            conn.close()
            with self.lock:
                self.state["running"] = False

    def _vectors(self, url: str, model: str, texts: list[str], threads: int) -> list[list[float]]:
        result = []
        for i in range(0, len(texts), BATCH):
            if self.cancel.is_set():
                raise Stopped
            result += self.embed(url, model, texts[i:i + BATCH], num_thread=threads)
        return result

    def _index(self, conn: sqlite3.Connection, only: list[int] | None) -> None:
        me = db.get_setting(self.database, S_USER_NAME)
        if not me:
            raise ollama.OllamaError("Verbind eerst met Portflow; dan weet het dashboard welke beoordelingen van jou zijn.")
        url = ai_advice.settings(self.database)[0]
        model = model_name(self.database)
        if not self.has_model(url, model):
            raise ollama.OllamaError(f"Het embeddingmodel {model} staat niet in Ollama. Download het eerst hierboven.")
        threads = ai_advice.laptop(self.database)["threads"]
        token = self.token_source()
        todo = targets(conn, me)
        if only is not None:
            todo = {k: t for k, t in todo.items() if k[0] in only}
        existing = {(r["review_request_id"], r["skill"]): r for r in conn.execute("SELECT * FROM emb_evaluations")}

        if only is None:   # 3B: requests that are no longer open to the user and not assessed by the user
            stale = [k for k in existing if k not in todo]
            with conn:
                for request_id, skill in stale:
                    conn.execute("DELETE FROM emb_evaluations WHERE review_request_id = ? AND skill = ?", (request_id, skill))
                    conn.execute("DELETE FROM emb_chunks WHERE review_request_id = ? AND skill = ?", (request_id, skill))

        work = []
        for key, target in todo.items():
            self_text = _self_text(conn, *key)
            base = _base_signature(model, target, self_text)
            row = existing.get(key)
            # An assessment does not change any more once it is made: skip it when nothing changed.
            # An open request is checked again every round (its evidence can still change).
            if row and target["assessed"] and row["assessed"] and row["model"] == model and row["signature"] == base:
                continue
            work.append((target, self_text, base))
        self._set(total=len(work), done=0)

        fetched: set[int] = set()
        names_of: dict[int, dict] = {}
        current_period = semester_period(conn, date.today())[:2]
        for number, (target, self_text, base) in enumerate(work, start=1):
            student_id = target["student_id"]
            self._step(f"Evaluatie {number} van {len(work)}: bewijsstukken ophalen")
            if student_id not in fetched and token:
                message = self.fetch(conn, student_id, token, period=current_period)
                if message and "verbind opnieuw" in message:
                    raise ollama.OllamaError(message)
                fetched.add(student_id)
            if student_id not in names_of:
                names_of[student_id] = ai_advice.replacements(conn, target["student"])
            names = names_of[student_id]

            items = _linked_evidence(conn, student_id, target["skill"], _day(target["date"]))
            evidence_vectors = []
            for item in items:
                stored = conn.execute("SELECT * FROM emb_evidence WHERE evidence_id = ?", (item["evidence_id"],)).fetchone()
                if stored and stored["version"] == (item["updated_at"] or "") and stored["model"] == model:
                    if stored["vector"] is not None:
                        evidence_vectors.append(unpack(stored["vector"]))
                    continue
                if not token:
                    if stored is not None and stored["vector"] is not None:
                        evidence_vectors.append(unpack(stored["vector"]))
                    continue   # not connected: keep what was stored, read it next time
                self._step(f"Evaluatie {number} van {len(work)}: bewijsstuk lezen")
                text = evidence_text(conn, token, student_id, item["evidence_id"], detail=self.detail, files=self.files)
                name = anonymize(item["name"] or "Bewijsstuk", names)
                parts = chunks(f"{name}\n\n{anonymize(text, names)}") if text else []
                self._step(f"Evaluatie {number} van {len(work)}: embeddings maken")
                vectors = self._vectors(url, model, parts, threads)
                average = mean(vectors)
                with conn:
                    conn.execute("DELETE FROM emb_chunks WHERE source = 'evidence' AND evidence_id = ?", (item["evidence_id"],))
                    conn.executemany("INSERT INTO emb_chunks (student_id, source, evidence_id, part, text, vector, model) "
                                     "VALUES (?, 'evidence', ?, ?, ?, ?, ?)",
                                     [(student_id, item["evidence_id"], i, p, pack(v), model)
                                      for i, (p, v) in enumerate(zip(parts, vectors))])
                    conn.execute("INSERT OR REPLACE INTO emb_evidence (evidence_id, student_id, name, version, vector, model) "
                                 "VALUES (?, ?, ?, ?, ?, ?)", (item["evidence_id"], student_id, item["name"] or "",
                                                               item["updated_at"] or "", pack(average) if average else None, model))
                if average:
                    evidence_vectors.append(unpack(pack(average)))

            self._step(f"Evaluatie {number} van {len(work)}: embeddings maken")
            key = (target["request_id"], target["skill"])
            self_parts = chunks(anonymize(self_text, names))
            self_vectors = self._vectors(url, model, self_parts, threads)
            assessment = anonymize(plain_text(target["text"]), names)[:MAX_ASSESSMENT_CHARS] if target["assessed"] else ""
            assessment_vectors = self._vectors(url, model, [assessment], threads) if assessment.strip() else []
            profile = mean([unpack(pack(v)) for v in self_vectors] + evidence_vectors)
            signature = base if token else base + "|zonder-portflow"   # without Portflow: again next time
            with conn:
                conn.execute("DELETE FROM emb_chunks WHERE review_request_id = ? AND skill = ?", key)
                rows = [(student_id, "self", key[0], key[1], i, p, pack(v), model)
                        for i, (p, v) in enumerate(zip(self_parts, self_vectors))]
                rows += [(student_id, "assessment", key[0], key[1], 0, assessment, pack(v), model) for v in assessment_vectors]
                conn.executemany("INSERT INTO emb_chunks (student_id, source, review_request_id, skill, part, text, vector, model) "
                                 "VALUES (?, ?, ?, ?, ?, ?, ?, ?)", rows)
                conn.execute("INSERT OR REPLACE INTO emb_evaluations (review_request_id, skill, student_id, assessed, level, "
                             "date, evidence_ids, profile, signature, model, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                             (key[0], key[1], student_id, target["assessed"], target["level"], (target["date"] or "")[:10],
                              ",".join(str(i["evidence_id"]) for i in items), pack(profile) if profile else None,
                              signature, model, datetime.now(timezone.utc).isoformat()))
            self._set(done=number)

        if only is None:   # evidence no evaluation refers to any more
            used = {int(i) for r in conn.execute("SELECT evidence_ids FROM emb_evaluations") for i in r[0].split(",") if i}
            unused = [r[0] for r in conn.execute("SELECT evidence_id FROM emb_evidence") if r[0] not in used]
            with conn:
                for evidence_id in unused:
                    conn.execute("DELETE FROM emb_evidence WHERE evidence_id = ?", (evidence_id,))
                    conn.execute("DELETE FROM emb_chunks WHERE source = 'evidence' AND evidence_id = ?", (evidence_id,))

    # F8 ---------------------------------------------------------------------------------------------

    def _themes(self, conn: sqlite3.Connection) -> None:
        url, chat_model = ai_advice.settings(self.database)
        model = model_name(self.database)
        try:
            can_name = self.has_model(url, chat_model)
        except ollama.OllamaError:
            can_name = False
        options = ai_advice.model_options(self.database)
        for code in SKILLS:
            if is_own(self.database, code):   # spec 062, F6, F9: the user's themes are kept and grouped
                self._assign(conn, code)
                continue
            rows = conn.execute(
                "SELECT c.review_request_id, c.text, c.vector FROM emb_chunks c JOIN emb_evaluations ee "
                "ON ee.review_request_id = c.review_request_id AND ee.skill = c.skill "
                "WHERE c.source = 'assessment' AND c.skill = ? AND ee.assessed = 1 AND c.model = ? "
                "ORDER BY c.review_request_id", (code, model)).fetchall()
            signature = hashlib.sha1(json.dumps([model, can_name, [r[0] for r in rows]]).encode()).hexdigest()
            if db.get_setting(self.database, THEME_SIGNATURE.format(code)) == signature:
                continue
            groups = []
            if len(rows) >= MIN_THEME:
                self._step(f"Thema's maken bij {code}")
                vectors = [unpack(r["vector"]) for r in rows]
                k = max(2, min(6, round(math.sqrt(len(rows) / 2))))
                for members, centre in kmeans(vectors, k):
                    closest = sorted(members, key=lambda i: -_dot(vectors[i], centre))[:6]
                    name = ""
                    if can_name:
                        self._step(f"Thema's maken bij {code}: een naam bedenken")
                        name = theme_name(self.chat, url, chat_model, code, [rows[i]["text"] for i in closest], options)
                    best: dict[int, float] = {}
                    for i in members:   # per assessment its most similar chunk (spec 062, F8)
                        rid = rows[i]["review_request_id"]
                        best[rid] = max(best.get(rid, -1.0), _dot(vectors[i], centre))
                    groups.append((name, sorted(([rid, round(sim, 4)] for rid, sim in best.items()), key=lambda m: -m[1])))
            groups.sort(key=lambda g: -len(g[1]))
            with conn:
                conn.execute("DELETE FROM emb_themes WHERE skill = ?", (code,))
                conn.executemany("INSERT INTO emb_themes (skill, number, name, members) VALUES (?, ?, ?, ?)",
                                 [(code, n, name or f"Thema {n}", json.dumps(members))
                                  for n, (name, members) in enumerate(groups, start=1)])
            db.set_setting(self.database, THEME_SIGNATURE.format(code), signature)

    # Spec 062 ---------------------------------------------------------------------------------------

    def _regroup(self, conn: sqlite3.Connection) -> None:
        """F5: the user's themes get a (new) vector where needed, and their explanations again."""
        codes = [code for code in SKILLS if is_own(self.database, code)]
        url = ai_advice.settings(self.database)[0]
        model = model_name(self.database)
        if codes and not self.has_model(url, model):
            raise ollama.OllamaError(f"Het embeddingmodel {model} staat niet in Ollama. Open AI-overzicht instellen.")
        for number, code in enumerate(codes, start=1):
            self._step(f"Thema's indelen bij {code}", done=number - 1, total=len(codes))
            self._assign(conn, code)
        self._set(done=len(codes), total=len(codes))

    def _assign(self, conn: sqlite3.Connection, code: str) -> None:
        """F5, F9: per theme of this skill the own explanations at least THEME_SIMILARITY alike, most
        alike first; an explanation can fall under more than one theme."""
        url = ai_advice.settings(self.database)[0]
        model = model_name(self.database)
        themes = conn.execute("SELECT number, name, description, vector, model FROM emb_themes WHERE skill = ? "
                              "ORDER BY number", (code,)).fetchall()
        if not themes:
            return
        missing = [t for t in themes if t["vector"] is None or t["model"] != model]
        if missing:
            self._step(f"Thema's indelen bij {code}")
            threads = ai_advice.laptop(self.database)["threads"]
            vectors = self._vectors(url, model, [theme_text(t["name"], t["description"]) for t in missing], threads)
            with conn:
                conn.executemany("UPDATE emb_themes SET vector = ?, model = ? WHERE skill = ? AND number = ?",
                                 [(pack(v), model, code, t["number"]) for t, v in zip(missing, vectors)])
            themes = conn.execute("SELECT number, name, description, vector, model FROM emb_themes WHERE skill = ? "
                                  "ORDER BY number", (code,)).fetchall()
        chunks = [(r["review_request_id"], unpack(r["vector"])) for r in conn.execute(
            "SELECT c.review_request_id, c.vector FROM emb_chunks c JOIN emb_evaluations ee "
            "ON ee.review_request_id = c.review_request_id AND ee.skill = c.skill "
            "WHERE c.source = 'assessment' AND c.skill = ? AND ee.assessed = 1 AND c.model = ?", (code, model))]
        updates = []
        for t in themes:
            centre = unpack(t["vector"])
            best: dict[int, float] = {}
            for rid, vector in chunks:
                best[rid] = max(best.get(rid, -1.0), _dot(vector, centre))
            members = sorted(([rid, round(sim, 4)] for rid, sim in best.items() if sim >= THEME_SIMILARITY),
                             key=lambda m: -m[1])
            updates.append((json.dumps(members), code, t["number"]))
        with conn:
            conn.executemany("UPDATE emb_themes SET members = ? WHERE skill = ? AND number = ?", updates)


def theme_text(name: str, description: str) -> str:
    """Spec 062, F5: what is embedded of a theme."""
    return f"{name}. {description}".strip() if description else name


def is_own(database: str, code: str) -> bool:
    return bool(db.get_setting(database, THEME_OWN.format(code)))


def _clean(name: str, description: str) -> tuple[str, str] | None:
    name, description = " ".join(name.split())[:80], description.strip()[:1000]
    return (name, description) if name else None


def add_theme(database: str, code: str, name: str, description: str = "") -> bool:
    """Spec 062, F3: a new theme at the end; not grouped until "Opnieuw indelen"."""
    cleaned = _clean(name, description)
    if code not in SKILLS or cleaned is None:
        return False
    conn = db.connect(database)
    try:
        with conn:
            number = conn.execute("SELECT COALESCE(MAX(number), 0) + 1 FROM emb_themes WHERE skill = ?", (code,)).fetchone()[0]
            conn.execute("INSERT INTO emb_themes (skill, number, name, members, description) VALUES (?, ?, ?, '[]', ?)",
                         (code, number, *cleaned))
    finally:
        conn.close()
    db.set_setting(database, THEME_OWN.format(code), "1")
    return True


def save_theme(database: str, code: str, number: int, name: str, description: str = "") -> bool:
    """Spec 062, F2: a new name or description; the theme needs grouping again."""
    cleaned = _clean(name, description)
    if cleaned is None:
        return False
    conn = db.connect(database)
    try:
        with conn:
            changed = conn.execute("UPDATE emb_themes SET name = ?, description = ?, vector = NULL, model = NULL "
                                   "WHERE skill = ? AND number = ?", (*cleaned, code, number)).rowcount
    finally:
        conn.close()
    if changed:
        db.set_setting(database, THEME_OWN.format(code), "1")
    return bool(changed)


def delete_theme(database: str, code: str, number: int) -> bool:
    """Spec 062, F4: only the theme; the assessments stay."""
    conn = db.connect(database)
    try:
        with conn:
            deleted = conn.execute("DELETE FROM emb_themes WHERE skill = ? AND number = ?", (code, number)).rowcount
    finally:
        conn.close()
    if deleted:
        db.set_setting(database, THEME_OWN.format(code), "1")
    return bool(deleted)


def _dot(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def _normalized(v: list[float]) -> list[float]:
    norm = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / norm for x in v]


def kmeans(vectors: list[list[float]], k: int, rounds: int = 15, seed: int = 44) -> list[tuple[list[int], list[float]]]:
    """F8: groups of similar (normalized) vectors: spherical k-means with a fixed start, so the same
    assessments give the same themes. Returns (member indexes, centre) per non-empty group."""
    rng = random.Random(seed)
    centres = [vectors[rng.randrange(len(vectors))]]
    while len(centres) < k:   # k-means++: the next centre far from the ones so far
        distances = [min(1 - _dot(v, c) for c in centres) for v in vectors]
        total = sum(distances)
        if total <= 0:
            break
        pick, acc = rng.random() * total, 0.0
        for i, d in enumerate(distances):
            acc += d
            if acc >= pick:
                centres.append(vectors[i])
                break
    assignment = [-1] * len(vectors)
    for _ in range(rounds):
        changed = False
        for i, v in enumerate(vectors):
            best = max(range(len(centres)), key=lambda c: _dot(v, centres[c]))
            if best != assignment[i]:
                assignment[i], changed = best, True
        for c in range(len(centres)):
            members = [vectors[i] for i, a in enumerate(assignment) if a == c]
            if members:
                centres[c] = _normalized(mean(members))
        if not changed:
            break
    groups = []
    for c, centre in enumerate(centres):
        members = [i for i, a in enumerate(assignment) if a == c]
        if members:
            groups.append((members, centre))
    return groups


THEME_SYSTEM = ("Je krijgt een aantal toelichtingen van een coach of gildemeester bij beoordelingen van de vaardigheid {skill}. "
                "Geef in het Nederlands een korte naam, hoogstens zes woorden, voor wat deze toelichtingen gemeen hebben. "
                "Ontwikkelingsgericht en niet beoordelend; geen namen van personen.")


def theme_name(chat, url: str, model: str, code: str, texts: list[str], options: dict) -> str:
    """F8: a short name for a group, from the local language model; '' when it does not work."""
    question = "\n\n".join(f"Toelichting {i}:\n{t[:1500]}" for i, t in enumerate(texts, start=1))
    try:
        answer = chat(url, model, THEME_SYSTEM.format(skill=f"{code} ({NAMES[code]})"), question,
                      {"type": "object", "required": ["naam"], "properties": {"naam": {"type": "string"}}},
                      num_ctx=8192, num_thread=options.get("num_thread"), keep_alive=options.get("keep_alive"), timeout=600)
    except ollama.OllamaError:
        return ""
    name = str(answer.get("naam") or "").strip().strip(".") if isinstance(answer, dict) else ""
    return name[:80]


# For the pages (F3-F8, F10) ---------------------------------------------------------------------------

def available(conn: sqlite3.Connection) -> bool:
    """F10: whether there are embeddings of own assessments at all."""
    return conn.execute("SELECT 1 FROM emb_evaluations WHERE assessed = 1 LIMIT 1").fetchone() is not None


def _own_text(conn: sqlite3.Connection, request_id: int, skill: str, me: str | None) -> str:
    for r in conn.execute("SELECT assessor, text FROM evaluations WHERE review_request_id = ? AND skill = ? "
                          "AND kind = 'assessed'", (request_id, skill)):
        if is_me(r["assessor"], me):
            return plain_text(r["text"] or "")
    return ""


def _me(conn: sqlite3.Connection) -> str | None:
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (S_USER_NAME,)).fetchone()
    return row[0] if row else None


def _item(conn, row, skill: str, me: str | None, similarity: float | None = None) -> dict:
    return {"request_id": row["review_request_id"], "student": row["student"], "level": row["level"],
            "date": _nl(_day(row["date"])), "text": _own_text(conn, row["review_request_id"], skill, me),
            "similarity": round(similarity * 100) if similarity is not None else None}


def similar(conn: sqlite3.Connection, request_id: int, skill: str, k: int = NEIGHBOURS) -> dict | None:
    """F3, F4: the k own assessments of this skill most like this request, with the spread of their
    levels. None when this request has no profile yet."""
    use_vectors(conn)
    row = conn.execute("SELECT profile, model FROM emb_evaluations WHERE review_request_id = ? AND skill = ?",
                       (request_id, skill)).fetchone()
    if row is None or row["profile"] is None:
        return None
    me = _me(conn)
    rows = conn.execute(
        "SELECT ee.review_request_id, ee.level, ee.date, s.name AS student, vec_distance_cosine(ee.profile, ?) AS distance "
        "FROM emb_evaluations ee JOIN students s ON s.id = ee.student_id "
        "WHERE ee.skill = ? AND ee.assessed = 1 AND ee.profile IS NOT NULL AND ee.model = ? AND ee.review_request_id != ? "
        "ORDER BY distance LIMIT ?", (row["profile"], skill, row["model"], request_id, k)).fetchall()
    full = full_assessments(conn)   # embedded before this rule; the next full round removes them
    items = [_item(conn, r, skill, me, 1 - r["distance"]) for r in rows
             if r["distance"] is not None and r["review_request_id"] not in full]
    levels: dict[int, int] = {}
    for i in items:
        if i["level"] is not None:
            levels[i["level"]] = levels.get(i["level"], 0) + 1
    return {"items": items, "levels": sorted(levels.items())}


def history(conn: sqlite3.Connection, request_id: int, skill: str, student_id: int) -> list[dict]:
    """F7: the user's earlier assessments of this student for this skill, oldest first."""
    me = _me(conn)
    result = []
    for r in conn.execute("SELECT review_request_id, level, date, assessor, text FROM evaluations WHERE student_id = ? "
                          "AND skill = ? AND kind = 'assessed' AND review_request_id IS NOT NULL AND review_request_id != ? "
                          "ORDER BY date, id", (student_id, skill, request_id)):
        if is_me(r["assessor"], me):
            result.append({"request_id": r["review_request_id"], "level": r["level"], "date": _nl(_day(r["date"])),
                           "text": plain_text(r["text"] or "")})
    return result


def lookalikes(conn: sqlite3.Connection, request_id: int, skill: str) -> dict[int, dict]:
    """F7: per piece of evidence of this request, an earlier, different piece of evidence of the same
    student (in an assessment of the user) that is very much like it."""
    use_vectors(conn)
    row = conn.execute("SELECT student_id, evidence_ids FROM emb_evaluations WHERE review_request_id = ? AND skill = ?",
                       (request_id, skill)).fetchone()
    if row is None or not row["evidence_ids"]:
        return {}
    earlier: dict[int, tuple[int, str]] = {}   # evidence id -> (request id, date) of the latest assessment it was in
    for r in conn.execute("SELECT review_request_id, date, evidence_ids FROM emb_evaluations WHERE student_id = ? "
                          "AND assessed = 1 AND review_request_id != ? ORDER BY date", (row["student_id"], request_id)):
        for i in r["evidence_ids"].split(","):
            if i:
                earlier[int(i)] = (r["review_request_id"], r["date"])
    own = [int(i) for i in row["evidence_ids"].split(",") if i]
    result = {}
    for evidence_id in own:
        candidates = [i for i in earlier if i != evidence_id]
        mine = conn.execute("SELECT vector FROM emb_evidence WHERE evidence_id = ?", (evidence_id,)).fetchone()
        if not candidates or mine is None or mine["vector"] is None:
            continue
        marks = ", ".join("?" * len(candidates))
        best = conn.execute(f"SELECT evidence_id, name, vec_distance_cosine(vector, ?) AS distance FROM emb_evidence "
                            f"WHERE vector IS NOT NULL AND evidence_id IN ({marks}) ORDER BY distance LIMIT 1",
                            (mine["vector"], *candidates)).fetchone()
        if best and best["distance"] is not None and 1 - best["distance"] >= LOOKALIKE:
            other_request, day = earlier[best["evidence_id"]]
            result[evidence_id] = {"name": best["name"] or "Bewijsstuk", "date": _nl(_day(day)), "request_id": other_request}
    return result


def themes(conn: sqlite3.Connection, skill: str) -> dict:
    """F8: the themes of this skill, largest first (automatic) or in the user's order (spec 062), each
    with its assessments, most like the theme first (spec 062, F8); 'enough' False when there are
    fewer than MIN_THEME own assessments."""
    me = _me(conn)
    full = full_assessments(conn)   # spec 060: embedded before this rule; the next round removes them
    count = sum(1 for r in conn.execute("SELECT review_request_id FROM emb_evaluations WHERE skill = ? AND assessed = 1",
                                        (skill,)) if r[0] not in full)
    own = bool(conn.execute("SELECT 1 FROM settings WHERE key = ? AND value != ''", (THEME_OWN.format(skill),)).fetchone())
    result = []
    for t in conn.execute("SELECT * FROM emb_themes WHERE skill = ? ORDER BY number", (skill,)):
        scores: dict[int, float | None] = {}
        for m in json.loads(t["members"]):   # [id, similarity]; before spec 062 only ids
            rid, sim = (m[0], m[1]) if isinstance(m, list) else (m, None)
            if rid not in full:
                scores.setdefault(rid, sim)
        rows = conn.execute(
            f"SELECT ee.review_request_id, ee.level, ee.date, s.name AS student FROM emb_evaluations ee "
            f"JOIN students s ON s.id = ee.student_id WHERE ee.skill = ? AND ee.review_request_id IN "
            f"({', '.join('?' * len(scores))}) ORDER BY ee.date DESC", (skill, *scores)).fetchall() if scores else []
        items = [_item(conn, r, skill, me, scores[r["review_request_id"]]) for r in rows]
        items.sort(key=lambda i: -(i["similarity"] if i["similarity"] is not None else -1))
        result.append({"number": t["number"], "name": t["name"], "description": t["description"], "items": items,
                       "pending": own and t["vector"] is None})
    return {"enough": count >= MIN_THEME, "count": count, "themes": result, "own": own, "top": THEME_TOP}


def page(conn: sqlite3.Connection, request_id: int, codes: list[str], student_id: int | None) -> dict | None:
    """Everything of spec 060 for the evaluation page, per skill; None for an eindassessment (not
    embedded, so nothing to compare)."""
    if request_id in full_assessments(conn):
        return None
    if not available(conn) or not student_id:
        return {"available": False, "skills": {}}
    skills = {}
    for code in codes:
        skills[code] = {"similar": similar(conn, request_id, code), "history": history(conn, request_id, code, student_id),
                        "lookalikes": lookalikes(conn, request_id, code), "themes": themes(conn, code)}
    return {"available": True, "skills": skills}


def counts(conn: sqlite3.Connection) -> dict:
    """F9: what has been embedded."""
    def one(sql: str) -> int:
        return conn.execute(sql).fetchone()[0]
    return {"assessments": one("SELECT COUNT(*) FROM emb_evaluations WHERE assessed = 1"),
            "open": one("SELECT COUNT(*) FROM emb_evaluations WHERE assessed = 0"),
            "evidence": one("SELECT COUNT(*) FROM emb_evidence"),
            "chunks": one("SELECT COUNT(*) FROM emb_chunks")}
