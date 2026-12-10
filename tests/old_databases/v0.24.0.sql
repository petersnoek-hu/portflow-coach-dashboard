BEGIN TRANSACTION;
CREATE TABLE ai_advice (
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
CREATE TABLE ai_judgment (
    review_request_id  INTEGER PRIMARY KEY,
    judgment           TEXT NOT NULL,             -- JSON: {code: {"level": 0-4, "text": "..."}}
    saved_at           TEXT NOT NULL              -- ISO timestamp (UTC)
);
CREATE TABLE ai_log (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    at                 TEXT NOT NULL,             -- ISO timestamp (UTC) of the last occurrence
    topic              TEXT NOT NULL,             -- Ollama, Downloaden, Proefvraag, Advies, Vervolgvraag, Instellingen
    ok                 INTEGER NOT NULL,          -- 1: worked, 0: failed
    text               TEXT NOT NULL,             -- what happened, in plain Dutch
    detail             TEXT NOT NULL DEFAULT '',  -- the technical message of the system
    times              INTEGER NOT NULL DEFAULT 1 -- the same check repeated (F1: not a line per page view)
);
CREATE TABLE attendance (
    meeting_id   INTEGER NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
    student_id   INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    status       TEXT,                             -- attendance.STATUSES; NULL = not filled in yet
    minutes_late INTEGER,                          -- only with status 'late'; NULL = unknown ("?")
    left_early   INTEGER NOT NULL DEFAULT 0,       -- only with status 'present'
    note         TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (meeting_id, student_id)
);
CREATE TABLE choice_items (
    id          INTEGER PRIMARY KEY,
    list_id     INTEGER NOT NULL REFERENCES choice_lists(id) ON DELETE CASCADE,
    code        TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    position    INTEGER NOT NULL DEFAULT 0
);
INSERT INTO "choice_items" VALUES(1,1,'Open projecten','Open Projecten (jaar 2)',0);
INSERT INTO "choice_items" VALUES(2,1,'Open innovatieproject','Open Innovatieproject (semester 5, 6 of 7)',1);
INSERT INTO "choice_items" VALUES(3,1,'Stage','Stage (semester 5, 6 of 7)',2);
INSERT INTO "choice_items" VALUES(4,1,'Minor','Minor (semester 6)',3);
INSERT INTO "choice_items" VALUES(5,1,'Afstuderen','Afstuderen (semester 8)',4);
INSERT INTO "choice_items" VALUES(6,1,'Duaal','Duaal',5);
INSERT INTO "choice_items" VALUES(7,2,'PO','product owner',0);
INSERT INTO "choice_items" VALUES(8,2,'SM','scrum master',1);
INSERT INTO "choice_items" VALUES(9,2,'2ePO','tweede product owner',2);
INSERT INTO "choice_items" VALUES(10,2,'2eSM','tweede scrum master',3);
CREATE TABLE choice_lists (
    id        INTEGER PRIMARY KEY,
    kind      TEXT NOT NULL,                 -- 'track', 'squad_role', 'tribe' or 'column'
    column_id INTEGER UNIQUE REFERENCES custom_columns(id) ON DELETE CASCADE
);
INSERT INTO "choice_lists" VALUES(1,'track',NULL);
INSERT INTO "choice_lists" VALUES(2,'squad_role',NULL);
INSERT INTO "choice_lists" VALUES(3,'tribe',NULL);
CREATE TABLE custom_columns (
    id          INTEGER PRIMARY KEY,
    code        TEXT NOT NULL,
    name        TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    type        TEXT NOT NULL,               -- 'percentage', 'text' or 'choice' (spec 024)
    position    INTEGER NOT NULL DEFAULT 0,
    is_demo     INTEGER NOT NULL DEFAULT 0
);
INSERT INTO "custom_columns" VALUES(1,'AW','Aanwezigheid','Aanwezigheid bij de stand-ups','percentage',0,1);
INSERT INTO "custom_columns" VALUES(2,'NT','Notitie','Eigen aantekening van de coach','text',1,1);
CREATE TABLE custom_values (
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    column_id  INTEGER NOT NULL REFERENCES custom_columns(id) ON DELETE CASCADE,
    value      TEXT NOT NULL,
    PRIMARY KEY (student_id, column_id)
);
INSERT INTO "custom_values" VALUES(1,1,'92');
INSERT INTO "custom_values" VALUES(1,2,'Wil richting UX-onderzoek groeien');
INSERT INTO "custom_values" VALUES(2,1,'75');
INSERT INTO "custom_values" VALUES(4,1,'60');
INSERT INTO "custom_values" VALUES(4,2,'Plant deze week een coachgesprek');
CREATE TABLE evaluations (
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
INSERT INTO "evaluations" VALUES(1,1,'OC','assessed','1','2026-09-22','Joost Hendriks',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(2,1,'OC','assessed','2','2026-10-27','Joost Hendriks',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(3,1,'KO','assessed','1','2026-09-22','Joost Hendriks',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(4,1,'JKO','assessed','1','2026-10-06','Joost Hendriks',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(5,1,'KPM','assessed','1','2026-09-29','Joost Hendriks',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(6,1,'KPM','assessed','2','2026-11-03','Joost Hendriks',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(7,1,'PL','assessed','1','2026-09-24','Marieke Ploeg',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(8,1,'BD','assessed','2','2026-10-08','Marieke Ploeg',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(9,1,'SW','assessed','1','2026-09-24','Marieke Ploeg',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(10,1,'SW','assessed','1','2026-10-22','Marieke Ploeg',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(11,1,'FO','assessed','1','2026-10-08','Marieke Ploeg',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(12,1,'PH','assessed','1','2026-10-15','Marieke Ploeg',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(13,1,'RE','assessed','1','2026-10-15','Marieke Ploeg',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(14,2,'OC','assessed','0','2026-09-15','Joost Hendriks',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(15,2,'OC','assessed','2','2026-10-20','Joost Hendriks',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(16,2,'KO','assessed','1','2026-10-06','Joost Hendriks',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(17,2,'PL','assessed','1','2026-09-24','Marieke Ploeg',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(18,2,'SW','self',NULL,'2026-11-05',NULL,9001,'SW 1ste evaluatie','not_started',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(19,3,'PL','assessed','1','2026-09-24','Marieke Ploeg',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(20,3,'BD','assessed','1','2026-10-01','Marieke Ploeg',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(21,3,'SW','assessed','2','2026-10-22','Marieke Ploeg',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(22,3,'FO','assessed','1','2026-10-08','Marieke Ploeg',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(23,3,'PH','assessed','1','2026-10-15','Marieke Ploeg',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(24,3,'RE','assessed','1','2026-10-29','Marieke Ploeg',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(25,4,'OC','assessed','2','2026-09-29','Joost Hendriks',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(26,4,'KO','assessed','2','2026-10-13','Joost Hendriks',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(27,4,'JKO','assessed','1','2026-10-13','Joost Hendriks',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(28,4,'KPM','assessed','2','2026-10-27','Joost Hendriks',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(29,4,'PL','self',NULL,'2026-10-30',NULL,9002,'PL niveau 2','denied',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(30,5,'OC','assessed','1','2026-09-29','Joost Hendriks',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(31,5,'KO','assessed','1','2026-10-13','Joost Hendriks',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(32,5,'JKO','assessed','1','2026-10-13','Joost Hendriks',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(33,5,'KPM','assessed','1','2026-10-27','Joost Hendriks',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(34,5,'PL','assessed','1','2026-10-01','Ruben Smit',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(35,6,'OC','assessed','2','2026-09-17','Femke Bos',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(36,6,'OC','assessed','3','2026-10-29','Femke Bos',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(37,6,'KO','assessed','2','2026-09-17','Femke Bos',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(38,6,'JKO','assessed','2','2026-09-24','Femke Bos',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(39,6,'JKO','assessed','2','2026-10-22','Femke Bos',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(40,6,'KPM','assessed','2','2026-10-01','Femke Bos',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(41,6,'KPM','assessed','3','2026-11-05','Femke Bos',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(42,6,'PL','assessed','2','2026-09-24','Ruben Smit',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(43,6,'BD','assessed','2','2026-10-08','Ruben Smit',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(44,6,'BD','assessed','3','2026-10-21','Kevin Brandsma',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(45,6,'SW','assessed','2','2026-10-08','Ruben Smit',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(46,6,'FO','assessed','3','2026-10-29','Ruben Smit',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(47,6,'PH','assessed','2','2026-10-15','Ruben Smit',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(48,6,'RE','assessed','2','2026-10-15','Ruben Smit',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(49,7,'OC','assessed','2','2026-09-17','Femke Bos',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(50,7,'KPM','assessed','2','2026-10-01','Femke Bos',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(51,7,'PL','assessed','2','2026-09-24','Marieke Ploeg',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(52,7,'SW','assessed','2','2026-10-08','Marieke Ploeg',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(53,7,'OC','self',NULL,'2026-11-06',NULL,9003,'Eindassessment semester 5','not_started',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(54,7,'KO','self',NULL,'2026-11-06',NULL,9003,'Eindassessment semester 5','not_started',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(55,7,'JKO','self',NULL,'2026-11-06',NULL,9003,'Eindassessment semester 5','not_started',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(56,7,'KPM','self',NULL,'2026-11-06',NULL,9003,'Eindassessment semester 5','not_started',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(57,7,'PL','self',NULL,'2026-11-06',NULL,9003,'Eindassessment semester 5','not_started',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(58,7,'BD','self',NULL,'2026-11-06',NULL,9003,'Eindassessment semester 5','not_started',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(59,7,'SW','self',NULL,'2026-11-06',NULL,9003,'Eindassessment semester 5','not_started',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(60,7,'FO','self',NULL,'2026-11-06',NULL,9003,'Eindassessment semester 5','not_started',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(61,7,'PH','self',NULL,'2026-11-06',NULL,9003,'Eindassessment semester 5','not_started',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(62,7,'RE','self',NULL,'2026-11-06',NULL,9003,'Eindassessment semester 5','not_started',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(63,8,'OC','assessed','1','2026-05-12','Femke Bos',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(64,8,'OC','assessed','2','2026-09-24','Femke Bos',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(65,8,'KO','assessed','2','2026-10-01','Femke Bos',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(66,8,'SW','assessed','1','2026-09-10','Marieke Ploeg',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(67,8,'SW','assessed','1','2026-10-01','Marieke Ploeg',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(68,8,'SW','assessed','2','2026-10-29','Marieke Ploeg',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(69,8,'RE','assessed','2','2026-10-15','Marieke Ploeg',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(70,9,'OC','assessed','1','2026-10-06','Joost Hendriks',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(71,9,'KO','assessed','1','2026-10-13','Joost Hendriks',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(72,9,'PL','assessed','1','2026-10-01','Marieke Ploeg',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(73,9,'BD','assessed','1','2026-10-22','Marieke Ploeg',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(74,10,'SW','assessed','1','2026-10-22','Ruben Smit',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(75,10,'OC','self',NULL,'2026-11-04',NULL,9004,'OC & KO 1ste evaluatie','in_progress',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(76,10,'KO','self',NULL,'2026-11-04',NULL,9004,'OC & KO 1ste evaluatie','in_progress',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(77,11,'KO','assessed','1','2026-10-06','Femke Bos',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(78,11,'PL','assessed','1','2026-10-01','Marieke Ploeg',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(79,14,'OC','assessed','2','2026-09-17','Femke Bos',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(80,14,'KO','assessed','3','2026-10-08','Femke Bos',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(81,14,'PL','assessed','2','2026-09-24','Marieke Ploeg',NULL,NULL,'scored',NULL,NULL,1);
INSERT INTO "evaluations" VALUES(82,14,'FO','assessed','2','2026-10-15','Marieke Ploeg',NULL,NULL,'scored',NULL,NULL,1);
CREATE TABLE evidence_comments (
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
CREATE TABLE evidence_fetches (
    student_id  INTEGER PRIMARY KEY REFERENCES students(id) ON DELETE CASCADE,
    fetched_at  TEXT NOT NULL DEFAULT '',
    collections INTEGER NOT NULL DEFAULT 0,
    error       TEXT NOT NULL DEFAULT ''
);
CREATE TABLE evidence_items (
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
CREATE TABLE excluded_assessors (
    name_key TEXT PRIMARY KEY,
    name     TEXT NOT NULL
);
CREATE TABLE guilds (
    id          INTEGER PRIMARY KEY,
    code        TEXT NOT NULL UNIQUE,
    name        TEXT NOT NULL,
    role_name   TEXT NOT NULL DEFAULT '',       -- beroepsrol, e.g. "Front-end developer"
    description TEXT NOT NULL DEFAULT '',       -- of the professional role
    color       TEXT NOT NULL DEFAULT '#909DB9',
    is_demo     INTEGER NOT NULL DEFAULT 0
);
INSERT INTO "guilds" VALUES(1,'UX','UI/UX gilde','UI/UX designer','','#880E4F',0);
INSERT INTO "guilds" VALUES(2,'BIT','Business IT gilde','Business IT engineer','','#9A7300',0);
INSERT INTO "guilds" VALUES(3,'CS','Cybersecurity gilde','Cybersecurity engineer','','#085308',0);
INSERT INTO "guilds" VALUES(4,'CI','Cloud & Infra gilde','Cloud & Infra engineer','','#59C759',0);
INSERT INTO "guilds" VALUES(5,'FE','Front-end gilde','Front-end developer','','#D35400',0);
INSERT INTO "guilds" VALUES(6,'BE','Back-end gilde','Back-end developer','','#B71C1C',0);
INSERT INTO "guilds" VALUES(7,'AI','AI gilde','AI engineer','','#4B0082',0);
INSERT INTO "guilds" VALUES(8,'GD','Game development gilde','Game developer','','#8950C7',0);
INSERT INTO "guilds" VALUES(9,'TI','Embedded technologie gilde','Embedded technologie engineer','','#001F3F',0);
CREATE TABLE meetings (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    date        TEXT NOT NULL,                     -- ISO date
    start_time  TEXT NOT NULL,                     -- HH:MM
    end_time    TEXT NOT NULL,
    group_key   TEXT NOT NULL DEFAULT '',          -- the group it was made for (attendance.groups)
    closed_at   TEXT                               -- F15: local ISO timestamp; NULL = open
);
CREATE TABLE notes (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id  INTEGER REFERENCES students(id) ON DELETE CASCADE,
    squad_id    INTEGER REFERENCES squads(id) ON DELETE CASCADE,
    text        TEXT NOT NULL,                     -- Markdown
    created_at  TEXT NOT NULL,                     -- ISO timestamp (UTC)
    updated_at  TEXT,                              -- ISO timestamp (UTC) of the last change, F7
    CHECK ((student_id IS NULL) != (squad_id IS NULL))
);
CREATE TABLE received_requests (
    review_request_id  INTEGER PRIMARY KEY,
    title              TEXT NOT NULL DEFAULT '',
    student_name       TEXT NOT NULL DEFAULT '',
    student_portflow_id INTEGER,                  -- requester.id, = students.portflow_user_id
    portfolio_id       INTEGER,
    status             TEXT NOT NULL,             -- not_started, in_progress, submitted, scored, denied
    created_at         TEXT NOT NULL DEFAULT '',  -- ISO timestamp (UTC)
    note               TEXT                       -- the student's note (HTML), spec 039
);
CREATE TABLE request_notes (
    review_request_id  INTEGER PRIMARY KEY,
    student_id         INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    portfolio_id       INTEGER NOT NULL,
    note               TEXT NOT NULL DEFAULT ''   -- HTML
);
CREATE TABLE review_comments (
    review_id          INTEGER PRIMARY KEY,
    student_id         INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    portfolio_id       INTEGER NOT NULL,
    review_request_id  INTEGER NOT NULL,
    role               TEXT NOT NULL DEFAULT '',  -- as Portflow gives it: self, coach, teacher, ...
    author             TEXT NOT NULL DEFAULT '',
    date               TEXT NOT NULL DEFAULT '',  -- ISO timestamp of submitting
    text               TEXT NOT NULL DEFAULT ''   -- HTML
);
CREATE TABLE review_drafts (
    review_request_id  INTEGER NOT NULL,
    skill              TEXT NOT NULL,             -- OC ... RE
    level              INTEGER,                   -- 0 (startniveau) .. 4, NULL if not chosen
    text               TEXT NOT NULL DEFAULT '',
    updated_at         TEXT NOT NULL,             -- ISO timestamp (UTC)
    PRIMARY KEY (review_request_id, skill)
);
CREATE TABLE semesters (
    id          INTEGER PRIMARY KEY,
    number      INTEGER NOT NULL UNIQUE,     -- 1..8
    osiris_code TEXT NOT NULL DEFAULT '',
    min_level   TEXT NOT NULL DEFAULT '',    -- minimum niveau toetsing (LEF)
    kpm_level   TEXT NOT NULL DEFAULT '',    -- niveau KPM
    mastery     TEXT NOT NULL DEFAULT '',    -- beheersingsniveau (Taakgericht, ...)
    is_demo     INTEGER NOT NULL DEFAULT 0
);
INSERT INTO "semesters" VALUES(1,1,'TICT-OV1SE1-26','4 van 10 op 1','Nvt','Taakgericht',1);
INSERT INTO "semesters" VALUES(2,2,'TICT-OV1SE2-26','8 van 10 op 1','Minimaal KPM op 1','Taakgericht',1);
INSERT INTO "semesters" VALUES(3,3,'TICT-OV2SE3-26','4 op 2, 6 op 1','Minimaal KPM op 1','Probleemgericht',1);
INSERT INTO "semesters" VALUES(4,4,'TICT-OV2SE4-26','8 op 2, 2 op 1','Minimaal KPM op 2','Probleemgericht',1);
INSERT INTO "semesters" VALUES(5,5,'TICT-OV3SE5-26','3 op 3, 7 op 2','Minimaal KPM op 2','Situatiegericht',1);
INSERT INTO "semesters" VALUES(6,6,'TICT-OV3SE6-26','4 op 3, 6 op 2','Minimaal KPM op 2','Situatiegericht',1);
INSERT INTO "semesters" VALUES(7,7,'TICT-OV4SE7-26','5 op 3, 5 op 2','Minimaal KPM op 2','Situatiegericht',1);
INSERT INTO "semesters" VALUES(8,8,'TICT-AFSTUD-25','','BOKSA','Situatiegericht',1);
CREATE TABLE settings (
    key   TEXT PRIMARY KEY,
    value TEXT
);
INSERT INTO "settings" VALUES('track_duaal_added','1');
INSERT INTO "settings" VALUES('guild_colors_lef','1');
INSERT INTO "settings" VALUES('tribe_column_adopted','1');
INSERT INTO "settings" VALUES('ai_prompt_replaced','1');
CREATE TABLE squads (
    id        INTEGER PRIMARY KEY,
    number    TEXT,                          -- two digits, unique when filled
    name      TEXT NOT NULL,
    client    TEXT NOT NULL DEFAULT '',      -- opdrachtgever
    display_name TEXT NOT NULL DEFAULT '',   -- weergavenaam, shown in the overviews (spec 012, F10-F12)
    full_name TEXT NOT NULL,
    is_demo   INTEGER NOT NULL DEFAULT 0
);
INSERT INTO "squads" VALUES(1,'04','Horizon','Stichting Verzonnen Zorg','Stichting Verzonnen Zorg - Horizon (04)','04 Horizon',1);
INSERT INTO "squads" VALUES(2,'11','Lantaarn','Gemeente Denkbeeldig','Gemeente Denkbeeldig - Lantaarn (11)','11 Lantaarn',1);
INSERT INTO "squads" VALUES(3,'15','Noorderlicht','Fictief Logistiek BV','Fictief Logistiek BV - Noorderlicht (15)','15 Noorderlicht',1);
CREATE TABLE staff (
    id              INTEGER PRIMARY KEY,
    name            TEXT NOT NULL UNIQUE,   -- full name: first_name + ' ' + last_name, as in Portflow
    first_name      TEXT NOT NULL DEFAULT '',
    last_name       TEXT NOT NULL DEFAULT '',
    is_coach        INTEGER NOT NULL DEFAULT 0,
    is_guild_master INTEGER NOT NULL DEFAULT 0,
    is_demo         INTEGER NOT NULL DEFAULT 0
);
INSERT INTO "staff" VALUES(1,'Marieke Ploeg','Marieke','Ploeg',1,0,1);
INSERT INTO "staff" VALUES(2,'Joost Hendriks','Joost','Hendriks',0,1,1);
INSERT INTO "staff" VALUES(3,'Femke Bos','Femke','Bos',0,1,1);
INSERT INTO "staff" VALUES(4,'Ruben Smit','Ruben','Smit',1,1,1);
CREATE TABLE staff_guilds (
    staff_id INTEGER NOT NULL REFERENCES staff(id) ON DELETE CASCADE,
    guild_id INTEGER NOT NULL REFERENCES guilds(id) ON DELETE CASCADE,
    PRIMARY KEY (staff_id, guild_id)
);
INSERT INTO "staff_guilds" VALUES(2,5);
INSERT INTO "staff_guilds" VALUES(2,1);
INSERT INTO "staff_guilds" VALUES(3,7);
INSERT INTO "staff_guilds" VALUES(3,6);
INSERT INTO "staff_guilds" VALUES(4,8);
CREATE TABLE student_guilds (
    student_id      INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    guild_id        INTEGER NOT NULL REFERENCES guilds(id) ON DELETE CASCADE,
    guild_master_id INTEGER REFERENCES staff(id) ON DELETE SET NULL,
    PRIMARY KEY (student_id, guild_id)
);
INSERT INTO "student_guilds" VALUES(1,5,2);
INSERT INTO "student_guilds" VALUES(2,5,2);
INSERT INTO "student_guilds" VALUES(3,7,3);
INSERT INTO "student_guilds" VALUES(4,8,2);
INSERT INTO "student_guilds" VALUES(5,8,2);
INSERT INTO "student_guilds" VALUES(6,3,3);
INSERT INTO "student_guilds" VALUES(7,2,3);
INSERT INTO "student_guilds" VALUES(8,7,3);
INSERT INTO "student_guilds" VALUES(9,1,2);
INSERT INTO "student_guilds" VALUES(10,1,2);
INSERT INTO "student_guilds" VALUES(11,6,3);
INSERT INTO "student_guilds" VALUES(13,6,2);
INSERT INTO "student_guilds" VALUES(14,4,3);
INSERT INTO "student_guilds" VALUES(14,3,NULL);
CREATE TABLE student_portfolios (
    student_id   INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    portfolio_id INTEGER NOT NULL,
    signature    TEXT,                     -- spec 047: fingerprint of reviews and requests at the last full fetch
    PRIMARY KEY (student_id, portfolio_id)
);
CREATE TABLE students (
    id               INTEGER PRIMARY KEY,
    name             TEXT NOT NULL,
    student_number   TEXT,
    semester         INTEGER,                -- 1..8, NULL = nog in te delen
    start_date       TEXT,                   -- own start of the semester period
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
INSERT INTO "students" VALUES(1,'Lieke Jansen',NULL,3,NULL,1,8,1,NULL,1,NULL,1,NULL,NULL,0,1);
INSERT INTO "students" VALUES(2,'Sem Bakker',NULL,3,NULL,1,NULL,1,NULL,1,NULL,1,NULL,NULL,0,1);
INSERT INTO "students" VALUES(3,'Noor van Dijk',NULL,3,NULL,1,7,1,NULL,1,NULL,1,NULL,NULL,0,1);
INSERT INTO "students" VALUES(4,'Daan Mulder',NULL,4,NULL,2,NULL,1,NULL,4,NULL,1,NULL,NULL,0,1);
INSERT INTO "students" VALUES(5,'Eva Kok',NULL,4,NULL,2,9,1,NULL,4,NULL,1,NULL,NULL,0,1);
INSERT INTO "students" VALUES(6,'Milan de Wit',NULL,5,NULL,2,NULL,2,NULL,4,NULL,1,NULL,NULL,0,1);
INSERT INTO "students" VALUES(7,'Sara Hoekstra',NULL,5,NULL,3,NULL,3,NULL,1,NULL,1,NULL,NULL,0,1);
INSERT INTO "students" VALUES(8,'Jesse Peters',NULL,5,NULL,3,NULL,3,NULL,1,NULL,1,NULL,NULL,0,1);
INSERT INTO "students" VALUES(9,'Fleur Willems',NULL,2,NULL,3,NULL,NULL,NULL,1,NULL,1,NULL,NULL,0,1);
INSERT INTO "students" VALUES(10,'Tim Vos',NULL,2,NULL,1,NULL,NULL,NULL,4,NULL,1,NULL,NULL,0,1);
INSERT INTO "students" VALUES(11,'Lars Koster',NULL,3,NULL,NULL,NULL,1,NULL,1,NULL,1,NULL,NULL,0,1);
INSERT INTO "students" VALUES(12,'Iris Bouma',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,1,NULL,NULL,0,1);
INSERT INTO "students" VALUES(13,'Bram Smits',NULL,4,NULL,2,NULL,1,NULL,4,NULL,0,NULL,NULL,0,1);
INSERT INTO "students" VALUES(14,'Julia Meijer',NULL,6,NULL,3,NULL,4,NULL,1,NULL,1,NULL,NULL,0,1);
CREATE INDEX idx_evaluations_student ON evaluations (student_id);
CREATE INDEX idx_evaluations_request ON evaluations (review_request_id);
CREATE INDEX idx_attendance_student ON attendance (student_id);
CREATE TRIGGER staff_split_name AFTER INSERT ON staff WHEN NEW.first_name = '' BEGIN UPDATE staff SET first_name = CASE WHEN instr(name, ' ') > 0 THEN substr(name, 1, instr(name, ' ') - 1) ELSE name END, last_name = CASE WHEN instr(name, ' ') > 0 THEN substr(name, instr(name, ' ') + 1) ELSE '' END WHERE id = NEW.id; END;
CREATE UNIQUE INDEX idx_students_portflow_user ON students(portflow_user_id) WHERE portflow_user_id IS NOT NULL;
DELETE FROM "sqlite_sequence";
COMMIT;
