"""Spec 040: the wizard "AI-overzicht instellen" (F12), the settings (F11) and the advice on the
evaluation page (F1-F10)."""

from flask import Blueprint, abort, current_app, jsonify, redirect, render_template, request, url_for

from . import ai_advice, ai_log, claude_ai, db, evaluation_page, ollama
from .skills import NAMES as SKILL_NAMES, SKILLS
from .db import get_db
from .overview import semester_period

bp = Blueprint("ai", __name__)

S_TRIAL = "ai_trial"   # JSON: {"model", "seconds"} of the last successful trial question (step 4)
SLOW_SECONDS = 120


def _database() -> str:
    return current_app.config["DATABASE"]


def _user() -> str | None:
    return current_app.extensions["portflow"].user_name


def readiness(database: str, timeout_ok: bool = True) -> dict:
    """The state of Ollama and the model, for the wizard, Instellingen and the evaluation page. Asks Ollama
    once for its version and once for its models (spec 070, F3); a stopped Ollama costs one refused connection."""
    import time
    url, model = ai_advice.settings(database)
    state = {"url": url, "model": model, "version": None, "has_model": False, "models": [], "error": ""}
    started = time.monotonic()
    step = "versie"
    try:
        state["version"] = ollama.version(url)
        step = "modellen"
        state["models"] = ollama.models(url)
        state["has_model"] = ollama.model_in(state["models"], model)
    except ollama.OllamaError as error:
        state["error"] = error.message
        # Spec 042, F1, F2: what was asked, at which address, and what the system said.
        ai_log.add(database, "Ollama", False, f"Vraag naar de {step} op {url}: {error.message}", error.detail, repeat=True)
    else:
        seconds = time.monotonic() - started
        slow = f" (traag: {seconds:.1f} s)".replace(".", ",") if seconds >= 1 else ""
        ai_log.add(database, "Ollama", state["has_model"],
                   f"Ollama {state['version']} op {url}: {len(state['models'])} model(len); standaardmodel {model} "
                   f"{'staat erin' if state['has_model'] else 'staat er niet in'}{slow}", repeat=True)
    state["ready"] = bool(state["version"] and state["has_model"])
    return state


def log_context(conn, state: dict, back: str) -> dict:
    """Spec 042, F3, F4: the lines and the text to copy; `back`: where "leegmaken" returns to."""
    from .version import VERSION
    rows = ai_log.recent(conn)
    return {"ai_log_rows": rows, "ai_log_text": ai_log.as_text(rows, VERSION, state.get("version")), "ai_log_back": back}


@bp.post("/instellingen/ai-advies/logboek/leegmaken")
def log_clear():
    """Spec 042, F5."""
    ai_log.clear(_database())
    if request.form.get("terug") == "wizard":
        return redirect(url_for("ai.setup") + "#ai-logboek")
    return redirect(url_for("pages.settings") + "#ai-logboek")


def _log_download(database: str):
    return lambda ok, text, detail="": ai_log.add(database, "Downloaden", ok, text, detail)


def _trial(database: str, model: str) -> dict | None:
    import json
    try:
        value = json.loads(db.get_setting(database, S_TRIAL) or "null")
    except ValueError:
        return None
    return value if isinstance(value, dict) and value.get("model") == model else None


@bp.get("/instellingen/ollama")
def settings_status():
    """Spec 050: the content of the section AI-overzicht in Instellingen (spec 040, F11, F27-F33; spec 042),
    loaded by app.js after the page, so Instellingen does not wait for a stopped Ollama."""
    database = _database()
    state = readiness(database)   # writes the log first (spec 042)
    return render_template(
        "_ai_status.html",
        ai=state,
        **log_context(get_db(), state, "instellingen"),
        ai_tested=ollama.TESTED_MODELS,                          # spec 040, F28
        ai_default=ollama.DEFAULT_MODEL,                         # spec 040, F27
        ai_pull=current_app.extensions["ollama_pull"].status(),  # spec 040, F28
        ai_saved=request.args.get("model") == "ok",
        ai_laptop=ai_advice.laptop(database),                    # spec 040, F29-F31
        ai_cores=ollama.cores(),
        ai_wait_range=ollama.WAIT_MINUTES,                       # spec 040, F33
        ai_wait_default=ollama.DEFAULT_WAIT,
        ai_laptop_saved=request.args.get("laptop") == "ok",
    )


