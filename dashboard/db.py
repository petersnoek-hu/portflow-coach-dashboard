"""SQLite storage. The tables follow docs/gegevensmodel.md, as far as needed so far."""

import re
import sqlite3
from pathlib import Path

from flask import Flask, current_app, g

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT
);

-- Coaches and guild masters: one person, one or both roles (specs 006, 007).
CREATE TABLE IF NOT EXISTS staff (
    id              INTEGER PRIMARY KEY,
    name            TEXT NOT NULL UNIQUE,   -- full name: first_name + ' ' + last_name, as in Portflow
    first_name      TEXT NOT NULL DEFAULT '',
    last_name       TEXT NOT NULL DEFAULT '',
    is_coach        INTEGER NOT NULL DEFAULT 0,
    is_guild_master INTEGER NOT NULL DEFAULT 0,
    is_demo         INTEGER NOT NULL DEFAULT 0
);

-- Assessors whose evaluations do not count (spec 019, F12, F13), by normalised name, so that
-- the choice is kept when the person is removed from the list.
CREATE TABLE IF NOT EXISTS excluded_assessors (
    name_key TEXT PRIMARY KEY,
    name     TEXT NOT NULL
);

-- Projects (squads), spec 012. full_name is derived: "NN name", or the name without a number.
CREATE TABLE IF NOT EXISTS squads (
    id        INTEGER PRIMARY KEY,
    number    TEXT,                          -- two digits, unique when filled
    name      TEXT NOT NULL,
    client    TEXT NOT NULL DEFAULT '',      -- opdrachtgever
    display_name TEXT NOT NULL DEFAULT '',   -- weergavenaam, shown in the overviews (spec 012, F10-F12)
    full_name TEXT NOT NULL,
    is_demo   INTEGER NOT NULL DEFAULT 0
);

