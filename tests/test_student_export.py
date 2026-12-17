"""Tests for spec 054: the export of one student as a zip. A fake Portflow; invented data."""

import csv
import hashlib
import io
import json
import sqlite3
import tempfile
import threading
import unittest
import zipfile
from datetime import date, datetime, timezone
from pathlib import Path

from dashboard import create_app, export_pages, overview, progress, student_export
from dashboard.portflow_connection import State
from dashboard.skills import NAMES, SKILLS

START, END = date(2026, 9, 1), date(2027, 1, 31)
TODAY = date(2026, 12, 5)
NOW = datetime(2026, 12, 5, 13, 5, tzinfo=timezone.utc)
TOKEN = "geheim.token.waarde"
ROOT = "Anna van Appel - 1234567 - export 2026-12-05"
LEVELS = [{"id": 1, "label": "Startniveau"}, {"id": 2, "label": "1"}, {"id": 3, "label": "2"}, {"id": 4, "label": "3"}]
S3 = "https://portflow-euw1-production-storage.s3.eu-west-1.amazonaws.com/f/{}?X-Amz-Signature=abc"
GOALS = [{"id": i, "name": NAMES[code]} for i, code in enumerate(SKILLS, start=1)] + [
    {"id": 11, "name": "SW-RE Software Realiseren"}, {"id": 12, "name": "Oud doel"}]
GOAL_ID = {code: i for i, code in enumerate(SKILLS, start=1)}


def mention(evidence_id: int, label: str) -> str:
    return f'<span data-mention-type="evidence" data-id="{evidence_id}" data-label="{label}">@{label}</span>'


def fb(role, level, request_id, title, day, text="", reviewer=None):
    evaluation = {"level": level, "level_set": LEVELS, "review_request_id": request_id, "review_request_title": title,
                  "review_request_scored": True, "comment": text, "submitted_at": f"{day}T10:00:00Z"}
    if reviewer:
        evaluation["reviewer"] = {"name": reviewer}
    return {"type": "criterion_evaluation", "role": role, "evaluation": evaluation}


def request(rid, title, created, note="", open_=False):
    return {"id": rid, "title": title, "note": note, "created_at": f"{created}T09:00:00Z", "scored": True,
            "not_started_invitations_count": 1 if open_ else 0, "in_progress_invitations_count": 0,
            "submitted_invitations_count": 1 if open_ else 2, "denied_invitations_count": 0}


def review(review_id, rid, title, role, name, submitted, comment):
    return {"id": review_id, "role": role, "comment": comment, "created_at": f"{submitted}T10:00:00Z",
            "invitation": {"review_request_id": rid, "review_request_title": title, "status": "submitted",
                           "submitted_at": f"{submitted}T10:00:00Z"},
            "reviewer": {"name": name, "id": 1 if role == "self" else 2}}


def entry(evidence_id, name, created, goals, kind="file"):
    return {"evidence": {"id": evidence_id, "name": name, "latest_version_type": kind,
                         "created_at": f"{created}T09:00:00Z", "latest_version_created_at": f"{created}T09:00:00Z",
                         "goals": [{"id": GOAL_ID.get(g, 11), "name": NAMES.get(g, g)} for g in goals]}}


ASSESSMENT = "Zelfassessment semester 3"


