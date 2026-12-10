"""AI-overzicht bij een evaluatie (spec 040): collect the material of one review request, replace the
names, ask the local model (Ollama) for an advice per skill, check the answer and keep the last one.

Everything stays on the laptop: Portflow is only asked for the evidence (as on the evaluation page),
and the model runs in Ollama on the laptop itself (ollama.py). Labels are Dutch.
"""

import base64
import json
import re
import sqlite3
import threading
import time
from datetime import date, datetime, timezone

from . import ai_log, claude_ai, db, evaluation_page, evidence, evidence_files, file_text, lef, ollama
from .evidence import plain_text
from .hide_names import anonymize, numbers
from .overview import semester_period
from .portflow_connection import S_USER_NAME
from .progress import name_key
from .skills import NAMES, SKILLS

BUDGET_CHARS = 80000        # F8: about 3.5 characters per token; the default, F30 sets it per advice
MAX_IMAGES = 6
MAX_IMAGE_BYTES = 4 * 1024 * 1024

SYSTEM = (   # spec 067, F3: an overview, no level (after Morris' spec 061, plus "Samenhang")
    "Je helpt een coach of gildemeester van de HBO-ICT-opleiding Open-ICT in Utrecht bij het voorbereiden van een "
    "beoordeling. Geef in je eerste antwoord per gevraagde vaardigheid een overzicht in deze volgorde:\n"
    "1. Een kort overzicht van wat de student heeft gedaan. Is er eerder een evaluatie geweest, noem dan het verschil "
    "ten opzichte van de vorige evaluatie(s): beschrijf het verschil in wat de student deed en hoe de student "
    "redeneert, niet in niveaus.\n"
    "2. Een vertaalslag van de argumentatielijn in de zelfevaluatie: waarom denkt de student een bepaald niveau "
    "te hebben bereikt?\n"
    "3. Welke feedback heeft de student ontvangen op de bewijsstukken die de student noemt (positief, neutraal of "
    "negatief)?\n"
    "4. Samenhang: welke beweringen in de zelfevaluatie worden gesteund door welk bewijsstuk en welke feedback? "
    "Waar ontbreekt die steun, en waar spreken zelfevaluatie, bewijsstukken en feedback elkaar tegen?\n\n"
    "Je schrijft voor de coach of gildemeester. Geef geen niveau-indicatie: de coach of gildemeester wil weten wat de "
    "student heeft gedaan en hoe het interne beeld van de student eruitziet. Wat was het gedachtegoed?\n\n"
    "Schrijfstijl:\n"
    "- Vermijd vage woorden (weasel words).\n"
    "- Hak het op in hoofdstukken.\n"
    "- Noem geen LEF-niveaus; je mag wel LEF-omschrijvingen uitlichten.\n"
    "- Kijk verder dan de letterlijke LEF-omschrijving: ook naar de filosofie achter de vaardigheid.\n"
    "- Je rol is niet de student te verdedigen, maar de coach of gildemeester informatie te geven, zodat die minder "
    "hoeft te lezen.\n"
    "- Je mag citeren uit het werk van de student. Vermeld dan tussen haakjes waar het citaat stond, bijvoorbeeld "
    "\"citaat\" (dit stond in document x, of in de feedback bij x).\n"
    "- Baseer je alleen op het aangeleverde materiaal en verzin niets.\n"
    "- Antwoord in het Nederlands, in Markdown."
)


S_PROMPT = "ai_prompt"                  # F18: the general instruction, if the user changed it
SKILL_PROMPT = "ai_prompt_{}"           # F19: an addition per skill
S_PREVIOUS_PROMPT = "ai_prompt_previous"           # spec 067, F13: what the update replaced
S_PROMPT_REPLACED = "ai_prompt_replaced"           # spec 067, F13: looked for once
PROMPT_SETTINGS = (S_PROMPT, S_PREVIOUS_PROMPT, S_PROMPT_REPLACED, *(SKILL_PROMPT.format(code) for code in SKILLS))

# Spec 067, F13: the standard instruction up to version 0.22, which asked for a level.
OLD_SYSTEM = (
    "Je helpt een coach of gildemeester van de HBO-ICT-opleiding Open-ICT bij het voorbereiden van een beoordeling. "
    "Geef per gevraagde vaardigheid een advies over het niveau: 0 is startniveau, daarna 1 tot en met 4. "
    "De LEF-teksten zijn de maatstaf: een niveau past als het materiaal laat zien wat de LEF-tekst van dat niveau beschrijft. "
    "Baseer je alleen op het aangeleverde materiaal. Verzin niets: noem alleen bewijsstukken, feedback en handelingen die in "
    "het materiaal staan, en noem bewijsstukken bij hun naam. Ontbreekt er bewijs, zeg dat dan. "
    "Schrijf in het Nederlands, kort, ontwikkelingsgericht en niet beoordelend, gericht aan de coach. "
    "Geef bij 'ontbreekt' wat er nog ontbreekt voor het gevraagde niveau of wat de student kan doen om verder te komen. "
    "Het is een advies: de coach of gildemeester beslist."
)


def _same_text(text: str) -> str:
    """A browser sends other line endings; spaces and line breaks do not make a text different."""
    return " ".join(text.split())


def save_system_prompt(database: str, text: str) -> None:
    """F18: an unchanged standard text is not an own instruction, so that a newer one arrives by itself."""
    text = text.replace("\r\n", "\n").strip()
    db.set_setting(database, S_PROMPT, "" if _same_text(text) == _same_text(SYSTEM) else text)


def replace_old_prompt(conn: sqlite3.Connection) -> bool:
    """Spec 067, F13: once, an instruction based on the old standard text makes way for the new one;
    the old text is kept to copy from. Runs in the migration. True if one was replaced."""
    if conn.execute("SELECT 1 FROM settings WHERE key = ?", (S_PROMPT_REPLACED,)).fetchone():
        return False
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (S_PROMPT,)).fetchone()
    old = row is not None and _same_text(row["value"] or "").startswith(_same_text(OLD_SYSTEM))
    if old:
        conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
                     (S_PREVIOUS_PROMPT, row["value"].replace("\r\n", "\n").strip()))
        conn.execute("DELETE FROM settings WHERE key = ?", (S_PROMPT,))
    conn.execute("INSERT INTO settings (key, value) VALUES (?, '1')", (S_PROMPT_REPLACED,))
    return old


def system_prompt(database: str) -> str:
    """F18: the user's own general instruction, or the standard one."""
    return (db.get_setting(database, S_PROMPT) or "").strip() or SYSTEM