-- Choice lists (spec 024): Invulling, Rol in de squad, Tribe (spec 072), and one list per choice column.
CREATE TABLE IF NOT EXISTS choice_lists (
    id        INTEGER PRIMARY KEY,
    kind      TEXT NOT NULL,                 -- 'track', 'squad_role', 'tribe' or 'column'
    column_id INTEGER UNIQUE REFERENCES custom_columns(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS choice_items (
    id          INTEGER PRIMARY KEY,
    list_id     INTEGER NOT NULL REFERENCES choice_lists(id) ON DELETE CASCADE,
    code        TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    position    INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS students (
    id               INTEGER PRIMARY KEY,
    name             TEXT NOT NULL,
    student_number   TEXT,
    semester         INTEGER,                -- 1..8, NULL = nog in te delen
    start_date       TEXT,                   -- own start of the semester period
    end_date         TEXT,                   -- own end of the semester period (spec 083)
    squad_id         INTEGER REFERENCES squads(id) ON DELETE SET NULL,
    squad_role_id    INTEGER REFERENCES choice_items(id) ON DELETE SET NULL,  -- rol in de squad (spec 024)
    track_id         INTEGER REFERENCES choice_items(id) ON DELETE SET NULL,  -- invulling (spec 024)
    tribe_id         INTEGER REFERENCES choice_items(id) ON DELETE SET NULL,  -- tribe (spec 072)
    coach_id         INTEGER REFERENCES staff(id) ON DELETE SET NULL,
    portflow_user_id INTEGER,                -- Portflow's inviter.id (spec 004), unique per student
    has_access       INTEGER NOT NULL DEFAULT 1,  -- 0 = portfolio not shared (n/b)
    fetched_at       TEXT,                   -- last successful fetch from Portflow (spec 005)
    notes            TEXT,                   -- free text; Excel import puts unknown columns here (spec 013)
    is_hidden        INTEGER NOT NULL DEFAULT 0,  -- hidden in the overview, not removed (spec 019, F4)
    is_demo          INTEGER NOT NULL DEFAULT 0
);

-- A student can have more than one shared portfolio (docs/gegevensmodel.md#student).
CREATE TABLE IF NOT EXISTS student_portfolios (
    student_id   INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    portfolio_id INTEGER NOT NULL,
    signature    TEXT,                     -- spec 047: fingerprint of reviews and requests at the last full fetch
    PRIMARY KEY (student_id, portfolio_id)
);

-- Guilds, each with its professional role (spec 006, F12-F19; spec 018; docs/gegevensmodel.md#gilde).
CREATE TABLE IF NOT EXISTS guilds (
    id          INTEGER PRIMARY KEY,
    code        TEXT NOT NULL UNIQUE,
    name        TEXT NOT NULL,
    role_name   TEXT NOT NULL DEFAULT '',       -- beroepsrol, e.g. "Front-end developer"
    description TEXT NOT NULL DEFAULT '',       -- of the professional role
    color       TEXT NOT NULL DEFAULT '#909DB9',
    is_demo     INTEGER NOT NULL DEFAULT 0
);

-- The guilds of a student (spec 016, spec 018): zero or more guilds, each with its own
-- guild master. No order and no "primary" guild.
CREATE TABLE IF NOT EXISTS student_guilds (
    student_id      INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    guild_id        INTEGER NOT NULL REFERENCES guilds(id) ON DELETE CASCADE,
    guild_master_id INTEGER REFERENCES staff(id) ON DELETE SET NULL,
    PRIMARY KEY (student_id, guild_id)
);

-- The guilds of a guild master (spec 006, F7, F18).
CREATE TABLE IF NOT EXISTS staff_guilds (
    staff_id INTEGER NOT NULL REFERENCES staff(id) ON DELETE CASCADE,
    guild_id INTEGER NOT NULL REFERENCES guilds(id) ON DELETE CASCADE,
    PRIMARY KEY (staff_id, guild_id)
);

-- Semesters with the assessment programme as free text (spec 009; docs/gegevensmodel.md#semester).
-- A student's semester stays a number in students.semester.
CREATE TABLE IF NOT EXISTS semesters (
    id          INTEGER PRIMARY KEY,
    number      INTEGER NOT NULL UNIQUE,     -- 1..8
    osiris_code TEXT NOT NULL DEFAULT '',
    min_level   TEXT NOT NULL DEFAULT '',    -- minimum niveau toetsing (LEF)
    kpm_level   TEXT NOT NULL DEFAULT '',    -- niveau KPM
    mastery     TEXT NOT NULL DEFAULT '',    -- beheersingsniveau (Taakgericht, ...)
    is_demo     INTEGER NOT NULL DEFAULT 0
);

-- Custom columns (docs/gegevensmodel.md#kolommen); managed in the spec Kolommen.
CREATE TABLE IF NOT EXISTS custom_columns (
    id          INTEGER PRIMARY KEY,
    code        TEXT NOT NULL,
    name        TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    type        TEXT NOT NULL,               -- 'percentage', 'text' or 'choice' (spec 024)
    position    INTEGER NOT NULL DEFAULT 0,
    is_demo     INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS custom_values (
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    column_id  INTEGER NOT NULL REFERENCES custom_columns(id) ON DELETE CASCADE,
    value      TEXT NOT NULL,
    PRIMARY KEY (student_id, column_id)
);

-- Local copy of Portflow feedback items, one row per skill (spec 005).
CREATE TABLE IF NOT EXISTS evaluations (
    id                    INTEGER PRIMARY KEY,
    student_id            INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    skill                 TEXT NOT NULL,      -- OC, KO, ... RE
    kind                  TEXT NOT NULL,      -- 'assessed' or 'self'
    level                 TEXT,               -- '0' (startniveau) .. '4', NULL if not assessed
    date                  TEXT NOT NULL,      -- ISO date, '' if unknown
    assessor              TEXT,
    review_request_id     INTEGER,
    review_request_title  TEXT,
    review_request_status TEXT,               -- not_started, in_progress, submitted, scored, denied,
                                              -- or 'not_scored' (Portflow: review_request_scored false)
    text                  TEXT,               -- the comment (HTML) of the student or assessor, spec 037
    open_reviewers        TEXT,               -- spec 046, F11: JSON list of names still to review (self rows of open requests)
    is_demo               INTEGER NOT NULL DEFAULT 0
);
-- Spec 047: without these, every lookup per student or per request reads the whole table.
CREATE INDEX IF NOT EXISTS idx_evaluations_student ON evaluations (student_id);
CREATE INDEX IF NOT EXISTS idx_evaluations_request ON evaluations (review_request_id);

-- Evidence of a student (spec 034), fetched when his page is opened; replaced per student.
-- skills: the codes OC ... RE it is linked to, comma separated; other = 1 when linked to no skill.
CREATE TABLE IF NOT EXISTS evidence_items (
    student_id   INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    evidence_id  INTEGER NOT NULL,
    name         TEXT NOT NULL DEFAULT '',
    kind         TEXT NOT NULL DEFAULT '',     -- file, free_text, url
    created_at   TEXT NOT NULL DEFAULT '',
    updated_at   TEXT NOT NULL DEFAULT '',
    collections  TEXT NOT NULL DEFAULT '',     -- collection names, "; " separated
    skills       TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (student_id, evidence_id)
);

-- Comments on evidence (spec 035): feedback requests (and plain comments) and, with parent_id,
-- the replies to them. Replaced per student with the evidence.
CREATE TABLE IF NOT EXISTS evidence_comments (
    comment_id   INTEGER PRIMARY KEY,
    student_id   INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    evidence_id  INTEGER NOT NULL,
    parent_id    INTEGER,                      -- NULL for a request or comment, set for a reply
    kind         TEXT NOT NULL DEFAULT '',     -- feedback_request, comment
    text         TEXT NOT NULL DEFAULT '',
    created_at   TEXT NOT NULL DEFAULT '',
    author_id    INTEGER,
    author_name  TEXT NOT NULL DEFAULT '',
    author_role  TEXT NOT NULL DEFAULT '',     -- as Portflow gives it (student, coach, ...)
    version      INTEGER                       -- version of the evidence it belongs to (spec 043, F1)
);

-- When the evidence of a student was last fetched (spec 034, F1), and the last problem if any.
CREATE TABLE IF NOT EXISTS evidence_fetches (
    student_id  INTEGER PRIMARY KEY REFERENCES students(id) ON DELETE CASCADE,
    fetched_at  TEXT NOT NULL DEFAULT '',
    collections INTEGER NOT NULL DEFAULT 0,
    error       TEXT NOT NULL DEFAULT ''
);

-- Review requests sent to the user (spec 030), replaced on every fetch round. No note, no due date.
CREATE TABLE IF NOT EXISTS received_requests (
    review_request_id  INTEGER PRIMARY KEY,
    title              TEXT NOT NULL DEFAULT '',
    student_name       TEXT NOT NULL DEFAULT '',
    student_portflow_id INTEGER,                  -- requester.id, = students.portflow_user_id
    portfolio_id       INTEGER,
    status             TEXT NOT NULL,             -- not_started, in_progress, submitted, scored, denied
    created_at         TEXT NOT NULL DEFAULT '',  -- ISO timestamp (UTC)
    note               TEXT,                      -- the student's note (HTML), spec 039
    invitation_id      INTEGER                    -- the invitation to the user (API §4.6 `id`), spec 073
);

-- Spec 037, F7: the note of every review request of a student (API §4.12), replaced per portfolio
-- on every fetch round. Only requests with a note that has visible text.
CREATE TABLE IF NOT EXISTS request_notes (
    review_request_id  INTEGER PRIMARY KEY,
    student_id         INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    portfolio_id       INTEGER NOT NULL,
    note               TEXT NOT NULL DEFAULT ''   -- HTML
);

-- Spec 037, F7: the general comment of every submitted review, by the student (role self) or an
-- assessor (API §4.15), replaced per portfolio on every fetch round. Only comments with visible text.
CREATE TABLE IF NOT EXISTS review_comments (
    review_id          INTEGER PRIMARY KEY,
    student_id         INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    portfolio_id       INTEGER NOT NULL,
    review_request_id  INTEGER NOT NULL,
    role               TEXT NOT NULL DEFAULT '',  -- as Portflow gives it: self, coach, teacher, ...
    author             TEXT NOT NULL DEFAULT '',
    date               TEXT NOT NULL DEFAULT '',  -- ISO timestamp of submitting
    text               TEXT NOT NULL DEFAULT ''   -- HTML
);

-- Spec 055, F8: the user's own draft assessment of a review request, per skill. Stays on the
-- laptop; nothing is sent to Portflow (F9).
CREATE TABLE IF NOT EXISTS review_drafts (
    review_request_id  INTEGER NOT NULL,
    skill              TEXT NOT NULL,             -- OC ... RE
    level              INTEGER,                   -- 0 (startniveau) .. 4, NULL if not chosen
    text               TEXT NOT NULL DEFAULT '',
    updated_at         TEXT NOT NULL,             -- ISO timestamp (UTC)
    PRIMARY KEY (review_request_id, skill)
);

-- Spec 073: per review request the own general comment (F0) and when the draft was last sent to Portflow (F7).
CREATE TABLE IF NOT EXISTS review_draft_extras (
    review_request_id  INTEGER PRIMARY KEY,
    general            TEXT NOT NULL DEFAULT '',
    sent_at            TEXT,                      -- ISO timestamp (UTC), NULL = never sent
    submitted_at       TEXT                       -- spec 074, F6: submitted by the dashboard (UTC), NULL = not
);

-- Spec 040, F9: the last AI advice per review request (stays on the laptop).
CREATE TABLE IF NOT EXISTS ai_advice (
    review_request_id  INTEGER PRIMARY KEY,
    model              TEXT NOT NULL,
    created_at         TEXT NOT NULL,             -- ISO timestamp (UTC)
    advice             TEXT NOT NULL,             -- JSON: per skill code, level, reasoning, missing
    counts             TEXT NOT NULL,             -- JSON: what was sent (F2)
    service            TEXT NOT NULL DEFAULT 'lokaal',  -- lokaal or claude (F14)
    seconds            INTEGER,                   -- how long the model took (F20)
    prompt             TEXT,                      -- what was sent, names replaced, for follow-up questions (F21)
    conversation       TEXT NOT NULL DEFAULT '[]', -- JSON: follow-up questions and answers (F21)
    names              TEXT NOT NULL DEFAULT '{}', -- JSON: the name replacement used, to restore the real names (F23)
    judgment           TEXT NOT NULL DEFAULT '{}'  -- JSON: the assessor's own judgment sent with it (F25)
);

-- Spec 042: what the dashboard did for the AI advice (no names, no content, no secrets).
CREATE TABLE IF NOT EXISTS ai_log (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    at                 TEXT NOT NULL,             -- ISO timestamp (UTC) of the last occurrence
    topic              TEXT NOT NULL,             -- Ollama, Downloaden, Proefvraag, Advies, Vervolgvraag, Instellingen
    ok                 INTEGER NOT NULL,          -- 1: worked, 0: failed
    text               TEXT NOT NULL,             -- what happened, in plain Dutch
    detail             TEXT NOT NULL DEFAULT '',  -- the technical message of the system
    times              INTEGER NOT NULL DEFAULT 1 -- the same check repeated (F1: not a line per page view)
);

-- Spec 058: notes about exactly one student or one project (squad); they go when their subject goes.
CREATE TABLE IF NOT EXISTS notes (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id  INTEGER REFERENCES students(id) ON DELETE CASCADE,
    squad_id    INTEGER REFERENCES squads(id) ON DELETE CASCADE,
    text        TEXT NOT NULL,                     -- Markdown
    created_at  TEXT NOT NULL,                     -- ISO timestamp (UTC)
    updated_at  TEXT,                              -- ISO timestamp (UTC) of the last change, F7
    CHECK ((student_id IS NULL) != (squad_id IS NULL))
);

-- Spec 071: a meeting (bijeenkomst) with its own list of students; who takes part is recorded when
-- it is made, so that a student who changes coach or guild does not change the past.
CREATE TABLE IF NOT EXISTS meetings (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    date        TEXT NOT NULL,                     -- ISO date
    start_time  TEXT NOT NULL,                     -- HH:MM
    end_time    TEXT NOT NULL,
    group_key   TEXT NOT NULL DEFAULT '',          -- the group it was made for (attendance.groups)
    closed_at   TEXT                               -- F15: local ISO timestamp; NULL = open
);

CREATE TABLE IF NOT EXISTS attendance (
    meeting_id   INTEGER NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
    student_id   INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    status       TEXT,                             -- attendance.STATUSES; NULL = not filled in yet
    minutes_late INTEGER,                          -- only with status 'late'; NULL = unknown ("?")
    left_early   INTEGER NOT NULL DEFAULT 0,       -- only with status 'present'
    note         TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (meeting_id, student_id)
);
CREATE INDEX IF NOT EXISTS idx_attendance_student ON attendance (student_id);

-- Spec 040, F26: the assessor's own judgment per review request, kept when the advice is asked.
-- Spec 079, F6, F7: fields the dashboard filled from Portflow, each at most once per student.
CREATE TABLE IF NOT EXISTS autofilled (
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    field      TEXT NOT NULL,                     -- semester, track, coach, guild, guild_master
    value      TEXT NOT NULL,                     -- what was filled (an id; guild_master: "guild:staff")
    filled_at  TEXT NOT NULL,                     -- ISO timestamp (local)
    PRIMARY KEY (student_id, field)
);

CREATE TABLE IF NOT EXISTS ai_judgment (
    review_request_id  INTEGER PRIMARY KEY,
    judgment           TEXT NOT NULL,             -- JSON: {code: {"level": 0-4, "text": "..."}}
    saved_at           TEXT NOT NULL              -- ISO timestamp (UTC)
);

-- Spec 080: feedback requests to the user (API §4.17): the open ones and the completed ones asked in
-- the last 30 days, replaced on every fetch round. The details (from the comment) stay until fetched again.
CREATE TABLE IF NOT EXISTS feedback_invitations (
    invitation_id       INTEGER PRIMARY KEY,          -- the user's invitation (`id`)
    request_id          INTEGER NOT NULL,             -- the feedback request (`request.id`)
    comment_id          INTEGER,                      -- the comment with the question
    portfolio_id        INTEGER NOT NULL,             -- the student's portfolio
    recipient_id        INTEGER,                      -- the user (Portflow user id)
    student_portflow_id INTEGER,                      -- = students.portflow_user_id
    student_name        TEXT NOT NULL DEFAULT '',
    resource_type       TEXT NOT NULL DEFAULT '',     -- EvidenceVersion or Collection
    resource_id         INTEGER,                      -- the evidence version or the collection
    resource_name       TEXT NOT NULL DEFAULT '',
    completed           INTEGER NOT NULL DEFAULT 0,
    created_at          TEXT NOT NULL DEFAULT '',     -- ISO timestamp (UTC)
    due_date            TEXT,                         -- suggested by the student, or NULL
    details_at          TEXT,                         -- when the details were fetched; NULL = not yet
    details_error       TEXT NOT NULL DEFAULT '',     -- why they could not be fetched (Dutch)
    text                TEXT,                         -- the question (HTML)
    evidence_id         INTEGER,                      -- the piece of evidence (not the version), NULL for a collection
    version             INTEGER,                      -- the version of the evidence
    goals               TEXT NOT NULL DEFAULT '[]',   -- JSON: [{requested_goal_id, name, code}], the skills asked about
    invitees            TEXT NOT NULL DEFAULT '[]'    -- JSON: [{id, name, role, completed}], everyone asked
);

-- Spec 080, F5 (D1): the replies under the question, and the other remarks on the same evidence or
-- collection (with their replies), per invitation; replaced when the details are fetched.
CREATE TABLE IF NOT EXISTS feedback_messages (
    invitation_id  INTEGER NOT NULL,
    comment_id     INTEGER NOT NULL,
    parent_id      INTEGER,                    -- the comment it replies to; NULL for a remark
    kind           TEXT NOT NULL,              -- reply (under the question) or remark
    text           TEXT NOT NULL DEFAULT '',   -- HTML
    created_at     TEXT NOT NULL DEFAULT '',
    author_id      INTEGER,
    author_name    TEXT NOT NULL DEFAULT '',
    author_role    TEXT NOT NULL DEFAULT '',   -- as Portflow gives it (student, coach, assessor, ...)
    PRIMARY KEY (invitation_id, comment_id)
);

-- Spec 080, F6: the user's own answer, kept on the laptop until it is sent. part: 'algemeen' or the
-- requested goal id (API §4.17, `goals[].id`).
CREATE TABLE IF NOT EXISTS feedback_drafts (
    invitation_id  INTEGER NOT NULL,
    part           TEXT NOT NULL,
    text           TEXT NOT NULL DEFAULT '',
    updated_at     TEXT NOT NULL,
    PRIMARY KEY (invitation_id, part)
);
"""

# The students table on its own, to rebuild it without old columns (spec 018, F9).
STUDENTS_TABLE = re.search(r"CREATE TABLE IF NOT EXISTS students \(.*?\n\);", SCHEMA, re.S).group(0)
STUDENT_COLUMNS = [line.split()[0] for line in STUDENTS_TABLE.splitlines()[1:-1] if line.strip()]

def connect(path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(path: str) -> None:
    """Create the database file and tables if needed; safe to run on every start."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with connect(path) as conn:
        conn.executescript(SCHEMA)
        _migrate(conn)  # no roles are added: a new dashboard starts without them (spec 008, F9)
    conn.close()


_SPLIT_NAME = ("first_name = CASE WHEN instr(name, ' ') > 0 THEN substr(name, 1, instr(name, ' ') - 1) ELSE name END, "
               "last_name = CASE WHEN instr(name, ' ') > 0 THEN substr(name, instr(name, ' ') + 1) ELSE '' END")


def _migrate(conn: sqlite3.Connection) -> None:
    """Add columns introduced after a table already existed (there is no migration tool)."""
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(students)")}
    if "portflow_user_id" not in columns:
        conn.execute("ALTER TABLE students ADD COLUMN portflow_user_id INTEGER")
    if "fetched_at" not in columns:
        conn.execute("ALTER TABLE students ADD COLUMN fetched_at TEXT")
    if "notes" not in columns:
        conn.execute("ALTER TABLE students ADD COLUMN notes TEXT")
    if "is_hidden" not in columns:
        conn.execute("ALTER TABLE students ADD COLUMN is_hidden INTEGER NOT NULL DEFAULT 0")   # spec 019, F4
    if "end_date" not in columns:   # spec 083, F1
        conn.execute("ALTER TABLE students ADD COLUMN end_date TEXT")
    if "tribe_id" not in columns:   # spec 072, F1
        conn.execute("ALTER TABLE students ADD COLUMN tribe_id INTEGER REFERENCES choice_items(id) ON DELETE SET NULL")
    if "signature" not in {row["name"] for row in conn.execute("PRAGMA table_info(student_portfolios)")}:
        conn.execute("ALTER TABLE student_portfolios ADD COLUMN signature TEXT")   # spec 047
    evaluation_columns = {row["name"] for row in conn.execute("PRAGMA table_info(evaluations)")}
    if "text" not in evaluation_columns:
        conn.execute("ALTER TABLE evaluations ADD COLUMN text TEXT")   # spec 037, F1
    if "open_reviewers" not in evaluation_columns:
        conn.execute("ALTER TABLE evaluations ADD COLUMN open_reviewers TEXT")   # spec 046, F11
    if _table_exists(conn, "evidence_comments") and "version" not in {
            r["name"] for r in conn.execute("PRAGMA table_info(evidence_comments)")}:
        conn.execute("ALTER TABLE evidence_comments ADD COLUMN version INTEGER")   # spec 043, F1
    if "note" not in {row["name"] for row in conn.execute("PRAGMA table_info(received_requests)")}:
        conn.execute("ALTER TABLE received_requests ADD COLUMN note TEXT")   # spec 039, F5
    if "invitation_id" not in {row["name"] for row in conn.execute("PRAGMA table_info(received_requests)")}:
        conn.execute("ALTER TABLE received_requests ADD COLUMN invitation_id INTEGER")   # spec 073
    if _table_exists(conn, "review_draft_extras") and "submitted_at" not in {
            r["name"] for r in conn.execute("PRAGMA table_info(review_draft_extras)")}:
        conn.execute("ALTER TABLE review_draft_extras ADD COLUMN submitted_at TEXT")   # spec 074, F6
    if _table_exists(conn, "ai_advice") and "service" not in {r["name"] for r in conn.execute("PRAGMA table_info(ai_advice)")}:
        conn.execute("ALTER TABLE ai_advice ADD COLUMN service TEXT NOT NULL DEFAULT 'lokaal'")   # spec 040, F14
    if _table_exists(conn, "ai_advice") and "seconds" not in {r["name"] for r in conn.execute("PRAGMA table_info(ai_advice)")}:
        conn.execute("ALTER TABLE ai_advice ADD COLUMN seconds INTEGER")                          # spec 040, F20
        conn.execute("ALTER TABLE ai_advice ADD COLUMN prompt TEXT")                              # spec 040, F21
        conn.execute("ALTER TABLE ai_advice ADD COLUMN conversation TEXT NOT NULL DEFAULT '[]'")
    if _table_exists(conn, "ai_advice") and "names" not in {r["name"] for r in conn.execute("PRAGMA table_info(ai_advice)")}:
        conn.execute("ALTER TABLE ai_advice ADD COLUMN names TEXT NOT NULL DEFAULT '{}'")           # spec 040, F23
    if _table_exists(conn, "ai_advice") and "judgment" not in {r["name"] for r in conn.execute("PRAGMA table_info(ai_advice)")}:
        conn.execute("ALTER TABLE ai_advice ADD COLUMN judgment TEXT NOT NULL DEFAULT '{}'")        # spec 040, F25
    from .choices import add_duaal_once, ensure_lists, migrate_student_texts   # spec 024
    ensure_lists(conn)
    add_duaal_once(conn)   # spec 049, F2
    if "track" in columns:
        migrate_student_texts(conn)
    has_roles = _table_exists(conn, "professional_roles")   # before spec 018
    role_columns = {row["name"] for row in conn.execute("PRAGMA table_info(professional_roles)")}
    if has_roles and "color" not in role_columns:
        conn.execute("ALTER TABLE professional_roles ADD COLUMN color TEXT NOT NULL DEFAULT '#909DB9'")
        conn.execute("ALTER TABLE professional_roles ADD COLUMN is_demo INTEGER NOT NULL DEFAULT 0")
    squad_columns = {row["name"] for row in conn.execute("PRAGMA table_info(squads)")}
    if "number" not in squad_columns:
        # Spec 012: take the number from the full name ("04 Horizon" -> 04, "Horizon").
        conn.execute("ALTER TABLE squads ADD COLUMN number TEXT")
        conn.execute("ALTER TABLE squads ADD COLUMN client TEXT NOT NULL DEFAULT ''")
        for row in conn.execute("SELECT id, full_name FROM squads").fetchall():
            first, _, rest = (row["full_name"] or "").partition(" ")
            if first.isdigit() and len(first) <= 2 and rest:
                conn.execute("UPDATE squads SET number = ?, name = ? WHERE id = ?", (first.zfill(2), rest, row["id"]))
    if has_roles:
        _migrate_student_guilds(conn, columns)
    squad_columns = {row["name"] for row in conn.execute("PRAGMA table_info(squads)")}
    if "display_name" not in squad_columns:
        conn.execute("ALTER TABLE squads ADD COLUMN display_name TEXT NOT NULL DEFAULT ''")
        from .projects import fill_display_names   # F11: existing projects, once
        fill_display_names(conn)
    if "color" in squad_columns:
        conn.execute("ALTER TABLE squads DROP COLUMN color")   # spec 012: projects have no colour any more
    staff_columns = {row["name"] for row in conn.execute("PRAGMA table_info(staff)")}
    if "is_coach" not in staff_columns:
        # Before specs 006/007 the list had no roles; existing names become coaches.
        conn.execute("ALTER TABLE staff ADD COLUMN is_coach INTEGER NOT NULL DEFAULT 0")
        conn.execute("ALTER TABLE staff ADD COLUMN is_guild_master INTEGER NOT NULL DEFAULT 0")
        conn.execute("UPDATE staff SET is_coach = 1")
    if "first_name" not in staff_columns:
        # Spec 006, F20: split existing names at the first space.
        conn.execute("ALTER TABLE staff ADD COLUMN first_name TEXT NOT NULL DEFAULT ''")
        conn.execute("ALTER TABLE staff ADD COLUMN last_name TEXT NOT NULL DEFAULT ''")
        conn.execute(f"UPDATE staff SET {_SPLIT_NAME}")
    # Any insert with only a full name gets it split at the first space (spec 006, F20).
    conn.execute("CREATE TRIGGER IF NOT EXISTS staff_split_name AFTER INSERT ON staff "
                 f"WHEN NEW.first_name = '' BEGIN UPDATE staff SET {_SPLIT_NAME} WHERE id = NEW.id; END")
    guild_link_columns = {row["name"] for row in conn.execute("PRAGMA table_info(staff_guilds)")}
    if "role_id" in guild_link_columns:
        # Before guilds had their own list, a guild master's guilds were professional roles.
        # Those links lapse (spec 006, open question "Bestaande koppelingen").
        conn.execute("DROP TABLE staff_guilds")
        conn.execute("CREATE TABLE staff_guilds ("
                     "staff_id INTEGER NOT NULL REFERENCES staff(id) ON DELETE CASCADE, "
                     "guild_id INTEGER NOT NULL REFERENCES guilds(id) ON DELETE CASCADE, "
                     "PRIMARY KEY (staff_id, guild_id))")
    if has_roles:
        _merge_roles_into_guilds(conn)
    conn.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_students_portflow_user "
        "ON students(portflow_user_id) WHERE portflow_user_id IS NOT NULL"
    )
    from .guilds import S_PRESET_COLORS_APPLIED, apply_preset_colors
    if not conn.execute("SELECT 1 FROM settings WHERE key = ?", (S_PRESET_COLORS_APPLIED,)).fetchone():
        # Spec 048, F2: once, Open-ICT guilds still in the default colour get their LEF colour.
        apply_preset_colors(conn)
        conn.execute("INSERT INTO settings (key, value) VALUES (?, '1')", (S_PRESET_COLORS_APPLIED,))
    from .tribes import adopt_own_column
    adopt_own_column(conn)   # spec 072, F5
    from .table_columns import merge_compact
    merge_compact(conn)      # spec 082, F12: one list of columns for both progress tables
    from .ai_advice import extend_prompt, replace_old_prompt
    replace_old_prompt(conn)   # spec 067, F13
    extend_prompt(conn)        # spec 075, F7


def _table_exists(conn: sqlite3.Connection, name: str) -> bool:
    return conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (name,)).fetchone() is not None


def _merge_roles_into_guilds(conn: sqlite3.Connection) -> None:
    """Spec 018, F9: the professional role becomes a field of its guild; a role without a guild
    becomes a guild; the guilds of students point to the guild; the list of roles goes."""
    from .guilds import read_preset

    conn.commit()
    conn.execute("PRAGMA foreign_keys = OFF")   # tables are rebuilt; ids stay the same
    try:
        preset_names = {code: name for code, name, _ in read_preset()}
        guild_columns = {row["name"] for row in conn.execute("PRAGMA table_info(guilds)")}
        conn.execute("CREATE TABLE guilds_new (id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE, name TEXT NOT NULL, "
                     "role_name TEXT NOT NULL DEFAULT '', description TEXT NOT NULL DEFAULT '', "
                     "color TEXT NOT NULL DEFAULT '#909DB9', is_demo INTEGER NOT NULL DEFAULT 0)")
        guild_of_role: dict[int, int] = {}
        if "role_id" in guild_columns:
            for g in conn.execute("SELECT g.*, r.name AS role_name, r.description FROM guilds g "
                                  "JOIN professional_roles r ON r.id = g.role_id").fetchall():
                conn.execute("INSERT INTO guilds_new (id, code, name, role_name, description, color, is_demo) "
                             "VALUES (?, ?, ?, ?, ?, ?, ?)",
                             (g["id"], g["code"], g["name"], g["role_name"], g["description"], g["color"], g["is_demo"]))
                guild_of_role[g["role_id"]] = g["id"]
        else:
            conn.execute("INSERT INTO guilds_new SELECT id, code, name, role_name, description, color, is_demo FROM guilds")
        for r in conn.execute("SELECT * FROM professional_roles").fetchall():
            if r["id"] in guild_of_role:
                continue
            same_code = conn.execute("SELECT id FROM guilds_new WHERE code = ?", (r["code"],)).fetchone()
            if same_code:
                guild_of_role[r["id"]] = same_code["id"]
                continue
            guild_of_role[r["id"]] = conn.execute(
                "INSERT INTO guilds_new (code, name, role_name, description, color, is_demo) VALUES (?, ?, ?, ?, ?, ?)",
                (r["code"], preset_names.get(r["code"], r["name"]), r["name"], r["description"], r["color"], r["is_demo"]),
            ).lastrowid
        conn.execute("DROP TABLE guilds")
        conn.execute("ALTER TABLE guilds_new RENAME TO guilds")

        links = conn.execute("SELECT student_id, role_id, guild_master_id FROM student_guilds").fetchall()
        conn.execute("DROP TABLE student_guilds")
        conn.execute("CREATE TABLE student_guilds ("
                     "student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE, "
                     "guild_id INTEGER NOT NULL REFERENCES guilds(id) ON DELETE CASCADE, "
                     "guild_master_id INTEGER REFERENCES staff(id) ON DELETE SET NULL, "
                     "PRIMARY KEY (student_id, guild_id))")
        conn.executemany("INSERT OR IGNORE INTO student_guilds (student_id, guild_id, guild_master_id) VALUES (?, ?, ?)",
                         [(l["student_id"], guild_of_role[l["role_id"]], l["guild_master_id"])
                          for l in links if l["role_id"] in guild_of_role])

        # The old columns primary_role_id and guild_master_id (spec 016) refer to the role list;
        # rebuild students without them, or every change to a student would fail.
        student_columns = [row["name"] for row in conn.execute("PRAGMA table_info(students)")]
        if "primary_role_id" in student_columns:
            keep = [c for c in STUDENT_COLUMNS if c in student_columns]
            conn.execute(STUDENTS_TABLE.replace("CREATE TABLE IF NOT EXISTS students", "CREATE TABLE students_new"))
            conn.execute(f"INSERT INTO students_new ({', '.join(keep)}) SELECT {', '.join(keep)} FROM students")
            conn.execute("DROP TABLE students")
            conn.execute("ALTER TABLE students_new RENAME TO students")
        conn.execute("DROP TABLE professional_roles")
        conn.commit()
    finally:
        conn.execute("PRAGMA foreign_keys = ON")


def _migrate_student_guilds(conn: sqlite3.Connection, student_columns: set[str]) -> None:
    """Spec 016, F3: primary role + guild master and secondary roles become rows in
    student_guilds. The old columns stay in old databases, but are emptied and unused."""
    if "primary_role_id" in student_columns:
        conn.execute("INSERT OR IGNORE INTO student_guilds (student_id, role_id, guild_master_id) "
                     "SELECT id, primary_role_id, guild_master_id FROM students WHERE primary_role_id IS NOT NULL")
        conn.execute("UPDATE students SET primary_role_id = NULL, guild_master_id = NULL")
    exists = conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'student_secondary_roles'").fetchone()
    if exists:
        conn.execute("INSERT OR IGNORE INTO student_guilds (student_id, role_id) "
                     "SELECT student_id, role_id FROM student_secondary_roles")
        conn.execute("DROP TABLE student_secondary_roles")


S_SIDEBAR_COLLAPSED = "sidebar_collapsed"   # spec 061, F6: "1" = collapsed
S_EVALUATION_SPLIT = "evaluation_split"   # spec 078, F3: share of the left part on the evaluation page, in %
EVALUATION_SPLIT_DEFAULT = 70.0   # spec 055, F1: about 70% / 30%
EVALUATION_SPLIT_RANGE = (10.0, 95.0)   # a sane stored value; app.js keeps the pixel limits of spec 078, F2


def evaluation_split(path: str) -> float:
    """Spec 078, F3: the stored share of the left part; absent or invalid = the default."""
    try:
        value = float(get_setting(path, S_EVALUATION_SPLIT) or "")
    except ValueError:
        return EVALUATION_SPLIT_DEFAULT
    low, high = EVALUATION_SPLIT_RANGE
    return round(value, 1) if low <= value <= high else EVALUATION_SPLIT_DEFAULT


S_SETTINGS_PLACE = "settings_menu_place"   # spec 069: where the menu item Instellingen is
SETTINGS_PLACES = [("links", "in de linker navigatiekolom"), ("rechtsboven", "in het gebruikersmenu rechtsboven"),
                   ("allebei", "allebei")]   # spec 069, F1; labels are Dutch: they are shown to the user
SETTINGS_PLACE_DEFAULT = "rechtsboven"


def settings_place(path: str) -> str:
    """Spec 069, F1, F5: 'links', 'rechtsboven' or 'allebei'; absent or unknown = the default."""
    value = get_setting(path, S_SETTINGS_PLACE)
    return value if value in dict(SETTINGS_PLACES) else SETTINGS_PLACE_DEFAULT


def get_setting(path: str, key: str, default: str | None = None) -> str | None:
    """Read a setting; usable outside a request (for example in a background thread)."""
    conn = connect(path)
    try:
        row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    finally:
        conn.close()
    return row["value"] if row and row["value"] is not None else default


def set_setting(path: str, key: str, value: str | None) -> None:
    conn = connect(path)
    try:
        with conn:
            conn.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, value),
            )
    finally:
        conn.close()


S_USER_ADDED_AS_COACH = "user_added_as_coach"


def add_user_as_coach(path: str, name: str) -> None:
    """Spec 007, F2a: the user is added as coach automatically, but only once; if the user
    removes themself later, connecting again does not add them back."""
    if get_setting(path, S_USER_ADDED_AS_COACH) == "1":
        return
    conn = connect(path)
    try:
        with conn:
            row = conn.execute("SELECT id FROM staff WHERE name = ? AND is_demo = 0", (name,)).fetchone()
            if row:
                conn.execute("UPDATE staff SET is_coach = 1 WHERE id = ?", (row["id"],))
            else:
                conn.execute("INSERT INTO staff (name, is_coach, is_demo) VALUES (?, 1, 0)", (name,))
    finally:
        conn.close()
    set_setting(path, S_USER_ADDED_AS_COACH, "1")


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = connect(current_app.config["DATABASE"])
    return g.db


def close_db(_exc=None) -> None:
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_app(app: Flask) -> None:
    init_db(app.config["DATABASE"])
    app.teardown_appcontext(close_db)