class FakeApi:
    def __init__(self):
        self.calls = []
        items = {i: [] for i in range(1, 13)}
        items[GOAL_ID["PL"]] = [fb("self", 3, 500, "PL & BD 1ste evaluatie", "2026-10-03", "Mijn planning " + mention(900, "Planning")),
                                fb("assessor", 2, 500, "PL & BD 1ste evaluatie", "2026-10-10", "Goed begin.", "Ruben Smit")]
        items[GOAL_ID["BD"]] = [fb("self", 2, 500, "PL & BD 1ste evaluatie", "2026-10-03"),
                                fb("assessor", 2, 500, "PL & BD 1ste evaluatie", "2026-10-10", "Duidelijk.", "Ruben Smit"),
                                fb("assessor", 3, 503, "BD feedback ouderejaars", "2026-10-20", "Sterk.", "Kevin Brandsma")]
        items[GOAL_ID["OC"]].append(fb("self", 2, 502, "Oude evaluatie", "2026-05-01"))
        for code in SKILLS:   # the self-assessment: all ten skills, assessed after the end date
            chosen = 3 if code == "PL" else 2
            items[GOAL_ID[code]].append(fb("self", chosen, 501, ASSESSMENT, "2027-01-20",
                                           f"Toelichting {code} " + (mention(950, "Oud bewijs") if code == "OC" else "")))
            items[GOAL_ID[code]].append(fb("assessor", 2, 501, ASSESSMENT, "2027-02-03", f"Oordeel {code}", "Ruben Smit"))
        items[11] = [fb("self", 3, 501, ASSESSMENT, "2027-01-20", "Software gebouwd"),
                     fb("assessor", 3, 501, ASSESSMENT, "2027-02-03", "Akkoord", "Ruben Smit")]
        self.items = {(101, i): (200, v) for i, v in items.items()}
        self.request_list = [request(500, "PL & BD 1ste evaluatie", "2026-10-03", "<p>Graag feedback</p>"),
                         request(501, ASSESSMENT, "2027-01-20", "<p>Hierbij mijn zelfassessment.</p>"),
                         request(502, "Oude evaluatie", "2026-05-01"),
                         request(503, "BD feedback ouderejaars", "2026-10-15")]
        self.review_list = [review(1, 500, "PL & BD 1ste evaluatie", "self", "Anna van Appel", "2026-10-03", "<p>Mijn toelichting</p>"),
                        review(2, 500, "PL & BD 1ste evaluatie", "coach", "Ruben Smit", "2026-10-10", "<p>Ga zo door</p>"),
                        review(3, 501, ASSESSMENT, "self", "Anna van Appel", "2027-01-20",
                               "<p>Zit je boven de 80% aanwezigheid? Ja</p>"),
                        review(4, 501, ASSESSMENT, "coach", "Ruben Smit", "2027-02-03", "<p>Op Niveau</p><p>Goed gedaan.</p>")]
        self.collection_entries = [entry(900, "Planning", "2026-10-01", ["PL"]),
                                   entry(901, 'Verslag: deel 1/2?', "2026-11-01", ["PL", "BD"]),
                                   entry(902, "Reflectie", "2026-12-01", [], kind="free_text"),
                                   entry(950, "Oud bewijs", "2026-03-01", ["OC"]),
                                   entry(951, "Nog ouder", "2026-02-01", ["OC"]),
                                   entry(952, "Oud met feedback", "2026-02-01", ["SW-RE Software Realiseren"])]
        self.files = {900: [(7001, "planning.pdf", "application/pdf")],
                      901: [(7002, "verslag.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
                            (7003, "bijlage.pdf", "application/pdf")],
                      950: [(7004, "oud.pdf", "application/pdf")], 952: [], 951: []}
        self.comments = {901: [{"id": 60, "comment_type": "feedback_request", "text": "<p>Wat vind je ervan?</p>",
                                "created_at": "2026-11-02T10:00:00Z", "created_by": {"id": 1, "name": "Anna van Appel"},
                                "created_by_role": "student", "child_count": 1}],
                         952: [{"id": 61, "comment_type": "comment", "text": "<p>Netjes</p>", "created_at": "2026-10-05T10:00:00Z",
                                "created_by": {"id": 2, "name": "Ruben Smit"}, "created_by_role": "coach", "child_count": 0}]}
        self.children = {60: [{"id": 62, "comment_type": "comment", "text": "<p>Mooi verslag</p>",
                               "created_at": "2026-11-03T10:00:00Z", "created_by": {"id": 3, "name": "Femke Bos"},
                               "created_by_role": "coach"}]}
        self.broken = {7004}
        self.fail_goals = False

    def goals(self, token, portfolio_id):
        assert token == TOKEN
        return (500, None) if self.fail_goals else (200, GOALS)

    def feedback_items(self, token, portfolio_id, goal_id):
        return self.items.get((portfolio_id, goal_id), (404, None))

    def portfolio_requests(self, token, portfolio_id):
        return 200, self.request_list

    def reviews(self, token, portfolio_id):
        return 200, self.review_list

    def request_results(self, token, portfolio_id, rid):
        names = [NAMES[c] for c in SKILLS] + ["SW-RE Software Realiseren"] if rid == 501 else ["Plannen", "Boodschap delen"]
        return 200, {"id": rid, "criteria": [{"name": n, "type": "goal"} for n in names],
                     "reviewers": [{"reviewer": {"id": 2, "name": "Ruben Smit"}, "status": "submitted"}],
                     "requester": {"id": 1}}

    def collections(self, token, portfolio_id):
        return 200, [{"id": 1, "name": "Semester 3"}]

    def collection_evidence(self, token, portfolio_id, collection_id):
        return 200, self.collection_entries

    def evidence_comments(self, token, portfolio_id, evidence_id):
        return 200, self.comments.get(evidence_id, [])

    def comment_children(self, token, portfolio_id, comment_id):
        return 200, self.children.get(comment_id, [])

    def evidence_detail(self, token, portfolio_id, evidence_id):
        self.calls.append(("detail", evidence_id))
        if evidence_id == 902:
            files = [{"id": 7100, "free_text": {"free_text": "<p>Ik leerde " + mention(900, "Planning") + "</p>", "images": []}}]
        else:
            files = [{"id": fid, "file": {"file_name": name, "type": mime}} for fid, name, mime in self.files.get(evidence_id, [])]
        return 200, {"id": evidence_id, "name": "x", "description": "<p>Beschrijving</p>", "versions_count": 2,
                     "latest_version": {"files": files}}

    def preview_url(self, token, portfolio_id, file_id):
        self.calls.append(("preview", file_id))
        if file_id in self.broken:
            return 404, None
        return 200, {"download_url": S3.format(file_id)}


def fake_download(url, target, stop=None):
    data = f"inhoud van {url.split('?')[0]}".encode()
    target.write_bytes(data)
    return len(data), hashlib.sha256(data).hexdigest()


class FakeConnection:
    token = TOKEN
    user_name = "Ruben Smit"


class ExportCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        # Cleanups run last-in, first-out: the folder goes after the zip a test opened is closed
        # (Windows cannot remove a file that is still open).
        self.addCleanup(self.tmp.cleanup)
        self.db_path = str(Path(self.tmp.name) / "test.sqlite3")
        create_app(self.db_path)
        self.conn = sqlite3.connect(self.db_path)
        self.addCleanup(self.conn.close)
        self.conn.row_factory = sqlite3.Row
        overview.save_semester_period(self.conn, START.isoformat(), END.isoformat())
        with self.conn:
            self.conn.execute("INSERT INTO staff (id, name, first_name, last_name, is_coach) VALUES (1, 'Ruben Smit', 'Ruben', 'Smit', 1)")
            self.conn.execute("INSERT INTO students (id, name, student_number, semester, coach_id, portflow_user_id) "
                              "VALUES (1, 'Anna van Appel', '1234567', 3, 1, 1)")
            self.conn.execute("INSERT INTO student_portfolios (student_id, portfolio_id) VALUES (1, 101)")
            self.conn.execute("INSERT INTO excluded_assessors (name_key, name) VALUES ('kevin brandsma', 'Kevin Brandsma')")
            self.conn.execute("INSERT INTO settings (key, value) VALUES ('portflow_token', ?)", (TOKEN,))
        self.api = FakeApi()
        self.exports = student_export.Exports(self.db_path, FakeConnection(), api=self.api, spawn=lambda f: f(),
                                              now=lambda: NOW, download=fake_download)

    def run_export(self, start=START, end=END):
        message = self.exports.start(1, start, end, "semesterperiode", today=TODAY)
        self.assertIsNone(message)
        status = self.exports.status(1)
        self.assertEqual(status["state"], "done", status.get("message"))
        path, name = self.exports.file()
        self.zip = zipfile.ZipFile(path)
        self.addCleanup(self.zip.close)
        return name

    def read(self, name: str) -> str:
        return self.zip.read(f"{ROOT}/{name}").decode("utf-8")

    def names(self) -> list[str]:
        return [n[len(ROOT) + 1:] for n in self.zip.namelist()]


class TestZip(ExportCase):
    def test_name_and_one_folder(self):   # F5
        self.assertEqual(self.run_export(), ROOT + ".zip")
        self.assertTrue(all(n.startswith(ROOT + "/") for n in self.zip.namelist()))

    def test_structure(self):
        self.run_export()
        names = self.names()
        for expected in ["index.html", "gegevens.json", "inhoud.csv", "doelen/00 Niet gekoppeld aan een doel.html",
                         "doelen/01 OC Overzicht creëren.html", "doelen/05 PL Plannen.html", "doelen/10 RE Reflecteren.html",
                         "doelen/11 SW-RE Software Realiseren.html", "evaluaties/2026-10-03 PL & BD 1ste evaluatie.html",
                         "assessment/2027-01-20 Zelfassessment semester 3.html"]:
            self.assertIn(expected, names)
        self.assertNotIn("doelen/12 Oud doel.html", names)   # F7: nothing in the period
        self.assertFalse(any("Oude evaluatie" in n for n in names))
        self.assertFalse(any("Zelfassessment" in n for n in names if n.startswith("evaluaties/")))   # F16

    def test_period_of_evidence(self):   # F7
        self.run_export()
        pages = [n for n in self.names() if n.startswith("bewijsstukken/")]
        self.assertIn("bewijsstukken/2026-03-01 Oud bewijs.html", pages)          # mentioned in the self-assessment
        self.assertIn("bewijsstukken/2026-02-01 Oud met feedback.html", pages)    # feedback in the period
        self.assertNotIn("bewijsstukken/2026-02-01 Nog ouder.html", pages)
        self.assertIn("bewijsstukken/2026-11-01 Verslag- deel 1-2-.html", pages)  # forbidden characters

    def test_each_file_once_with_the_name_of_its_evidence(self):   # F23
        self.run_export()
        files = sorted(n for n in self.names() if n.startswith("bestanden/"))
        self.assertEqual(files, ["bestanden/2026-10-01 Planning.pdf",
                                 "bestanden/2026-11-01 Verslag- deel 1-2- - bijlage.pdf",
                                 "bestanden/2026-11-01 Verslag- deel 1-2- - verslag.docx"])
        self.assertEqual(sum(1 for c in self.api.calls if c == ("preview", 7001)), 1)

    def test_no_double_extension_when_the_title_has_one(self):   # F23, seen with real data
        self.api.collection_entries[0] = entry(900, "Planning.PDF", "2026-10-01", ["PL"])
        self.run_export()
        self.assertIn("bestanden/2026-10-01 Planning.pdf", self.names())
        self.assertIn("bewijsstukken/2026-10-01 Planning.PDF.html", self.names())

    def test_a_broken_download_is_tried_once_more_with_a_fresh_link(self):   # F6, F23
        failed = []

        def flaky(url, target, stop=None):
            if "7001" in url and not failed:
                failed.append(url)
                raise student_export.evidence_files.FileError("de download is mislukt (geen verbinding of afgebroken).", 503)
            return fake_download(url, target)
        self.exports.download = flaky
        self.run_export()
        self.assertIn("bestanden/2026-10-01 Planning.pdf", self.names())
        self.assertEqual(sum(1 for c in self.api.calls if c == ("preview", 7001)), 2)
        self.assertEqual(self.exports.status(1)["missing"][0]["evidence"], "Oud bewijs")

    def test_a_denied_assessment_says_so(self):   # F10, seen with real data
        for r in self.api.request_list:
            if r["id"] == 501:
                r["denied_invitations_count"] = 1
        self.api.review_list = [v for v in self.api.review_list if v["role"] != "coach"]
        self.run_export()
        for page in ("index.html", "assessment/2027-01-20 Zelfassessment semester 3.html"):
            self.assertIn("Het verzoek is geweigerd; er is geen beoordeling.", self.read(page))
            self.assertNotIn("Nog niet beoordeeld", self.read(page))

    def test_assessment_after_the_end_date_counts_along(self):   # F7, F19, F20
        self.run_export()
        page = self.read("assessment/2027-01-20 Zelfassessment semester 3.html")
        self.assertIn("Op Niveau", page)
        self.assertIn("Zit je boven de 80% aanwezigheid? Ja", page)
        self.assertIn("Hierbij mijn zelfassessment.", page)
        self.assertEqual(page.count("<tr>") - 1, 11)   # ten skills and one professional task
        self.assertIn("is-diff", page)                  # PL: 2 chosen, 1 given
        self.assertIn("SW-RE", page)
        index = self.read("index.html")
        self.assertIn("Op Niveau", index)
        self.assertIn("Zelfassessment semester 3", index)

    def test_goal_page(self):   # F14, F8
        self.run_export()
        page = self.read("doelen/06 BD Boodschap delen.html")
        self.assertIn("Kevin Brandsma", page)
        self.assertIn("telt niet mee: uitgesloten beoordelaar", page)
        self.assertIn("telt mee", page)
        self.assertIn("2026-11-01%20Verslag-%20deel%201-2-.html", page)
        pl = self.read("doelen/05 PL Plannen.html")
        self.assertIn("../evaluaties/2026-10-03%20PL%20%26%20BD%201ste%20evaluatie.html", pl)

    def test_mentions_become_links(self):   # F17
        self.run_export()
        page = self.read("evaluaties/2026-10-03 PL & BD 1ste evaluatie.html")
        self.assertIn('href="../bewijsstukken/2026-10-01%20Planning.html"', page)
        self.assertIn("Genoemd:", page)
        evidence = self.read("bewijsstukken/2026-10-01 Planning.html")
        self.assertIn("PL &amp; BD 1ste evaluatie", evidence)   # "genoemd in"

    def test_conversation_on_the_evidence_page(self):   # F22
        self.run_export()
        page = self.read("bewijsstukken/2026-11-01 Verslag- deel 1-2-.html")
        self.assertIn("Wat vind je ervan?", page)
        self.assertIn("Mooi verslag", page)
        self.assertIn("Femke Bos", page)
        self.assertIn("2 versies", page)

    def test_a_missing_file_does_not_stop_the_export(self):   # F6
        self.run_export()
        status = self.exports.status(1)
        self.assertEqual(status["missing"], [{"evidence": "Oud bewijs", "reason": "het bestand is niet (meer) te openen in Portflow."}])
        self.assertIn("Bestand kon niet worden opgehaald", self.read("bewijsstukken/2026-03-01 Oud bewijs.html"))
        self.assertIn("1 bestand kon niet worden opgehaald", self.read("index.html"))

    def test_contents_list(self):   # F26
        self.run_export()
        raw = self.zip.read(f"{ROOT}/inhoud.csv")
        self.assertTrue(raw.startswith("﻿".encode()))
        rows = list(csv.reader(io.StringIO(raw.decode("utf-8-sig")), delimiter=";"))
        self.assertEqual(rows[0], ["pad", "grootte in bytes", "sha256"])
        listed = {r[0]: (int(r[1]), r[2]) for r in rows[1:]}
        self.assertEqual(set(listed), set(self.names()) - {"inhoud.csv"})
        for name, (size, sha) in listed.items():
            data = self.zip.read(f"{ROOT}/{name}")
            self.assertEqual((len(data), hashlib.sha256(data).hexdigest()), (size, sha), name)

    def test_no_token_or_signed_links_in_the_zip(self):   # F27
        self.run_export()
        for name in self.zip.namelist():
            data = self.zip.read(name)
            for secret in (TOKEN.encode(), b"X-Amz-Signature", b"Bearer"):
                self.assertNotIn(secret, data, name)
        data = json.loads(self.read("gegevens.json"))
        self.assertEqual(data["student"]["name"], "Anna van Appel")
        self.assertIn(501, [r["id"] for r in data["verzoeken"]])

    def test_pages_need_nothing_from_outside(self):   # F28
        self.run_export()
        for name in self.names():
            if name.endswith(".html"):
                page = self.read(name)
                self.assertNotIn("<script", page)
                self.assertNotIn('src="http', page)
                self.assertNotIn("stylesheet", page)
                if name != "index.html":
                    self.assertIn('href="../index.html"', page)

    def test_own_data_stays_as_it_was(self):   # V9, F4
        self.run_export()
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM evaluations").fetchone()[0], 0)
        self.assertEqual(self.conn.execute("SELECT value FROM settings WHERE key = 'portflow_token'").fetchone()[0], TOKEN)
        folder = Path(self.db_path).parent
        self.assertEqual([p.name for p in folder.glob("export-tijdelijk-*") if not p.name.endswith(".zip")], [])
        self.zip.close()   # Windows cannot remove a file that is still open
        self.exports.discard()
        self.assertEqual(list(folder.glob("export-tijdelijk-*")), [])

    def test_toetsprogramma(self):   # F12
        self.run_export()
        index = self.read("index.html")
        self.assertIn("Toetsprogramma semester 3", index)
        self.assertIn("Berekend door het dashboard volgens het toetsprogramma.", index)


class TestStartAndStop(ExportCase):
    def test_needs_a_connection(self):   # F2
        self.exports.connection = type("C", (), {"token": None})()
        self.assertEqual(self.exports.start(1, START, END, "semesterperiode"), "Eerst verbinden met Portflow.")

    def test_needs_a_student_number(self):   # F5
        with self.conn:
            self.conn.execute("UPDATE students SET student_number = NULL")
        self.assertEqual(self.exports.start(1, START, END, "semesterperiode"), "Vul eerst het studentnummer in.")

    def test_an_error_in_the_evaluations_stops_it(self):   # F6
        self.api.fail_goals = True
        self.exports.start(1, START, END, "semesterperiode", today=TODAY)
        status = self.exports.status(1)
        self.assertEqual(status["state"], "failed")
        self.assertIn("evaluaties konden niet worden opgehaald", status["message"])
        self.assertIsNone(self.exports.file())
        self.assertEqual(list(Path(self.db_path).parent.glob("export-tijdelijk-*")), [])

    def test_stop_leaves_nothing(self):   # F3
        def stopping_download(url, target, stop=None):
            self.exports.stop()
            return fake_download(url, target)
        self.exports.download = stopping_download
        self.exports.start(1, START, END, "semesterperiode", today=TODAY)
        self.assertEqual(self.exports.status(1)["state"], "stopped")
        self.assertEqual(list(Path(self.db_path).parent.glob("export-tijdelijk-*")), [])

    def test_clean_up_at_start(self):   # F4
        leftover = Path(self.db_path).parent / "export-tijdelijk-oud.zip"
        leftover.write_bytes(b"x")
        student_export.clean_up(self.db_path)
        self.assertFalse(leftover.exists())

    def test_default_period_uses_the_own_start_date(self):   # F1
        with self.conn:
            self.conn.execute("UPDATE students SET start_date = '2026-10-01'")
        self.assertEqual(student_export.default_period(self.conn, 1, TODAY), (date(2026, 10, 1), END, "eigen periode"))

    def test_default_period_uses_the_own_end_date(self):   # spec 083, F6
        with self.conn:
            self.conn.execute("UPDATE students SET start_date = '2026-02-02', end_date = '2026-12-20'")
        self.assertEqual(student_export.default_period(self.conn, 1, TODAY),
                         (date(2026, 2, 2), date(2026, 12, 20), "eigen periode"))

    def test_default_period_ignores_an_empty_own_period(self):   # spec 083, F3, F6
        with self.conn:
            self.conn.execute("UPDATE students SET end_date = '2026-01-31'")
        start, end, source = student_export.default_period(self.conn, 1, TODAY)
        self.assertEqual(source, "semesterperiode")
        self.assertLess(start, end)


class TestRoutes(ExportCase):   # F1-F4 in the dashboard
    def setUp(self):
        super().setUp()
        self.app = create_app(self.db_path)
        self.app.extensions["exports"] = self.exports
        self.app.extensions["portflow"]._token = TOKEN
        self.app.extensions["portflow"].state = State.CONNECTED
        self.client = self.app.test_client()
        self.fetch = {"X-Requested-With": "fetch"}

    def test_panel_asks_for_a_missing_student_number(self):
        with self.conn:
            self.conn.execute("UPDATE students SET student_number = NULL")
        html = self.client.get("/studenten/1/exporteren", headers=self.fetch).get_data(as_text=True)
        self.assertIn('name="studentnummer"', html)
        self.assertIn('value="2026-09-01"', html)
        self.assertIn("Anna van Appel - studentnummer - export", html)
        html = self.client.post("/studenten/1/exporteren", headers=self.fetch,
                                data={"van": "2026-09-01", "tot": "2027-01-31", "studentnummer": "1234567"}).get_data(as_text=True)
        self.assertEqual(self.conn.execute("SELECT student_number FROM students").fetchone()[0], "1234567")
        self.assertIn("data-export-done", html)
        self.assertIn("Opnieuw downloaden", html)

    def test_download_and_discard(self):
        self.client.post("/studenten/1/exporteren", headers=self.fetch, data={"van": "2026-09-01", "tot": "2027-01-31"})
        status = self.client.get("/exporteren/status?student=1").get_json()
        self.assertEqual(status["state"], "done")
        response = self.client.get("/exporteren/download")
        self.assertEqual(response.status_code, 200)
        self.assertIn("attachment", response.headers["Content-Disposition"])
        self.assertTrue(zipfile.ZipFile(io.BytesIO(response.get_data())).namelist())
        response.close()
        self.client.post("/exporteren/opruimen")
        self.assertEqual(self.client.get("/exporteren/download").status_code, 404)

    def test_changed_period_is_named(self):   # F7
        self.client.post("/studenten/1/exporteren", headers=self.fetch, data={"van": "2026-10-01", "tot": "2027-01-31"})
        path, name = self.exports.file()
        with zipfile.ZipFile(path) as archive:   # the route uses today's date in the name
            self.assertIn("aangepast bij exporteren", archive.read(f"{name[:-4]}/index.html").decode())


class TestNames(unittest.TestCase):
    def test_forbidden_and_long(self):
        self.assertEqual(export_pages.clean('a/b:c*d?"e"<f>|g'), "a-b-c-d--e--f--g")
        self.assertEqual(len(export_pages.clean("x" * 100, 60)), 60)
        self.assertEqual(export_pages.clean("naam. "), "naam")

    def test_double_names(self):
        names = export_pages.Names()
        self.assertEqual([names.take("a", ".html"), names.take("A", ".html"), names.take("a", ".html")],
                         ["a.html", "A (2).html", "a (3).html"])

    def test_zip_name(self):
        self.assertEqual(export_pages.zip_name("Anna van Appel", "1234567", date(2026, 12, 5)),
                         "Anna van Appel - 1234567 - export 2026-12-05")


class TestRules(unittest.TestCase):   # progress.py: one place for the rules
    def test_requirement(self):
        self.assertEqual(progress.parse_requirement("4 op 2, 6 op 1", "Minimaal KPM op 1"), ([(2, 4), (1, 6)], 1))
        self.assertEqual(progress.parse_requirement("8 van 10 op 1", "Nvt"), ([(1, 8)], None))
        self.assertEqual(progress.parse_requirement("", ""), ([], None))

    def test_semester_check(self):
        def cell(code, levels):
            c = progress.Cell(code)
            c.evaluations = [progress.Evaluation(level, "2026-10-01", "Ruben Smit") for level in levels]
            return c
        cells = {code: cell(code, ["1", "1"]) for code in SKILLS}
        for code in ["OC", "KO", "KPM", "PL"]:
            cells[code] = cell(code, ["1", "2"])
        result = progress.semester_check(cells, "4 op 2, 6 op 1", "Minimaal KPM op 1")
        self.assertTrue(result["met"])
        cells["KPM"] = cell("KPM", ["2"])   # only one evaluation: KPM does not count
        result = progress.semester_check(cells, "4 op 2, 6 op 1", "Minimaal KPM op 1")
        self.assertFalse(result["met"])
        self.assertIsNone(progress.semester_check(cells, "", "BOKSA"))

    def test_reasons(self):
        row = {"kind": "assessed", "skill": "PL", "level": "1", "review_request_status": "scored",
               "assessor": "Kevin Brandsma", "date": "2026-10-01"}
        self.assertEqual(progress.not_counted_reason(row, {"kevin brandsma"}, START, END), "uitgesloten beoordelaar")
        self.assertEqual(progress.not_counted_reason(dict(row, level=None), set(), START, END), "zonder niveau")
        self.assertEqual(progress.not_counted_reason(dict(row, date="2027-03-01"), set(), START, END), "buiten de periode")
        self.assertEqual(progress.not_counted_reason(dict(row, skill="SW-RE"), set(), START, END), "geen vaardigheid")
        self.assertIsNone(progress.not_counted_reason(row, set(), START, END))


if __name__ == "__main__":
    unittest.main()