@bp.get("/instellingen/ai-advies")
def setup():
    """F12: the wizard, with the checks done when the page opens (and with every "Controleren")."""
    database = _database()
    state = readiness(database)
    claude_allowed = claude_ai.allowed(_user())   # F22
    memory = ollama.memory_gb()
    trial = _trial(database, state["model"])
    steps = {"memory": memory is not None, "ollama": bool(state["version"]), "model": state["has_model"],
             "trial": bool(state["has_model"] and trial)}
    order = ["memory", "ollama", "model", "trial"]
    current = next((s for s in order[1:] if not steps[s]), "done")
    return render_template(
        "ai_setup.html", page={"title": "AI-overzicht instellen", "label": "Instellingen › AI-overzicht"}, active="settings",
        state=state, steps=steps, current=current, memory=memory, min_memory=ollama.MIN_MEMORY_GB,
        system=ollama.system_name(), trial=trial, slow=SLOW_SECONDS, download_url=ollama.DOWNLOAD_URL,
        default_model=ollama.DEFAULT_MODEL, default_size=ollama.DEFAULT_MODEL_SIZE,
        pull=current_app.extensions["ollama_pull"].status(),
        claude={"key": claude_ai.short(claude_ai.key(database)), "approved": claude_ai.approved(database),
                "model": claude_ai.MODEL, "error": request.args.get("claude_fout", ""),
                "saved": request.args.get("claude") == "ok", "allowed": claude_allowed},
        prompt=ai_advice.system_prompt(database), prompt_is_default=ai_advice.system_prompt(database) == ai_advice.SYSTEM,
        previous_prompt=db.get_setting(database, ai_advice.S_PREVIOUS_PROMPT) or "",   # spec 067, F13
        skill_prompts=ai_advice.skill_prompts(database), skills=SKILLS, skill_names=SKILL_NAMES,
        prompt_saved=request.args.get("opdracht") == "ok",
        **log_context(get_db(), state, "wizard"))   # spec 042


@bp.post("/instellingen/ai-advies")
def save_settings():
    """F11: the chosen model and the address of Ollama (only on the laptop itself)."""
    database = _database()
    model = request.form.get("model", "").strip()
    url = request.form.get("url", "").strip()
    if model:
        if not ollama.valid_name(model):
            abort(400)
        db.set_setting(database, ollama.S_MODEL, model)
        ai_log.add(database, "Instellingen", True, f"Standaardmodel is nu {model}")
    if url:
        if not ollama.is_local(url):
            ai_log.add(database, "Instellingen", False, "Adres van Ollama niet opgeslagen: het moet op deze laptop zijn")
            return redirect(url_for("ai.setup", fout="adres"))
        db.set_setting(database, ollama.S_URL, url.rstrip("/"))
        ai_log.add(database, "Instellingen", True, f"Adres van Ollama is nu {url.rstrip('/')}")
    if request.form.get("terug") == "instellingen":   # F27: the default model chosen in Instellingen
        return redirect(url_for("pages.settings", model="ok") + "#ai-advies")
    return redirect(url_for("ai.setup") + "#stap-" + request.form.get("stap", "3"))


@bp.post("/instellingen/ai-advies/laptop")
def laptop_save():
    """F29-F32: how much of the laptop the local model may use; from the next advice on."""
    database = _database()
    try:
        threads = int(request.form.get("kernen", ""))
    except ValueError:
        abort(400)
    context = request.form.get("materiaal", "")
    try:
        wait = int(request.form.get("wachten", ollama.DEFAULT_WAIT))
    except ValueError:
        abort(400)
    low, high = ollama.WAIT_MINUTES
    if not 1 <= threads <= ollama.cores() or context not in ollama.CONTEXTS or not low <= wait <= high:
        abort(400)
    db.set_setting(database, ollama.S_WAIT, str(wait))   # F33
    db.set_setting(database, ollama.S_THREADS, str(threads))
    db.set_setting(database, ollama.S_CONTEXT, context)
    db.set_setting(database, ollama.S_UNLOAD, "1" if request.form.get("vrijgeven") == "1" else "")
    ai_log.add(database, "Instellingen", True, f"Laptop: {threads} van {ollama.cores()} kernen, materiaal {context}, "
               f"model na het overzicht {'uit het geheugen' if request.form.get('vrijgeven') == '1' else 'nog 5 minuten geladen'}, "
               f"wachten op het model hoogstens {wait} min")
    return redirect(url_for("pages.settings", laptop="ok") + "#ai-laptop")