def skill_prompts(database: str) -> dict[str, str]:
    """F19: per skill the user's addition (only the ones filled in)."""
    result = {}
    for code in SKILLS:
        text = (db.get_setting(database, SKILL_PROMPT.format(code)) or "").strip()
        if text:
            result[code] = text
    return result


# Spec 067, F2: the model only sees the field names of the schema, so say what goes in "tekst";
# without this a model filled in just the name of the skill.
ANSWER_FORMAT = ('Zet per vaardigheid in het veld "code" de code en in het veld "tekst" het volledige overzicht, '
                 "in Markdown met de hoofdstukken uit de opdracht. Alleen de naam van de vaardigheid is geen overzicht.")


def schema(codes: list[str]) -> dict:
    """Spec 067, F2: per requested skill a free text in Markdown."""
    fields = {"code": {"type": "string", "enum": codes}, "tekst": {"type": "string"}}
    return {"type": "object", "required": ["vaardigheden"], "properties": {"vaardigheden": {
        "type": "array", "items": {"type": "object", "required": list(fields), "additionalProperties": False,
                                   "properties": fields}}},
            "additionalProperties": False}


SERVICES = {"lokaal": "Lokaal model (Ollama)", "claude": "Claude (Anthropic, via internet)"}


def model_label(model: str) -> str:
    """F27, F14: the model name, with "(aangeraden)" for the recommended one."""
    return f"{model} (aangeraden)" if model == ollama.DEFAULT_MODEL else model


def choice_key(service: str, model: str | None = None) -> str:
    """F14: the value in the choice on the evaluation page: "lokaal:<model>" or "claude"."""
    return f"lokaal:{model}" if service == "lokaal" and model else service


def parse_choice(key: str, database: str) -> tuple[str, str | None]:
    """F14: (service, model) of a choice; plain "lokaal" means the default model."""
    service, _, model = (key or "").partition(":")
    if service == "lokaal":
        return service, model or settings(database)[1]
    return service, None


def available(database: str, user_name: str | None = None, installed: list[dict] | None = None) -> list[dict]:
    """F14: the AIs that are set up, for the choice on the evaluation page: every language model in Ollama apart
    (the default first), then Claude, only for the allowed Portflow user (F22). `installed`: the models Ollama
    already gave (spec 070, F3), so it is not asked again; without it Ollama is asked."""
    result = []
    url, default = settings(database)
    if installed is None:
        try:
            installed = ollama.models(url)
        except ollama.OllamaError:
            installed = []
    names = [m["name"] for m in installed]
    for name in sorted(names, key=lambda n: (n != default, n)):
        result.append({"key": choice_key("lokaal", name), "label": f"Lokaal model · {model_label(name)}",
                       "external": False, "default": name == default})
    if claude_ai.ready(database) and claude_ai.allowed(user_name):
        result.append({"key": "claude", "label": f"Claude · {claude_ai.MODEL} (via internet)", "external": True})
    return result


def laptop(database: str) -> dict:
    """F29-F31: how much of the laptop the local model may use: {'threads', 'context', 'unload'}."""
    try:
        threads = int(db.get_setting(database, ollama.S_THREADS) or 0)
    except ValueError:
        threads = 0
    threads = min(threads, ollama.cores()) if threads >= 1 else ollama.default_threads()
    context = db.get_setting(database, ollama.S_CONTEXT) or ollama.DEFAULT_CONTEXT
    if context not in ollama.CONTEXTS:
        context = ollama.DEFAULT_CONTEXT
    try:
        wait = int(db.get_setting(database, ollama.S_WAIT) or 0)
    except ValueError:
        wait = 0
    low, high = ollama.WAIT_MINUTES
    wait = wait if low <= wait <= high else ollama.DEFAULT_WAIT
    return {"threads": threads, "context": context, "unload": db.get_setting(database, ollama.S_UNLOAD) == "1",
            "wait": wait}


def model_options(database: str) -> dict:
    """F29-F31: the extra arguments for ollama.chat; the budget of F8 goes along with the context."""
    own = laptop(database)
    num_ctx, budget = ollama.CONTEXTS[own["context"]]
    return {"num_ctx": num_ctx, "budget": budget, "num_thread": own["threads"],
            "keep_alive": 0 if own["unload"] else None, "timeout": own["wait"] * 60}


def settings(database: str) -> tuple[str, str]:
    """F11: the address of Ollama and the chosen model."""
    return (db.get_setting(database, ollama.S_URL) or ollama.DEFAULT_URL,
            db.get_setting(database, ollama.S_MODEL) or ollama.DEFAULT_MODEL)


# Names (F3) ----------------------------------------------------------------------------------------

def replacements(conn: sqlite3.Connection, student_name: str) -> dict[str, str]:
    """The student -> "Student"; coaches and guild masters -> "Coach 1", "Gildemeester 1"; the user ->
    "de beoordelaar"; other known names (fellow students, authors of feedback) -> "Medestudent N"."""
    names: dict[str, str] = {}
    me = next((r[0] for r in conn.execute("SELECT value FROM settings WHERE key = ?", (S_USER_NAME,)) if r[0]), None)
    if me:
        names[me] = "de beoordelaar"
    if student_name:
        names[student_name] = "Student"
        first = student_name.split()[0]
        if len(first) >= 3:
            names.setdefault(first, "Student")
    counters = {"Coach": 0, "Gildemeester": 0}
    for row in conn.execute("SELECT name, is_coach, is_guild_master FROM staff ORDER BY id"):
        if row["name"] and row["name"] not in names and name_key(row["name"]) != name_key(me):
            label = "Gildemeester" if row["is_guild_master"] and not row["is_coach"] else "Coach"
            counters[label] += 1
            names[row["name"]] = f"{label} {counters[label]}"
    others = 0
    for name in numbers(conn):
        if name not in names:
            others += 1
            names[name] = f"Medestudent {others}"
    return names


def restore(text: str, names: dict[str, str]) -> str:
    """F23: undo the name replacement in the AI output, so the real names are shown again.
    names is real -> placeholder (as used before sending). A single-word placeholder ("Student")
    is matched case-sensitively so a generic "de student" stays; multi-word placeholders
    ("Coach 1", "de beoordelaar") case-insensitively. Longest placeholder first, whole words."""
    if not text or not names:
        return text
    # When two names map to the same placeholder (the student's full name and first name both to
    # "Student"), restore to the longest real name.
    by_placeholder: dict[str, str] = {}
    for real, placeholder in names.items():
        if placeholder and (placeholder not in by_placeholder or len(real) > len(by_placeholder[placeholder])):
            by_placeholder[placeholder] = real
    for placeholder, real in sorted(by_placeholder.items(), key=lambda kv: len(kv[0]), reverse=True):
        flags = 0 if placeholder.isalnum() else re.IGNORECASE   # bare word: exact case only
        text = re.sub(r"(?<!\w)" + re.escape(placeholder) + r"(?!\w)", lambda _m: real, text, flags=flags)
    return text


