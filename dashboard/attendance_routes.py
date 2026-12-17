"""Pages of Aanwezigheid (spec 071). They belong to the blueprint of routes.py, so that the menu links
to them like to every other page; __init__.py imports this module before registering it."""

from functools import wraps

from flask import abort, current_app, jsonify, redirect, render_template, request, url_for

from . import attendance as data, overview
from .db import get_db
from .routes import PAGES_BY_ENDPOINT, bp


def _user() -> str | None:
    return current_app.extensions["portflow"].user_name


def _is_fetch() -> bool:
    return request.headers.get("X-Requested-With") == "fetch"


def _page(title: str | None = None, tag: str = "") -> dict:
    page = dict(PAGES_BY_ENDPOINT["attendance"], tag=tag)
    if title:
        page.update(title=title, label=title)
    return page


def when_on(view):
    """F2: switched off, the page says so and nothing can be changed."""
    @wraps(view)
    def checked(*args, **kwargs):
        if data.enabled(get_db()):
            return view(*args, **kwargs)
        if request.method == "POST" or _is_fetch():
            abort(404)
        return render_template("attendance.html", page=_page(), active="attendance", attendance_off=True)
    return checked


def _meeting(meeting_id: int) -> dict:
    meeting = data.find(get_db(), meeting_id)
    if meeting is None:
        abort(404)
    return meeting


def _ids(values: list[str]) -> list[int]:
    return [int(v) for value in values for v in value.split(",") if v.strip().isdecimal()]


# The overview (F3-F8) ------------------------------------------------------------------------------

@bp.get("/aanwezigheid")
@when_on
def attendance():
    conn, user, moment = get_db(), _user(), data.now()
    today, rows = moment.date(), overview.basic_rows(get_db())
    found = data.groups(conn, user, rows)
    sent = "f" in request.args   # the form with the choices; they are remembered
    group = data.chosen_group(found, request.args.get("groep") or data.view(conn)["group"])
    # The other choices belong to the group they were made for: another group starts with its own.
    same_group = sent and request.args.get("voor") == group["key"]
    if sent:
        data.save_view(conn, group=group["key"], letters=request.args.get("letters") == "1",
                       headings=request.args.get("koppen"))
        if same_group:
            data.save_by_project(conn, group["key"], request.args.get("project") == "1")
    periods = data.periods(conn, today)
    period = next((p for p in periods if p["key"] == request.args.get("semester")), periods[0])
    table = data.table(conn, user, group["key"], period, periods[0], today,
                       request.args.get("naam", "") if same_group else None, rows)
    by_project = data.by_project(conn, group["key"])
    return render_template(
        "attendance.html", page=_page(), active="attendance", groups=found, group=group, periods=periods, period=period,
        table=table, student_groups=overview.group_rows(table["students"], "squad" if by_project else "none"),
        by_project=by_project, view=data.view(conn), headings=data.HEADINGS, statuses=data.STATUSES,
        today_open=data.today_open(conn, moment), planned=data.planned(conn, today),
        percent=data.percent, minutes_text=data.minutes_text)


# A new meeting (F9) --------------------------------------------------------------------------------

@bp.route("/aanwezigheid/nieuw", methods=["GET", "POST"])
@when_on
def attendance_new():
    """In the side panel (fetch), or as a page without JavaScript."""
    conn, user, moment = get_db(), _user(), data.now()
    found = data.groups(conn, user)
    error, status = None, 200
    if request.method == "POST":
        form = {key: request.form.get(key, "") for key in ("groep", "studenten", "naam", "datum", "begin", "eind", "herhalen")}
        group = next((g for g in found if g["key"] == form["groep"]), None)
        ids = data.existing(conn, _ids([form["studenten"]])) or (group["ids"] if group and not form["studenten"] else [])
        values, error = data.check(form["naam"], form["datum"], form["begin"], form["eind"])
        if not error and not ids:
            error = "Kies minstens één student."
        if not error:
            until = overview.semester_period(conn, moment.date())[1] if form["herhalen"] == "1" else None
            first = data.create(conn, values, group["key"] if group else data.BY_HAND, ids, until)
            target = url_for("pages.attendance_meeting", meeting_id=first)
            return (jsonify(href=target), 201) if _is_fetch() else redirect(target)
        status = 400
    else:
        group = data.chosen_group(found, request.args.get("groep") or data.view(conn)["group"])
        part = "morning" if moment.hour < 12 else "afternoon"
        begin, end = data.times(conn)[part]
        form = {"groep": group["key"], "studenten": "", "naam": group["name"], "datum": moment.date().isoformat(),
                "begin": begin, "eind": end, "herhalen": ""}
    context = dict(form=form, groups=found, error=error, times=data.times(conn), parts=data.PARTS, plain_name=data.PLAIN_NAME,
                   by_hand=data.BY_HAND, semester_end=overview.semester_period(conn, moment.date())[1])
    if _is_fetch():
        return render_template("_attendance_new.html", **context), status
    return render_template("attendance_new.html", page=_page("Bijeenkomst toevoegen"), active="attendance", **context), status