@bp.post("/instellingen/ai-advies/downloaden")
def pull():
    """F12, step 3: let Ollama download the chosen model; F28: or the model named in the form."""
    url, model = ai_advice.settings(_database())
    named = request.form.get("model", "").strip()
    if named:
        if not ollama.valid_name(named):
            message = f"\"{named[:100]}\" is geen geldige modelnaam (bijvoorbeeld gemma4:e4b)."
            ai_log.add(_database(), "Downloaden", False, "Geen geldige modelnaam; niet gedownload")
            if request.headers.get("X-Requested-With") == "fetch":
                return jsonify(dict(current_app.extensions["ollama_pull"].status(), error=message, running=False))
            abort(400)
        model = named
    if current_app.extensions["ollama_pull"].start(url, model, _log_download(_database())):
        ai_log.add(_database(), "Downloaden", True, f"Downloaden van {model} gestart via {url}")
    if request.headers.get("X-Requested-With") == "fetch":
        return jsonify(current_app.extensions["ollama_pull"].status())
    if request.form.get("terug") == "instellingen":
        return redirect(url_for("pages.settings") + "#ai-advies")
    return redirect(url_for("ai.setup") + "#stap-3")


@bp.get("/instellingen/ai-advies/downloaden")
def pull_status():
    return jsonify(current_app.extensions["ollama_pull"].status())


@bp.post("/instellingen/ai-advies/proefvraag")
def trial():
    """F12, step 4: a small invented evaluation; remembered when it works."""
    import json
    database = _database()
    url, model = ai_advice.settings(database)
    try:
        result = ai_advice.trial(url, model, ai_advice.system_prompt(database), ai_advice.model_options(database))
    except ollama.OllamaError as error:
        ai_log.add(database, "Proefvraag", False, f"Proefvraag aan {model} op {url}: {error.message}", error.detail)
        return jsonify(ok=False, message=error.message)
    ai_log.add(database, "Proefvraag", True, f"Proefvraag aan {model}: geldig antwoord in {result['seconds']} s")
    db.set_setting(database, S_TRIAL, json.dumps({"model": model, "seconds": result["seconds"]}))
    return jsonify(ok=True, seconds=result["seconds"], slow=result["seconds"] > SLOW_SECONDS)


@bp.post("/instellingen/ai-advies/claude")
def claude_save():
    """F13: the warning has to be confirmed; the key is checked at Anthropic before it is saved."""
    database = _database()
    if not claude_ai.allowed(_user()):   # F22
        abort(403)
    api_key = request.form.get("sleutel", "").strip()
    if request.form.get("toegestaan") != "1":
        return redirect(url_for("ai.setup", claude_fout="Zet eerst het vinkje dat de HU dit toestaat.") + "#claude")
    if not api_key:
        return redirect(url_for("ai.setup", claude_fout="Vul een API-sleutel in.") + "#claude")
    try:
        claude_ai.check_key(api_key)
    except ollama.OllamaError as error:
        return redirect(url_for("ai.setup", claude_fout=error.message) + "#claude")
    claude_ai.save(database, api_key)
    return redirect(url_for("ai.setup", claude="ok") + "#claude")


@bp.post("/instellingen/ai-advies/claude/verwijderen")
def claude_remove():
    if not claude_ai.allowed(_user()):   # F22
        abort(403)
    claude_ai.remove(_database())
    return redirect(url_for("ai.setup") + "#claude")