# Collecting the material (F2, F7, F8) ------------------------------------------------------------------

def _plain(html_text: str | None) -> str:
    return plain_text(html_text or "")


def _lef_plain(code: str) -> str:
    parts = [f"Over de vaardigheid:\n{lef.intro(code)}"] if lef.intro(code) else []   # spec 067, F9
    for level in (1, 2, 3, 4):
        text = lef.level_text(code, level)
        if text:
            parts.append(f"Niveau {level} – {text['title']}:\n" + re.sub(r"\n{2,}", "\n", plain_text(
                text["html"].replace("</li>", "</li>\n").replace("<li>", "- "))))
    return "\n\n".join(parts)


def overview(data: dict) -> dict:
    """F2: what goes to the model, as counts (before asking; the files are read while asking)."""
    skills = data["skills"]
    evidence_ids = {e["id"] for s in skills for e in s["tagged_evidence"]}   # spec 067, F10
    files = {e["id"] for s in skills for e in s["tagged_evidence"] if e["raw_kind"] == "file"}
    return {"skills": len(skills), "evidence": len(evidence_ids), "files": len(files),
            "earlier": sum(len(s["earlier_in_period"]) for s in skills),   # spec 067, F8
            "feedback": sum(1 + t["replies"] for s in skills for t in s["tagged_threads"] if t.get("is_request", True)),
            "remarks": sum(1 for s in skills for t in s["tagged_threads"] if not t.get("is_request", True))}   # spec 043, F5


def collect(conn: sqlite3.Connection, database: str, token: str | None, request_id: int, today: date,
            progress=None, *, vision: bool = True, detail=evidence.detail, files=evidence_files) -> dict:
    """Everything about the request as text, names not yet replaced. Returns
    {'codes', 'student', 'sections', 'evidence': [...], 'images': [...], 'counts', 'names_only': [...]}."""
    start, end, _ = semester_period(conn, today)
    data = evaluation_page.build(conn, request_id, today, start, end)
    if data is None or not data["skills"]:
        raise ollama.OllamaError("Van dit verzoek zijn geen vaardigheden bekend; klik eerst op Verversen.")
    r, student_id = data["request"], data["request"]["student_id"]
    note = conn.execute("SELECT note FROM received_requests WHERE review_request_id = ?", (request_id,)).fetchone()
    feedback_text = _feedback_texts(conn, student_id, None, None)   # spec 067, F10: all feedback on tagged evidence
    feedback_short = _feedback_texts(conn, student_id, None, None, short=True)   # F36
    extra = skill_prompts(database)   # F19

    head = [f'Evaluatieverzoek "{r["title"]}" van {r["student"]}, ingediend {r["submitted"]}.']
    if note and _plain(note["note"]):
        head.append("Toelichting van de student:\n" + _plain(note["note"]))
    for g in r["general"]:   # spec 037, F10: the general comments of the self-evaluation and assessments
        head.append(f"Algemene toelichting bij de evaluatie, door {g['author']} ({g['role']}):\n" + _plain(g["raw"]))
    sections, parts, contents, images, names_only = [], [], [], [], []
    all_evidence = {}
    for s in data["skills"]:
        lines = [f"## Vaardigheid {s['code']} ({s['name']})",
                 f"Beoordeeld door: {s['assessor']}. Hoogste behaalde niveau tot nu toe: "
                 f"{s['current'] if s['current'] is not None else 'nog geen'}. De student vraagt niveau: "
                 f"{s['claimed'] if s['claimed'] is not None else 'niet aangegeven'}.",
                 "Zelfevaluatie van de student:\n" + (_plain(s["self_text"]) or "(geen tekst)"),
                 "LEF-teksten (de maatstaf):\n" + _lef_plain(s["code"])]
        if s["code"] in extra:
            lines.append(f"Waar de beoordelaar bij {s['code']} in het bijzonder op wil letten:\n{extra[s['code']]}")
        # F36: earlier assessments and feedback can be shortened (oldest first): a full and a short form.
        # Spec 067, F8: only those of the current semester, so the AI compares with the previous one.
        earlier = [{"full": f"- niveau {e['level']} op {e['date']} door {e['author']} ({e['role']}): "
                            f"{_plain(e['text']) or '(geen tekst)'}",
                    "short": f"- niveau {e['level']} op {e['date']} door {e['author']} ({e['role']}): (tekst weggelaten)"}
                   for e in s["earlier_in_period"]]
        # Spec 067, F10: only the evidence the student tags, in the order of tagging, and the feedback on it
        evidence_line = ("Bewijsstukken die de student bij deze vaardigheid noemt (de inhoud staat verderop):\n" + "\n".join(
            f"- {e['name']} ({e['kind']}, toegevoegd {e['created']})" for e in s["tagged_evidence"])) \
            if s["tagged_evidence"] else "Bewijsstukken die de student bij deze vaardigheid noemt: geen."
        feedback = [{"full": feedback_text[t["id"]], "short": feedback_short[t["id"]]}
                    for t in s["tagged_threads"] if t["id"] in feedback_text]   # newest first
        part = {"core": lines, "earlier": earlier, "evidence": evidence_line, "feedback": feedback}
        parts.append(part)
        sections.append(_section(part, set()))
        for e in s["tagged_evidence"]:
            all_evidence.setdefault(e["id"], dict(e, skills=[]))["skills"].append(s["code"])

    # F7: the contents of the evidence, newest first per skill (F8 trims them later).
    total = len(all_evidence)
    for number, (evidence_id, e) in enumerate(all_evidence.items(), start=1):
        if progress:
            progress(f"Bewijsstukken lezen ({number} van {total})", number, total)
        details, _ = detail(conn, student_id, evidence_id, token)
        if not details:
            names_only.append(e["name"])
            continue
        # Spec 067, F11: the text of the evidence and every file under it, each with its own heading.
        texts = [f"[tekst van het bewijsstuk]\n{_plain(details['text'])}"] if details.get("text") else []
        file_list = details.get("files") or []
        if file_list:
            texts.insert(0, f"Dit bewijsstuk heeft {len(file_list)} bestand{'en' if len(file_list) != 1 else ''}: "
                            + ", ".join(f["name"] for f in file_list) + ".")
        for f in file_list:
            kind = f["display"]
            try:
                if kind == "image" and vision and len(images) < MAX_IMAGES:
                    path, mime = files.shown_file(database, conn, token, student_id, details["portfolio_id"], f["id"])
                    data_bytes = path.read_bytes()
                    if len(data_bytes) <= MAX_IMAGE_BYTES and mime in ("image/png", "image/jpeg", "image/gif", "image/webp"):
                        placeholder = f"[afbeelding {f['name']}: meegestuurd als afbeelding {len(images) + 1}]"
                        images.append({"name": f"{e['name']} – {f['name']}", "mime": mime,
                                       "data": base64.b64encode(data_bytes).decode(), "placeholder": placeholder,
                                       "dropped": f"[afbeelding {f['name']}: niet meegestuurd, te weinig ruimte]"})
                        texts.append(placeholder)
                        continue
                elif file_text.readable(f["mime"]):
                    raw = files.original_bytes(conn, token, student_id, details["portfolio_id"], f["id"])
                    text = file_text.text_of(raw, f["mime"])
                    if text:
                        texts.append(f"[bestand {f['name']}]\n{text}")
                        continue
            except evidence_files.FileError:
                pass
            texts.append(f"[bestand {f['name']}: inhoud niet gelezen]")
            names_only.append(f"{e['name']} – {f['name']}")
        if details.get("url"):
            texts.append(f"[link naar {details['url']}]")
        contents.append({"name": e["name"], "skills": e["skills"], "text": "\n".join(texts) or "(geen inhoud)"})

    counts = overview(data)
    return {"codes": data["codes"], "student": r["student"], "head": "\n".join(head), "sections": sections,
            "parts": parts, "contents": contents, "images": images, "names_only": names_only, "counts": counts}