# One meeting (F10-F15) -------------------------------------------------------------------------------

@bp.route("/aanwezigheid/<int:meeting_id>", methods=["GET", "POST"])
@when_on
def attendance_meeting(meeting_id: int):
    conn, meeting = get_db(), _meeting(meeting_id)
    error = None
    if request.method == "POST":   # name, date and times
        values, error = data.check(*(request.form.get(key, "") for key in ("naam", "datum", "begin", "eind")))
        if values:
            data.update(conn, meeting_id, values)
            meeting = _meeting(meeting_id)
        if _is_fetch():
            return (jsonify(error=error), 400) if error else jsonify(title=data.title(meeting), name=meeting["name"])
        if not error:
            return redirect(url_for("pages.attendance_meeting", meeting_id=meeting_id))
    if "groeperen" in request.args:   # F3a: remembered for the group of this meeting
        data.save_by_project(conn, meeting["group_key"], request.args.get("project") == "1")
        return redirect(url_for("pages.attendance_meeting", meeting_id=meeting_id))
    records = data.entries(conn, meeting_id)
    rows = [dict(r, record=records[r["id"]]) for r in overview.basic_rows(conn) if r["id"] in records]
    by_project = data.by_project(conn, meeting["group_key"])
    tally = data.tally(records.values())
    show = request.args.get("toon", "")
    return render_template(
        "attendance_meeting.html", page=_page(data.title(meeting), "Afgesloten" if meeting["closed_at"] else ""),
        active="attendance", meeting=meeting, tally=tally, statuses=data.STATUSES, by_project=by_project, error=error,
        student_groups=overview.group_rows(rows, "squad" if by_project else "none"),
        show=show if show == "empty" or show in data.STATUS else "",
        confirm_close="afsluiten" in request.args and not meeting["closed_at"] and tally["empty"],
        confirm_delete="verwijderen" in request.args), 400 if error else 200


@bp.post("/aanwezigheid/<int:meeting_id>/student/<int:student_id>")
@when_on
def attendance_student(meeting_id: int, student_id: int):
    """F10-F13: one change of one student, saved at once. Answers with what is stored now."""
    conn, meeting = get_db(), _meeting(meeting_id)
    if student_id not in data.entries(conn, meeting_id):
        abort(404)
    ok = True
    if "status" in request.form:
        ok = data.set_status(conn, meeting, student_id, request.form["status"], data.now())
    if "minuten" in request.form:
        ok = data.set_minutes(conn, meeting_id, student_id, request.form["minuten"]) and ok
    if "eerder_weg" in request.form:
        data.set_left_early(conn, meeting_id, student_id, request.form["eerder_weg"] == "1")
    if "toelichting" in request.form:
        data.set_note(conn, meeting_id, student_id, request.form["toelichting"])
    if not _is_fetch():
        return redirect(url_for("pages.attendance_meeting", meeting_id=meeting_id, _anchor=f"student-{student_id}"))
    record = data.entries(conn, meeting_id)[student_id]
    return jsonify(status=record["status"] or "", minutes=record["minutes_late"], left_early=bool(record["left_early"]),
                   note=record["note"]), 200 if ok else 400