@bp.post("/instellingen/ai-advies/opdracht")
def prompts_save():
    """F18, F19: the general instruction and an addition per skill."""
    database = _database()
    if request.form.get("standaard") == "1":
        db.set_setting(database, ai_advice.S_PROMPT, "")
    else:
        ai_advice.save_system_prompt(database, request.form.get("opdracht", ""))
        for code in SKILLS:
            db.set_setting(database, ai_advice.SKILL_PROMPT.format(code), request.form.get(f"opdracht_{code}", "").strip())
    return redirect(url_for("ai.setup", opdracht="ok") + "#opdracht")


# The advice on the evaluation page -----------------------------------------------------------------

def card_context(conn, request_id: int) -> dict:
    """What the card needs (spec 040, F1-F10; spec 067). Spec 070: the evaluation page no longer builds it
    itself but loads it after the page (GET /evaluaties/<id>/advies); Ollama is asked once (F3)."""
    database = _database()
    from datetime import date
    start, end, _ = semester_period(conn, date.today())
    data = evaluation_page.build(conn, request_id, date.today(), start, end)
    advice = ai_advice.saved(conn, request_id)
    job = current_app.extensions["ai_jobs"].status(request_id)
    ready = readiness(database)   # writes the log (spec 042; spec 070, F5)
    services = ai_advice.available(database, _user(), installed=ready["models"])
    # F14: the AI of a running or failed job, else the one of the advice, else the default model.
    if job and job.get("kind") == "advice" and job.get("choice"):
        chosen = job["choice"]
    elif advice:
        chosen = ai_advice.choice_key(advice["service"], advice["model"])
    else:
        chosen = ai_advice.choice_key("lokaal", ai_advice.settings(database)[1])
    if chosen not in {s["key"] for s in services}:
        chosen = services[0]["key"] if services else ""
    assessors = {s["code"]: s["assessor"] for s in data["skills"]} if data else {}   # spec 067, F2
    import time
    progress = ai_advice.progress_view(job, time.time()) if job and job.get("state") == "running" else None   # F34
    return {"advice_request_id": request_id, "advice": advice, "advice_job": job, "advice_progress": progress,
            "advice_ready": ready, "advice_services": services, "advice_choice": chosen,
            "advice_counts": ai_advice.overview(data) if data else None, "advice_assessors": assessors,
            "max_images": ai_advice.MAX_IMAGES}


@bp.get("/evaluaties/<int:request_id>/advies")
def advice_card(request_id: int):
    return render_template("_ai_advice.html", **card_context(get_db(), request_id))


@bp.post("/evaluaties/<int:request_id>/advies")
def advice_start(request_id: int):
    """F1, F9: ask (or ask again) for an overview; it is made in the background (F4). Spec 067, F1:
    no own judgment first."""
    conn = get_db()
    if not conn.execute("SELECT 1 FROM evaluations WHERE review_request_id = ? LIMIT 1", (request_id,)).fetchone():
        abort(404)
    choice = request.form.get("dienst", "lokaal")
    services = {s["key"] for s in ai_advice.available(_database(), _user())}
    if choice not in services and not (choice == "lokaal" and ai_advice.choice_key("lokaal", ai_advice.settings(_database())[1]) in services):
        abort(400)
    service, model = ai_advice.parse_choice(choice, _database())
    current_app.extensions["ai_jobs"].start(request_id, service, model)
    if request.headers.get("X-Requested-With") == "fetch":
        return advice_card(request_id)
    return redirect(url_for("pages.evaluation_page", request_id=request_id) + "#ai-advies")


@bp.post("/evaluaties/<int:request_id>/advies/vraag")
def advice_question(request_id: int):
    """F21: a follow-up question about the advice, to the AI that made it."""
    if ai_advice.saved(get_db(), request_id) is None:
        abort(404)
    current_app.extensions["ai_jobs"].ask(request_id, request.form.get("vraag", "")[:4000])
    if request.headers.get("X-Requested-With") == "fetch":
        return advice_card(request_id)
    return redirect(url_for("pages.evaluation_page", request_id=request_id) + "#ai-advies")


@bp.post("/evaluaties/<int:request_id>/advies/stoppen")
def advice_stop(request_id: int):
    current_app.extensions["ai_jobs"].stop(request_id)
    if request.headers.get("X-Requested-With") == "fetch":
        return advice_card(request_id)
    return redirect(url_for("pages.evaluation_page", request_id=request_id) + "#ai-advies")