def _section(part: dict, shortened: set) -> str:
    """One skill as text; the earlier assessments and feedback in `shortened` ((kind, index)) only
    with who, role and date (F36)."""
    lines = list(part["core"])
    if part["earlier"]:
        lines.append("Eerdere beoordelingen dit semester (nieuwste eerst):\n" + "\n".join(
            e["short"] if ("earlier", i) in shortened else e["full"] for i, e in enumerate(part["earlier"])))
    else:
        lines.append("Eerdere beoordelingen dit semester: geen.")
    lines.append(part["evidence"])
    if part["feedback"]:
        lines.append("Feedbackvragen, opmerkingen en reacties op deze bewijsstukken:\n" + "\n".join(
            t["short"] if ("feedback", i) in shortened else t["full"] for i, t in enumerate(part["feedback"])))
    return "\n\n".join(lines)


def _feedback_texts(conn, student_id: int, start: date | None, end: date | None, short: bool = False) -> dict[int, str]:
    """F2: the feedback requests and (spec 043, F5) the remarks on the evidence, with their replies,
    per top-level comment id; names are replaced later (F3). With `short` (F36) without the texts."""
    plain_text = (lambda _text: "(tekst weggelaten)") if short else globals()["plain_text"]
    from .feedback import ROLES, _remarks, _requests
    result = {}
    names = {r["evidence_id"]: r["name"] for r in conn.execute(
        "SELECT evidence_id, name FROM evidence_items WHERE student_id = ?", (student_id,))}
    version = lambda c: f", bij versie {c['version']}" if c.get("version") else ""
    for request in _requests(conn, student_id, start, end):
        lines = [f"- Feedbackvraag bij {names.get(request['evidence_id'], 'een bewijsstuk')} van {request['author_name']}"
                 f"{version(request)}: {plain_text(request['text'])}"]
        lines += [f"  - Reactie van {reply['author_name']} ({reply['role']}): {plain_text(reply['text'])}"
                  for reply in request["replies"]]
        result[request["comment_id"]] = "\n".join(lines)
    for remark in _remarks(conn, student_id, start, end):
        lines = [f"- Opmerking bij {names.get(remark['evidence_id'], 'een bewijsstuk')} van {remark['author_name']} "
                 f"({ROLES[remark['role']]}){version(remark)}: {plain_text(remark['text'])}"]
        lines += [f"  - Reactie van {reply['author_name']} ({ROLES[reply['role']]}): {plain_text(reply['text'])}"
                  for reply in remark["replies"]]
        result[remark["comment_id"]] = "\n".join(lines)
    return result


CHARS_PER_TOKEN = 3          # F36: careful; plain Dutch text is about 4, text from files less
IMAGE_TOKENS = 850           # F36: measured: 800x600 about 220, 1600x1200 about 830
ANSWER_TOKENS = 1000         # F36: room for the answer: this plus ANSWER_TOKENS_PER_SKILL per skill
ANSWER_TOKENS_PER_SKILL = 700


def prompt(material: dict, names: dict[str, str],
           budget: int | None = None, max_tokens: int | None = None,
           system_chars: int = 0) -> tuple[str, list[dict], dict]:
    """F3, F8: the question for the model with the names replaced. Returns (text, images as {'data', 'mime'}, counts).

    With `max_tokens` (F36, a local model) everything is measured in tokens: the instruction
    (`system_chars`), the fixed part, the contents of the evidence, the images and room for the
    answer. What does not fit is left out in this order: images (the last first), the contents of
    the evidence (F8), then the text of the oldest earlier assessments and feedback. Without it
    (Claude) only the contents are limited, to `budget` characters (F8)."""
    parts = material.get("parts") or []
    images = list(material["images"])
    tail = []
    tail.append("Geef nu per vaardigheid (" + ", ".join(material["codes"]) + ") het overzicht.")   # spec 067
    tail.append(ANSWER_FORMAT)

    def fixed_text(shortened: set) -> str:
        sections = [_section(p, {(kind, rank) for (j, kind, rank) in shortened if j == i})
                    for i, p in enumerate(parts)] if parts else material["sections"]
        return anonymize(material["head"] + "\n\n" + "\n\n".join(sections), names)

    shortened: set = set()
    fixed = fixed_text(shortened)
    tail_chars = sum(len(t) + 2 for t in tail)
    contents = [dict(c, text=anonymize(c["text"], names), name=anonymize(c["name"], names)) for c in material["contents"]]
    dropped_images: list[str] = []
    if max_tokens is None:
        room = max(0, (budget or BUDGET_CHARS) - len(fixed) - 2000)   # F8, F30
    else:
        answer = ANSWER_TOKENS + ANSWER_TOKENS_PER_SKILL * len(material["codes"])
        limit = max(0, (max_tokens - answer) * CHARS_PER_TOKEN - system_chars - tail_chars)   # characters for the rest
        content_chars = sum(len(c["text"]) + len(c["name"]) + 20 for c in contents) + 100
        image_chars = IMAGE_TOKENS * CHARS_PER_TOKEN
        # 1. images, the last first (they keep their numbers)
        while images and len(fixed) + content_chars + len(images) * image_chars > limit:
            dropped = images.pop()
            dropped_images.append(anonymize(dropped["name"], names))
            for c in contents:
                c["text"] = c["text"].replace(anonymize(dropped.get("placeholder", ""), names) or "\0",
                                              anonymize(dropped.get("dropped", ""), names))
        # 2. the contents of the evidence (F8), within what is left
        room = limit - len(fixed) - len(images) * image_chars - 2000
        # 3. the text of the oldest earlier assessments and feedback, until the fixed part fits
        if room < 0:
            ranked = sorted(((rank, i, kind) for i, p in enumerate(parts) for kind in ("earlier", "feedback")
                             for rank in range(len(p[kind]))), reverse=True)   # newest is rank 0: oldest first
            for rank, i, kind in ranked:
                if len(fixed) + 2000 <= limit:
                    break
                shortened.add((i, kind, rank))
                fixed = fixed_text(shortened)
            room = max(0, limit - len(fixed) - 2000)
    # F8: per skill the same room, newest first; what does not fit goes with its name only.
    per_item = room // max(1, len(contents))
    shown, cut = [], []
    used = 0
    for c in contents:
        text = c["text"]
        if used >= room:
            cut.append(c["name"])
            continue
        if len(text) > per_item and len(contents) > 1:
            text = text[:max(per_item, 2000)] + " […ingekort]"
        text = text[:room - used]
        used += len(text)
        shown.append(f"### {c['name']} (bij {', '.join(c['skills'])})\n{text}")
    result = [fixed]
    if shown:
        result.append("# Inhoud van de bewijsstukken\n\n" + "\n\n".join(shown))
    if cut:
        result.append("Van deze bewijsstukken past de inhoud niet; alleen de naam: " + ", ".join(cut))
    if dropped_images:
        result.append("Deze afbeeldingen zijn niet meegestuurd (te weinig ruimte): " + ", ".join(dropped_images))
    result += tail
    counts = dict(material["counts"], cut=len(cut), names_only=[anonymize(n, names) for n in material["names_only"]],
                  images=len(images), images_dropped=len(dropped_images), shortened=len(shortened))   # F39
    return "\n\n".join(result), [{"data": i["data"], "mime": i["mime"]} for i in images], counts