@bp.post("/aanwezigheid/<int:meeting_id>/overige")
@when_on
def attendance_rest(meeting_id: int):
    """F12."""
    _meeting(meeting_id)
    data.fill_rest(get_db(), meeting_id, request.form.get("status", ""))
    return redirect(url_for("pages.attendance_meeting", meeting_id=meeting_id))


@bp.post("/aanwezigheid/<int:meeting_id>/afsluiten")
@when_on
def attendance_close(meeting_id: int):
    """F15: with students without a status the page first asks what to do with them."""
    conn, meeting = get_db(), _meeting(meeting_id)
    rest = request.form.get("overige")
    if rest is None and data.tally(data.entries(conn, meeting_id).values())["empty"]:
        return redirect(url_for("pages.attendance_meeting", meeting_id=meeting_id, afsluiten=1))
    if rest == data.ABSENT:
        data.fill_rest(conn, meeting["id"], data.ABSENT)
    data.close(conn, meeting_id, data.now())
    return redirect(url_for("pages.attendance"))


@bp.post("/aanwezigheid/<int:meeting_id>/heropenen")
@when_on
def attendance_reopen(meeting_id: int):
    _meeting(meeting_id)
    data.reopen(get_db(), meeting_id)
    return redirect(url_for("pages.attendance_meeting", meeting_id=meeting_id))


@bp.post("/aanwezigheid/<int:meeting_id>/verwijderen")
@when_on
def attendance_delete(meeting_id: int):
    """F9e: after the confirmation on the page."""
    _meeting(meeting_id)
    data.delete(get_db(), meeting_id)
    return redirect(url_for("pages.attendance"))


# Choosing students (F9c) --------------------------------------------------------------------------------

def _picker(records: dict[int, dict]) -> dict:
    """Every student in project blocks, each with the groups it is in (for the filter) and, for an
    existing meeting, whether it takes part and with which status."""
    conn, user = get_db(), _user()
    rows = overview.basic_rows(conn)
    found = [g for g in data.groups(conn, user, rows) if g["key"] != data.EVERYONE]
    inside = {g["key"]: {r["id"] for r in data.members(rows, g["key"], user)} for g in found}
    for row in rows:
        row["groups"] = [key for key, ids in inside.items() if row["id"] in ids]
        record = records.get(row["id"])
        row["chosen"] = record is not None
        row["was"] = data.STATUS[record["status"]]["label"].lower() if record and record["status"] else ""
    return {"blocks": overview.group_rows(rows, "squad"), "picker_groups": found}


@bp.get("/aanwezigheid/studenten")
@when_on
def attendance_picker():
    """The popup for a new meeting; app.js ticks who is chosen already."""
    return render_template("_attendance_picker.html", meeting=None, **_picker({}))


@bp.route("/aanwezigheid/<int:meeting_id>/studenten", methods=["GET", "POST"])
@when_on
def attendance_students(meeting_id: int):
    """The popup for an existing meeting; without JavaScript a page with tick boxes."""
    conn, meeting = get_db(), _meeting(meeting_id)
    error = None
    if request.method == "POST":
        ids = data.existing(conn, _ids(request.form.getlist("student")))
        if ids:
            data.set_students(conn, meeting_id, ids)
            return redirect(url_for("pages.attendance_meeting", meeting_id=meeting_id))
        error = "Kies minstens één student."
    context = dict(meeting=meeting, error=error, **_picker(data.entries(conn, meeting_id)))
    if _is_fetch():
        return render_template("_attendance_picker.html", **context)
    page = dict(_page("Studenten kiezen"), parent={"title": data.title(meeting),
                                                   "href": url_for("pages.attendance_meeting", meeting_id=meeting_id)})
    return render_template("attendance_students.html", page=page, active="attendance", **context), 400 if error else 200


@bp.post("/instellingen/aanwezigheid")
def save_attendance_setting():
    """F2, F2a."""
    error = data.save_settings(get_db(), request.form.get("aan") == "1", request.form)
    if error:
        return redirect(url_for("pages.settings", aanwezigheid="fout", aanwezigheid_fout=error) + "#aanwezigheid")
    return redirect(url_for("pages.settings", aanwezigheid="ok") + "#aanwezigheid")
