"""Tests for spec 058: Notities. All names are invented."""

import re
import sqlite3
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from dashboard import create_app, db, notes, reset


class NotesCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "data" / "test.sqlite3"
        self.app = create_app(self.db_path)
        self.client = self.app.test_client()
        conn = db.connect(str(self.db_path))
        with conn:
            conn.execute("INSERT INTO squads (id, number, name, full_name, display_name) "
                         "VALUES (1, '02', 'Condor', '02 Condor', 'Condor (02)')")
            conn.execute("INSERT INTO squads (id, number, name, full_name) VALUES (2, '07', 'Reiger', '07 Reiger')")
            conn.execute("INSERT INTO settings (key, value) VALUES ('portflow_user_name', 'Coby Coach')")
            conn.execute("INSERT INTO staff (id, name, is_coach) VALUES (5, 'Coby Coach', 1)")
            conn.execute("INSERT INTO staff (id, name, is_coach) VALUES (6, 'Andere Coach', 1)")
            conn.execute("INSERT INTO squads (id, number, name, full_name) VALUES (3, '09', 'Valk', '09 Valk')")
            conn.execute("INSERT INTO students (id, name, squad_id, coach_id) VALUES (10, 'Fenna Verzonnen', 1, 5)")
            conn.execute("INSERT INTO students (id, name, squad_id, coach_id) VALUES (12, 'Sem Gefantaseerd', 3, 6)")
            conn.execute("INSERT INTO students (id, name, coach_id) VALUES (11, 'Bram Bedacht', 5)")   # intern, no project
        conn.close()

    def tearDown(self):
        self.tmp.cleanup()

    def conn(self):
        return db.connect(str(self.db_path))

    def page(self, **query):
        return self.client.get("/notities", query_string=query).get_data(as_text=True)

    def add(self, key, text, when=None):
        conn = self.conn()
        try:
            return notes.add(conn, key, text, now=when)
        finally:
            conn.close()

    # F1 ------------------------------------------------------------------------------------------
    def test_menu_item_after_evaluations_not_under_management(self):
        html = self.page()
        menu = html[html.index('aria-label="Hoofdmenu"'):html.index("</nav>")]
        main = menu[:menu.index("nav-group")]
        self.assertLess(main.index("Evaluaties"), main.index("Notities"))
        self.assertRegex(menu, r'class="nav-item is-active"\s+href="/notities"')

    # F2, F3 --------------------------------------------------------------------------------------
    def test_add_a_note_about_a_project(self):
        response = self.client.post("/notities", data={"tekst": "Standup: demo schuift op.", "over": "project-1"})
        self.assertEqual(response.status_code, 302)
        self.assertIn("over=project-1", response.headers["Location"])
        html = self.client.get(response.headers["Location"]).get_data(as_text=True)
        self.assertIn("Standup: demo schuift op.", html)
        today = datetime.now()
        self.assertIn(f"{today.day}-{today.month}-{today.year} ", html)
        self.assertIn('placeholder="Wat wil je onthouden? Markdown mag: **vet**, *cursief*, - opsomming."></textarea>', html)   # empty again
        self.assertIn('<option value="project-1" selected>', html)   # Over keeps the choice (F4)

    def test_choices_in_two_groups(self):
        html = self.page()
        self.assertIn('<optgroup label="Projecten">', html)
        self.assertIn('<option value="project-1">Condor (02)</option>', html)
        self.assertIn('<option value="student-11">Bram Bedacht</option>', html)

    # F11 -----------------------------------------------------------------------------------------
    def test_only_projects_and_students_i_coach(self):
        html = self.page()
        self.assertIn('value="project-1"', html)
        self.assertNotIn('value="project-2"', html)   # no students
        self.assertNotIn('value="project-3"', html)   # another coach
        self.assertIn('<option value="student-11">Bram Bedacht</option>', html)   # my intern without a project
        self.assertIn('value="student-10"', html)
        self.assertNotIn('<option value="student-12"', html)   # another coach's student
        self.assertNotIn("Die zijn er nog niet", html)
        # a chosen project of someone else stays readable
        self.add("project-3", "Valk-notitie")
        html = self.page(over="project-3")
        self.assertIn('<option value="project-3" selected>09 Valk</option>', html)
        self.assertIn("Valk-notitie", html)
        html = self.page(over="student-12")   # the same for a student
        self.assertIn('<option value="student-12" selected>', html)

    # F4: one choice ------------------------------------------------------------------------------
    def test_one_dropdown_and_the_list_alone(self):
        self.add("project-1", "Eerder over Condor")
        html = self.page(over="project-1")
        self.assertEqual(html.count("<select"), 1)
        self.assertNotIn("notes-read", html)
        part = self.client.get("/notities", query_string={"over": "project-1", "deel": "lijst"}).get_data(as_text=True)
        self.assertIn("Eerder over Condor", part)
        self.assertNotIn("<select", part)
        self.assertNotIn("<html", part)
        empty = self.client.get("/notities", query_string={"deel": "lijst"}).get_data(as_text=True)
        self.assertIn("Kies een project of student om de notities te lezen.", empty)

    def test_text_stays_without_javascript(self):   # Notities tonen: a GET with the typed text
        html = self.page(over="project-1", tekst="Half getypt")
        self.assertIn(">Half getypt</textarea>", html)

    def test_no_projects_without_a_known_user(self):
        conn = self.conn()
        with conn:
            conn.execute("DELETE FROM settings WHERE key = 'portflow_user_name'")
        conn.close()
        html = self.page()
        self.assertNotIn('value="project-1"', html)
        self.assertNotIn('<option value="student-10"', html)
        self.assertIn("Die zijn er nog niet", html)

    def test_text_and_subject_are_required(self):
        cases = [({"tekst": "", "over": "project-1"}, "Vul een tekst in."),
                 ({"tekst": "Iets", "over": ""}, "Kies bij Over een project of student."),
                 ({"tekst": " ", "over": "student-99"}, "Vul een tekst in en kies bij Over een project of student.")]
        for data, message in cases:
            response = self.client.post("/notities", data=data)
            self.assertEqual(response.status_code, 400)
            self.assertIn(message, response.get_data(as_text=True))
        html = self.client.post("/notities", data={"tekst": "Bewaar mij", "over": ""}).get_data(as_text=True)
        self.assertIn(">Bewaar mij</textarea>", html)   # the typed text stays
        conn = self.conn()
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM notes").fetchone()[0], 0)
        conn.close()

    def test_shown_date_and_time(self):
        self.add("student-11", "Gesprek", when=datetime(2026, 12, 4, 13, 5, tzinfo=timezone.utc))
        local = datetime(2026, 12, 4, 13, 5, tzinfo=timezone.utc).astimezone()
        self.assertIn(f"{local.day}-{local.month}-{local.year} {local:%H:%M}", self.page(over="student-11"))

    # F4, F5 --------------------------------------------------------------------------------------
    def test_read_only_the_chosen_subject_newest_first(self):
        self.add("project-1", "Eerste projectnotitie", when=datetime(2026, 12, 1, 9, tzinfo=timezone.utc))
        self.add("project-1", "Tweede projectnotitie", when=datetime(2026, 12, 3, 9, tzinfo=timezone.utc))
        self.add("student-10", "Over de student in Condor")
        html = self.page(over="project-1")
        listed = html[html.index("note-list"):]
        self.assertLess(listed.index("Tweede projectnotitie"), listed.index("Eerste projectnotitie"))
        self.assertNotIn("Over de student in Condor", html)   # vraag 3: not the notes of its students
        self.assertIn('<option value="project-1" selected>', html)

    def test_empty_states(self):
        self.assertIn("Kies een project of student om de notities te lezen.", self.page())
        self.assertIn("Nog geen notities over 07 Reiger.", self.page(over="project-2"))
        self.assertIn("Kies een project of student om de notities te lezen.", self.page(over="project-99"))

    # F6 ------------------------------------------------------------------------------------------
    def test_markdown_and_no_html(self):
        self.add("student-11", "- punt een\n- **vet** punt\n\nregel 1\nregel 2\n<script>alert(1)</script>")
        html = self.page(over="student-11")
        self.assertIn("<li>punt een</li>", html)
        self.assertIn("<strong>vet</strong>", html)
        self.assertIn("regel 1<br>", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script>alert(1)", html)

    # F7 ------------------------------------------------------------------------------------------
    def test_edit_keeps_date_and_subject_and_shows_changed(self):
        note_id = self.add("project-1", "Oud", when=datetime(2026, 12, 4, 12, tzinfo=timezone.utc))
        self.assertIn(">Oud</textarea>", self.page(over="project-1", bewerk=note_id))
        response = self.client.post(f"/notities/{note_id}/bewerken", data={"tekst": "Nieuw"})
        self.assertIn("over=project-1", response.headers["Location"])
        html = self.page(over="project-1")
        self.assertIn("Nieuw", html)
        self.assertNotIn(">Oud<", html)
        self.assertIn("aangepast op", html)
        conn = self.conn()
        row = conn.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
        conn.close()
        self.assertEqual((row["squad_id"], row["created_at"][:13]), (1, "2026-12-04T12"))

    def test_edit_without_text_is_refused(self):
        note_id = self.add("project-1", "Blijft")
        response = self.client.post(f"/notities/{note_id}/bewerken", data={"tekst": "  "})
        self.assertEqual(response.status_code, 400)
        self.assertIn("Vul een tekst in, of kies Verwijderen.", response.get_data(as_text=True))
        self.assertIn("Blijft", self.page(over="project-1"))
        self.assertEqual(self.client.post("/notities/999/bewerken", data={"tekst": "x"}).status_code, 404)

    # F8 ------------------------------------------------------------------------------------------
    def test_delete_after_confirmation(self):
        note_id = self.add("student-11", "Weg ermee")
        html = self.page(over="student-11", verwijder=note_id)
        self.assertIn("verwijderen?", html)
        self.assertIn(f'action="/notities/{note_id}/verwijderen"', html)
        self.assertIn("Weg ermee", self.page(over="student-11"))   # Annuleren: nothing happens
        response = self.client.post(f"/notities/{note_id}/verwijderen")
        self.assertIn("over=student-11", response.headers["Location"])
        self.assertIn("Nog geen notities over Bram Bedacht.", self.page(over="student-11"))

    # F9 ------------------------------------------------------------------------------------------
    def test_deleting_a_project_takes_its_notes(self):
        for text in ("a", "b", "c"):
            self.add("project-1", text)
        self.add("project-2", "blijft")
        html = self.client.get("/projecten", query_string={"verwijder": 1}).get_data(as_text=True)
        self.assertIn("Ook de 3 notities over dit project worden verwijderd.", html)
        self.client.post("/projecten/1/verwijderen")
        conn = self.conn()
        self.assertEqual([r[0] for r in conn.execute("SELECT text FROM notes")], ["blijft"])
        conn.close()

    def test_deleting_a_student_takes_its_notes(self):
        self.add("student-11", "over Bram")
        conn = self.conn()
        with conn:
            conn.execute("DELETE FROM students WHERE id = 11")
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM notes").fetchone()[0], 0)
        conn.close()

    def test_one_subject_only(self):
        conn = self.conn()
        with self.assertRaises(sqlite3.IntegrityError):
            with conn:
                conn.execute("INSERT INTO notes (student_id, squad_id, text, created_at) VALUES (10, 1, 'x', 'now')")
        with self.assertRaises(sqlite3.IntegrityError):
            with conn:
                conn.execute("INSERT INTO notes (text, created_at) VALUES ('x', 'now')")
        conn.close()

    def test_reset_counts_and_removes_notes(self):
        self.add("project-1", "x")
        conn = self.conn()
        self.assertIn(("notities", 1), reset.summary(conn))
        conn.close()
        reset._empty_database(str(self.db_path))
        conn = self.conn()
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM notes").fetchone()[0], 0)
        conn.close()

    def test_backup_keeps_notes(self):
        self.add("project-1", "in de kopie")
        copy = reset.backup(str(self.db_path))
        conn = sqlite3.connect(copy)
        self.assertEqual(conn.execute("SELECT text FROM notes").fetchone()[0], "in de kopie")
        conn.close()

    # F10 -----------------------------------------------------------------------------------------
    def test_hidden_names_also_in_choices_and_text(self):
        self.add("student-11", "Gesprek met Bram Bedacht over plannen.")
        self.client.post("/namen-verbergen", data={"aan": "1", "next": "/notities"})
        html = self.page(over="student-11")
        self.assertNotIn("Bram Bedacht", html)
        self.assertRegex(html, r"Gesprek met Student \d+ over plannen\.")


if __name__ == "__main__":
    unittest.main()