def estimated_tokens(text: str, images: list, system_chars: int = 0) -> int:
    """F36: the estimate used above, for the log and the tests."""
    return (len(text) + system_chars) // CHARS_PER_TOKEN + len(images) * IMAGE_TOKENS


def _only_name(text: str, code: str) -> bool:
    """Spec 067, F2: a "text" that is only the code and/or name of the skill (e.g. "Reflecteren", "## RE")."""
    words = re.sub(r"[\W_]+", " ", text).lower().split()
    return set(words) <= {code.lower(), *NAMES[code].lower().split()}


def check(answer: dict, codes: list[str]) -> list[dict]:
    """Spec 067, F2: a non-empty text for the requested skills, in the order OC ... RE."""
    if not isinstance(answer, dict) or not isinstance(answer.get("vaardigheden"), list):
        raise ollama.OllamaError("Het model gaf geen bruikbaar overzicht. Probeer het opnieuw.")
    found = {}
    for item in answer["vaardigheden"]:
        if not isinstance(item, dict) or item.get("code") not in codes or item["code"] in found:
            continue
        text = str(item.get("tekst") or "").strip()
        if text and not _only_name(text, item["code"]):
            found[item["code"]] = {"code": item["code"], "name": NAMES[item["code"]], "text": text}
    if not found:
        raise ollama.OllamaError("Het model gaf geen bruikbaar overzicht. Probeer het opnieuw.")
    return [found[c] for c in SKILLS if c in found]


# Keeping the advice (F9) -------------------------------------------------------------------------

def duration(seconds: int | None) -> str:
    """F20: '45 s', '1 min 12 s'."""
    if seconds is None:
        return ""
    minutes, rest = divmod(int(seconds), 60)
    return f"{minutes} min {rest} s" if minutes else f"{rest} s"


def saved(conn: sqlite3.Connection, request_id: int) -> dict | None:
    row = conn.execute("SELECT * FROM ai_advice WHERE review_request_id = ?", (request_id,)).fetchone()
    if row is None:
        return None
    moment = datetime.fromisoformat(row["created_at"]).astimezone()
    names = json.loads(row["names"] or "{}")   # F23: the real names go back into what is shown
    judgment = json.loads(row["judgment"] or "{}")   # spec 040, F25: only in an advice of the old form
    skills = []
    for s in json.loads(row["advice"]):
        if "text" in s:   # spec 067, F2
            skills.append(dict(s, text=restore(s["text"], names)))
        else:             # spec 067, F6: an advice of the old form stays as it was
            skills.append(dict(s, legacy=True, reasoning=restore(s["reasoning"], names),
                               missing=restore(s["missing"], names),
                               difference=restore(s.get("difference", ""), names), own=judgment.get(s["code"])))
    counts = json.loads(row["counts"])
    counts["names_only"] = [restore(n, names) for n in counts.get("names_only", [])]
    conversation = [{"question": turn["question"], "answer": restore(turn["answer"], names),
                     "date": turn.get("date", ""), "duration": duration(turn.get("seconds"))}
                    for turn in json.loads(row["conversation"] or "[]")]
    return {"model": row["model"], "service": row["service"], "service_label": SERVICES.get(row["service"], row["service"]),
            "date": f"{moment.day}-{moment.month}-{moment.year} {moment:%H:%M}",
            "duration": duration(row["seconds"]), "can_ask": bool(row["prompt"]),
            "conversation": conversation, "skills": skills, "counts": counts}


def save(database: str, request_id: int, model: str, skills: list[dict], counts: dict, service: str = "lokaal",
         seconds: int | None = None, prompt_text: str | None = None, names: dict[str, str] | None = None) -> None:
    """F9: a new advice replaces the old one and its conversation (F21). `names` (F23) is the name
    replacement used, kept to show the real names again; the stored advice itself stays anonymized
    (it is sent back to the AI for follow-up questions)."""
    conn = db.connect(database)
    try:
        with conn:
            conn.execute("INSERT OR REPLACE INTO ai_advice (review_request_id, model, created_at, advice, counts, service, "
                         "seconds, prompt, conversation, names, judgment) VALUES (?, ?, ?, ?, ?, ?, ?, ?, '[]', ?, ?)",
                         (request_id, model, datetime.now(timezone.utc).isoformat(), json.dumps(skills), json.dumps(counts),
                          service, seconds, prompt_text, json.dumps(names or {}), "{}"))
    finally:
        conn.close()


def add_turn(database: str, request_id: int, question: str, question_anon: str, answer: str, seconds: int) -> None:
    """F21: keep a follow-up question (the real one for showing, the anonymized one for the AI history,
    F23) with its answer (anonymized; the real names are put back when shown)."""
    conn = db.connect(database)
    try:
        with conn:
            row = conn.execute("SELECT conversation FROM ai_advice WHERE review_request_id = ?", (request_id,)).fetchone()
            turns = json.loads(row["conversation"] or "[]") if row else []
            moment = datetime.now(timezone.utc).astimezone()
            turns.append({"question": question, "question_anon": question_anon, "answer": answer, "seconds": seconds,
                          "date": f"{moment.day}-{moment.month}-{moment.year} {moment:%H:%M}"})
            conn.execute("UPDATE ai_advice SET conversation = ? WHERE review_request_id = ?", (json.dumps(turns), request_id))
    finally:
        conn.close()


FOLLOW_UP = ("Hieronder volgen vervolgvragen van de coach over jouw overzicht. Antwoord in het Nederlands, kort en "
             "concreet, op basis van hetzelfde materiaal. Verzin niets; zeg het als het materiaal geen antwoord geeft. "
             "Antwoord in gewone tekst, zonder JSON.")


def _history(row, question: str) -> list[dict]:
    """F21: the advice and the conversation so far as messages, then the new question."""
    advice = json.loads(row["advice"])
    if advice and "text" in advice[0]:   # spec 067, F5
        first = "\n\n".join(f"## {a['code']} ({a['name']})\n{a['text']}" for a in advice)
    else:
        first = None
    messages = [{"role": "assistant", "content": first or json.dumps({"vaardigheden": [
        dict({"code": a["code"], "niveau": a["level"], "onderbouwing": a["reasoning"], "ontbreekt": a["missing"]},
             **({"verschil": a["difference"]} if a.get("difference") else {})) for a in advice]},
        ensure_ascii=False)}]
    turns = json.loads(row["conversation"] or "[]")
    for i, turn in enumerate(turns):
        prefix = FOLLOW_UP + "\n\n" if i == 0 else ""
        messages += [{"role": "user", "content": prefix + turn.get("question_anon", turn["question"])},
                     {"role": "assistant", "content": turn["answer"]}]
    messages.append({"role": "user", "content": (FOLLOW_UP + "\n\n" if not turns else "") + question})
    return messages


# Too much material for the model (F37, F38) ----------------------------------------------------------

_TOO_LARGE = re.compile(r"request \((\d+) tokens\) exceeds the available context size \((\d+) tokens\)")
CONTEXT_LABELS = {"weinig": "Weinig", "normaal": "Normaal", "veel": "Veel"}


def too_large(error: "ollama.OllamaError") -> tuple[int, int] | None:
    """F37: (asked, available) tokens when Ollama says the question does not fit, else None."""
    found = _TOO_LARGE.search(f"{error.message} {error.detail}")
    return (int(found.group(1)), int(found.group(2))) if found else None


def too_large_message(options: dict) -> str:
    """F38: the message when it still does not fit, with the chosen setting."""
    chosen = next((CONTEXT_LABELS[k] for k, (num_ctx, _) in ollama.CONTEXTS.items() if num_ctx == options.get("num_ctx")),
                  "deze")
    advice = ("Kies Veel bij Instellingen › AI-overzicht › De laptop ontlasten, of probeer een ander model."
              if chosen != "Veel" else "Probeer een ander model.")
    return f"Het materiaal van dit verzoek past niet bij de instelling {chosen}. {advice}"


# Progress (F34, F35) ------------------------------------------------------------------------------------

CHARS_PER_SKILL = 1800      # F34: about the length of the advice per skill (seen in the trials)
ANSWER_CHARS = 800          # F34: about the length of an answer to a follow-up question
PREVIEW_LINES = 6
PREVIEW_CHARS = 420          # F35: about five lines in the box
_KEY = {"tekst": "", "onderbouwing": "",   # tekst: spec 067
        "ontbreekt": "Nog te laten zien: ", "verschil": "Vergeleken met jouw oordeel: "}


def readable(raw: str, names: dict[str, str] | None = None, lines: int = PREVIEW_LINES) -> str:
    """F35: the last lines of what the model is writing, as plain text: the JSON of the answer left
    out, the names put back (F23)."""
    text = raw or ""
    if text.lstrip().startswith("{"):
        text = re.sub(r'^\s*\{\s*"vaardigheden"\s*:\s*\[\s*', "", text)
        text = re.sub(r'\{\s*"code"\s*:\s*"(\w*)"?\s*,?\s*', lambda m: f"\n{m.group(1)}: ", text)
        text = re.sub(r'"niveau"\s*:\s*(\d)\s*,?\s*', r"niveau \1. ", text)
        text = re.sub(r'"?\s*,?\s*"(tekst|onderbouwing|ontbreekt|verschil)"\s*:\s*"?',
                      lambda m: "\n" + _KEY[m.group(1)], text)
        text = re.sub(r'"?\s*\}\s*,?\s*', "\n", text)
        text = re.sub(r"\]\s*\}?\s*$", "", text)
        text = text.replace("\\n", "\n").replace('\\"', '"').replace("\\\\", "\\")
    shown = restore("\n".join([line.strip() for line in text.splitlines() if line.strip()][-lines:]), names or {})
    if len(shown) > PREVIEW_CHARS:   # the newest part, from a word on
        tail = shown[-PREVIEW_CHARS:]
        shown = "…" + tail[tail.find(" ") + 1:] if " " in tail else "…" + tail
    return shown


def progress_view(job: dict, now: float) -> dict:
    """F34: where the model is, as a phase, an estimated percentage and words; F35: the text."""
    phase = job.get("phase", "collect")
    total = duration(round(now - job.get("started_at", now)))
    claude = job.get("service") == "claude"
    if phase == "collect":
        done, count = job.get("collect_done", 0), job.get("collect_total", 0)
        percent = 2 + 8 * (done / count if count else 0)
        label, detail = "Materiaal verzamelen", job.get("step", "")
    elif phase == "read":
        waited = now - job.get("phase_at", now)
        percent = 10 + 30 * (1 - 2.718281828 ** (-waited / 90))
        label = "Claude leest het materiaal" if claude else "Het model leest het materiaal"
        detail = (job["note"] + " " if job.get("note") else "") + f"bezig sinds {duration(round(waited))}"   # F37
        if not claude and job.get("timeout"):
            detail += f"; het dashboard wacht hoogstens {round(job['timeout'] / 60)} min op een teken van leven"
    else:
        chars = job.get("chars", 0)
        expected = max(1, job.get("expected_chars", ANSWER_CHARS))
        percent = 40 + 58 * min(1.0, chars / expected)
        label = "Antwoord schrijven" if job.get("kind") == "question" else "Overzicht schrijven"
        silent = round(now - job.get("last_at", now))
        detail = (f"ongeveer {chars:,} tekens geschreven".replace(",", ".")
                  + (f", laatste woord {duration(silent)} geleden" if silent >= 2 else ", schrijft nu"))
    return {"percent": round(min(percent, 98)), "label": label, "detail": detail, "total": total,
            "preview": readable(job.get("raw", ""), job.get("names")) if phase == "write" else ""}


# Running in the background (F4) ------------------------------------------------------------------------

class Jobs:
    """One advice at a time per request; /events sends the status to the page (spec 063)."""

    def __init__(self, database: str, token_source):
        self.database = database
        self.token_source = token_source     # () -> Portflow token or None
        self.lock = threading.Lock()
        self.jobs: dict[int, dict] = {}

    def ids(self) -> list[int]:
        """Spec 063: the requests with an advice job in this session (running or ended)."""
        with self.lock:
            return list(self.jobs)

    def status(self, request_id: int) -> dict | None:
        with self.lock:
            job = self.jobs.get(request_id)
            return {k: v for k, v in job.items() if k != "cancel"} if job else None

    def ask(self, request_id: int, question: str) -> bool:
        """F21: a follow-up question to the AI that made the advice."""
        question = question.strip()
        if not question:
            return False
        with self.lock:
            job = self.jobs.get(request_id)
            if job and job["state"] == "running":
                return False
            self.jobs[request_id] = {"state": "running", "kind": "question", "step": "Antwoord wordt gemaakt…", "error": "",
                                     "question": question, "cancel": threading.Event(), "phase": "read",
                                     "started_at": time.time(), "phase_at": time.time()}
        threading.Thread(target=self._ask, args=(request_id, question), daemon=True).start()
        return True

    def _ask(self, request_id: int, question: str) -> None:
        import time
        cancel = self.jobs[request_id]["cancel"]
        conn = db.connect(self.database)
        what, phase, started, failure = "vervolgvraag", "voorbereiden", None, None
        try:
            row = conn.execute("SELECT * FROM ai_advice WHERE review_request_id = ?", (request_id,)).fetchone()
            if row is None or not row["prompt"]:
                raise ollama.OllamaError("Vraag eerst opnieuw een overzicht; bij dit overzicht is het materiaal niet bewaard.")
            student = conn.execute("SELECT s.name FROM evaluations e JOIN students s ON s.id = e.student_id "
                                   "WHERE e.review_request_id = ? LIMIT 1", (request_id,)).fetchone()
            names = json.loads(row["names"] or "{}") or replacements(conn, student["name"] if student else "")
            question_anon = anonymize(question, names)
            history = _history(row, question_anon)
            started = time.monotonic()

            self._set(request_id, names=names, expected_chars=ANSWER_CHARS, service=row["service"],
                      timeout=model_options(self.database)["timeout"])

            def written(text=""):   # F34, F35
                self._wrote(request_id, text)

            phase = "het antwoord"
            if row["service"] == "claude":
                what = f"vervolgvraag aan Claude ({claude_ai.MODEL})"
                if not claude_ai.ready(self.database):
                    raise ollama.OllamaError("Claude is niet meer ingesteld. Open AI-overzicht instellen.")
                answer = claude_ai.chat(claude_ai.key(self.database), system_prompt(self.database), row["prompt"], None,
                                        history=history, cancel=cancel, progress=written)
            else:
                url, _model = settings(self.database)
                options = model_options(self.database)   # F29-F31
                what = (f"vervolgvraag aan {row['model']} op {url} ({options['num_thread']} kernen, "
                        f"{options['num_ctx']} tokens{', daarna uit het geheugen' if options['keep_alive'] == 0 else ''})")
                answer = ollama.chat(url, row["model"], system_prompt(self.database), row["prompt"], None, history=history,
                                     num_ctx=options["num_ctx"], num_thread=options["num_thread"],
                                     keep_alive=options["keep_alive"], timeout=options["timeout"], cancel=cancel,
                                     progress=written)
            if not answer:
                raise ollama.OllamaError("Het model gaf geen antwoord. Probeer het opnieuw.")
            add_turn(self.database, request_id, question, question_anon, answer, round(time.monotonic() - started))
            end = {"state": "done", "step": "Klaar"}
        except ollama.OllamaError as error:
            failure = error
            end = {"state": "stopped" if cancel.is_set() else "error", "error": error.message}
        except Exception as error:
            import logging
            logging.getLogger(__name__).exception("AI follow-up failed")
            failure = ollama.OllamaError("onverwachte fout in het dashboard", type(error).__name__)
            end = {"state": "error", "error": "Er ging iets mis bij het beantwoorden van de vraag."}
        finally:
            conn.close()
        # Spec 042: the log line first, then the end state, so nothing is written after "done"/"stopped".
        self._log_end("Vervolgvraag", request_id, what, failure, cancel, started, phase)
        self._set(request_id, **end)

    def start(self, request_id: int, service: str = "lokaal", model: str | None = None) -> bool:
        """F14: `model` is the chosen local model (None: the default)."""
        if service not in SERVICES:
            return False
        if service == "lokaal":
            model = model or settings(self.database)[1]
        with self.lock:
            job = self.jobs.get(request_id)
            if job and job["state"] == "running":
                return False
            label = f"{SERVICES[service]} · {model}" if service == "lokaal" else SERVICES[service]
            self.jobs[request_id] = {"state": "running", "kind": "advice", "step": "Materiaal verzamelen…", "error": "",
                                     "service": service, "choice": choice_key(service, model), "service_label": label,
                                     "cancel": threading.Event(), "phase": "collect", "started_at": time.time()}
        threading.Thread(target=self._run, args=(request_id, service, model), daemon=True).start()
        return True

    def stop(self, request_id: int) -> None:
        with self.lock:
            job = self.jobs.get(request_id)
            if job and job["state"] == "running":
                job["cancel"].set()
                job["step"] = "Stoppen…"

    def _set(self, request_id: int, **values) -> None:
        with self.lock:
            self.jobs[request_id].update(values)

    def _wrote(self, request_id: int, text: str) -> None:
        """F34, F35: the model wrote more; remember how much, when, and the text so far."""
        now = time.time()
        with self.lock:
            job = self.jobs[request_id]
            if job.get("phase") != "write":
                job.update(phase="write", phase_at=now)
            job.update(chars=len(text), last_at=now, raw=text[-20000:])

    def _log_end(self, topic: str, request_id: int, what: str, error: "ollama.OllamaError | None", cancel,
                 started: float | None, phase: str) -> None:
        """Spec 042: one line when an advice or a follow-up question ends: done, stopped or failed, with
        the request number (no names or content, F6) and the duration."""
        import time
        took = f" na {round(time.monotonic() - started)} s" if started else ""
        if error is None:
            ai_log.add(self.database, topic, True, f"Verzoek {request_id}: {what}; klaar{took}")
        elif cancel.is_set():
            ai_log.add(self.database, topic, False, f"Verzoek {request_id}: {what}; gestopt door de gebruiker{took}")
        else:
            ai_log.add(self.database, topic, False, f"Verzoek {request_id}: {what}; mislukt bij {phase}{took}: {error.message}",
                       error.detail)

    def _run(self, request_id: int, service: str, model: str | None = None) -> None:
        cancel = self.jobs[request_id]["cancel"]
        url, default = settings(self.database)
        model = model or default
        conn = db.connect(self.database)
        what = f"overzicht met {model} op {url}" if service != "claude" else f"overzicht met Claude ({claude_ai.MODEL})"
        phase, started, failure = "de controle van het model", None, None
        try:
            if service == "claude":
                api_key, model, vision = claude_ai.key(self.database), claude_ai.MODEL, True
                if not claude_ai.ready(self.database):
                    raise ollama.OllamaError("Claude is nog niet ingesteld. Open AI-overzicht instellen.")
            else:
                if not ollama.has_model(url, model):
                    raise ollama.OllamaError(f"Het model {model} staat niet in Ollama. Open de wizard AI-overzicht instellen.")
                vision = "vision" in ollama.capabilities(url, model)

            def step(text, done=None, total=None):
                if cancel.is_set():
                    raise ollama.OllamaError("Gestopt.")
                self._set(request_id, step=text, **({"collect_done": done, "collect_total": total} if total else {}))

            phase = "het verzamelen van het materiaal"
            material = collect(conn, self.database, self.token_source(), request_id, date.today(), step, vision=vision)
            names = replacements(conn, material["student"])
            options = model_options(self.database)   # F29-F31, fixed at the start of this advice (F32)
            system = system_prompt(self.database)
            local = service != "claude"
            max_tokens = options["num_ctx"] if local else None   # F36: measured in tokens for a local model
            text, images, counts = prompt(material, names, max_tokens=max_tokens, system_chars=len(system))
            # Spec 042: numbers only (F6)
            what += (f" ({len(material['codes'])} vaardighe{'id' if len(material['codes']) == 1 else 'den'}, "
                     f"{len(material['contents'])} bewijsstukken, {len(images)} afbeeldingen, {len(text)} tekens"
                     + (f", {counts['cut']} alleen met naam" if counts.get("cut") else "")
                     + ("" if service == "claude" else f"; {options['num_thread']} kernen, {options['num_ctx']} tokens"
                        + (", daarna uit het geheugen" if options["keep_alive"] == 0 else "")) + ")")
            step("Overzicht schrijven…")
            phase = "het schrijven van het overzicht"
            started = time.monotonic()
            self._set(request_id, phase="read", phase_at=time.time(), names=names, timeout=options["timeout"],
                      expected_chars=CHARS_PER_SKILL * len(material["codes"]))   # F34

            def written(text=""):   # F34, F35
                self._wrote(request_id, text)

            if service == "claude":
                answer = claude_ai.chat(api_key, system, text, schema(material["codes"]), images=images,
                                        cancel=cancel, progress=written)
            else:
                def ask_local(text, images):
                    return ollama.chat(url, model, system, text, schema(material["codes"]),
                                       images=[i["data"] for i in images], num_ctx=options["num_ctx"],
                                       num_thread=options["num_thread"], keep_alive=options["keep_alive"],
                                       timeout=options["timeout"], cancel=cancel, progress=written)
                try:
                    answer = ask_local(text, images)
                except ollama.OllamaError as error:
                    sizes = too_large(error)
                    if sizes is None or cancel.is_set():
                        raise
                    # F37: once more with less material, in proportion to how much too large it was
                    asked, room = sizes
                    max_tokens = int(max_tokens * room / asked * 0.9)
                    ai_log.add(self.database, "Advies", False, f"Verzoek {request_id}: te veel materiaal voor het model "
                               f"({asked} van {room} tokens); opnieuw met minder", error.detail or error.message)
                    text, images, counts = prompt(material, names, max_tokens=max_tokens, system_chars=len(system))
                    self._set(request_id, phase="read", phase_at=time.time(), note="Te veel materiaal; opnieuw met minder…")
                    try:
                        answer = ask_local(text, images)
                    except ollama.OllamaError as again:
                        if too_large(again) is None:
                            raise
                        raise ollama.OllamaError(too_large_message(options), again.message) from None   # F38
            phase = "het controleren van het antwoord"
            save(self.database, request_id, model, check(answer, material["codes"]), counts, service,
                 round(time.monotonic() - started), text, names)
            end = {"state": "done", "step": "Klaar"}
        except ollama.OllamaError as error:
            failure = error
            end = {"state": "stopped" if cancel.is_set() else "error", "error": error.message}
        except Exception as error:
            import logging
            logging.getLogger(__name__).exception("AI advice failed")
            failure = ollama.OllamaError("onverwachte fout in het dashboard", type(error).__name__)
            end = {"state": "error", "error": "Er ging iets mis bij het maken van het overzicht."}
        finally:
            conn.close()
        # Spec 042: the log line first, then the end state, so nothing is written after "done"/"stopped".
        self._log_end("Advies", request_id, what, failure, cancel, started, phase)
        self._set(request_id, **end)


# The trial question of the wizard (F12, step 4) ------------------------------------------------------------

TRIAL = ("Vaardigheid PL (Plannen). De student vraagt niveau 1.\nZelfevaluatie: Ik heb voor mijn eigen taken in sprint 2 "
         "een planning gemaakt en die bijgehouden.\nLEF niveau 1 – Plannen van eigen werk: je maakt een planning voor je "
         "eigen werk en houdt die bij.\nBewijsstukken: Planning sprint 2 (bestand).\nGeef het overzicht.\n" + ANSWER_FORMAT)


def trial(url: str, model: str, system: str = SYSTEM, options: dict | None = None) -> dict:
    """A small invented evaluation; returns {'seconds'} or raises OllamaError (spec 067, F7). `options`
    (model_options, F29, F31): the cores and unloading; the context stays small."""
    import time
    options = options or {}
    started = time.monotonic()
    answer = ollama.chat(url, model, system, TRIAL, schema(["PL"]), num_ctx=4096,
                         timeout=options.get("timeout", 600), num_thread=options.get("num_thread"),
                         keep_alive=options.get("keep_alive"))
    check(answer, ["PL"])
    return {"seconds": round(time.monotonic() - started)}
