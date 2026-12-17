"""Tests for the student overview pages (spec 001) and Coaches / Gildemeesters (specs 006, 007)."""

import re
import sqlite3
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path

from dashboard import create_app, db
from dashboard import staff
from dashboard import overview


class PagesTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "data" / "test.sqlite3"
        self.app = create_app(self.db_path)
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    @contextmanager
    def db(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def add_guilds(self):
        """A new dashboard has no guilds (spec 006, F13); add the Open-ICT ones with their roles (spec 018)."""
        self.client.post("/gildes/toevoegen/open-ict")

    def html(self, path, **query):
        return self.client.get(path, query_string=query).get_data(as_text=True)

    def load_demo(self):
        self.client.post("/instellingen/demodata/laden")
        db.set_setting(str(self.db_path), "semester_start", "2026-09-01")
        db.set_setting(str(self.db_path), "semester_end", "2027-01-31")

    @staticmethod
    def rows(html):
        return re.findall(r'class="student-row', html)


class TestStudentTable(PagesTestCase):
    def test_empty_state_without_students(self):  # F20
        html = self.html("/studenten")
        self.assertIn("Nog geen studenten", html)
        self.assertNotIn('id="students"', html)

    def test_columns_in_order_and_all_rows(self):  # F2, F4
        self.load_demo()
        html = self.html("/")
        self.assertEqual(len(self.rows(html)), 14)
        heads = re.findall(r'data-sort="([^"]+)"', html.split("</thead>")[0])
        self.assertEqual(heads[:11], ["name", "OC", "KO", "JKO", "KPM", "PL", "BD", "SW", "FO", "PH", "RE"])
        self.assertLess(heads.index("RE"), heads.index("guild"))   # F2, F3: Gilde is an extra column
        self.assertIn('cat-product" data-sort="KPM"', html)
        self.assertIn('cat-social" data-sort="SW"', html)
        self.assertIn('cat-personal" data-sort="RE"', html)

    def test_extra_columns_default_and_kept(self):  # F3
        self.load_demo()
        head = self.html("/").split("</thead>")[0]
        self.assertIn('data-sort="guild_master"', head)
        self.assertNotIn('data-sort="coach"', head)
        self.client.post("/studenten/kolommen", data={"kolom": ["guild_master", "coach"], "next": "/studenten"})
        fresh = create_app(self.db_path).test_client()  # as after a restart
        head = fresh.get("/").get_data(as_text=True).split("</thead>")[0]
        self.assertIn('data-sort="coach"', head)

    def test_guild_column_on_and_off(self):  # F3 (2026-12-02)
        self.load_demo()
        html = self.html("/")
        head = html.split("</thead>")[0]
        self.assertIn('data-sort="guild"', head)
        menu = html.split("Extra kolommen")[1]
        self.assertEqual(re.findall(r'name="kolom" value="([^"]+)"', menu)[0], "guild")   # first in the menu
        self.client.post("/studenten/kolommen", data={"kolom": ["guild_master"], "next": "/"})
        fresh = create_app(self.db_path).test_client()  # as after a restart
        html = fresh.get("/", query_string={"groep": "none"}).get_data(as_text=True)
        self.assertNotIn('data-sort="guild"', html.split("</thead>")[0])
        self.assertNotIn('class="col-profile"', html)
        self.assertRegex(html, r'data-search="[^"]* ux ')   # searching on a guild still works (F17)

    def test_guild_column_after_old_saved_choice(self):  # F3: a list saved before 2026-12-02
        self.load_demo()
        db.set_setting(str(self.db_path), "overview_visible_columns", '["coach"]')
        head = self.html("/").split("</thead>")[0]
        self.assertIn('data-sort="guild"', head)
        self.assertIn('data-sort="coach"', head)
        self.assertNotIn('data-sort="guild_master"', head)

    def test_cells_labels_and_markers(self):  # F5, F6, F10, F11, F12
        self.load_demo()
        html = self.html("/")
        self.assertIn('<span class="role-label">SM</span>', html)
        self.assertIn("Assessment ingeleverd", html)
        self.assertIn("portfolio niet gedeeld", html)
        self.assertNotIn("Product nog leeg", html)       # no signal labels (spec 001, F12 changed)
        self.assertNotIn("Coach nog leeg", html)
        self.assertNotIn("04 Horizon · Sem", html)            # no project in the subline (F2 changed)
        self.assertNotIn("Horizon · Sem 3", html)
        self.assertIn('level level-n2', html)
        self.assertIn('<b class="pending">?</b>', html)

    def test_groups_and_last_groups(self):  # F16
        self.load_demo()
        html = self.html("/")
        titles = re.findall(r'class="group-title">([^<]+)<', html)
        self.assertEqual(titles[-2:], ["Zonder project", "Nog in te delen"])

    def test_no_grouping(self):  # F16 "Niet groeperen"
        self.load_demo()
        for path in ("/", "/studenten"):
            html = self.html(path, groep="none")
            self.assertNotIn('class="group-header"', html)
            self.assertEqual(len(self.rows(html)), 14)
            self.assertIn('<option value="none" selected>Niet groeperen</option>', html)
            self.assertEqual(re.findall(r'<option value="([a-z0-9]+)"', html.split('name="groep"')[1])[0], "none")   # first in the list
        names = re.findall(r'data-sort-name="([^"]+)"', self.html("/studenten", groep="none"))
        self.assertEqual(names, sorted(names))

    def test_filters(self):  # F13, F14, F15
        self.load_demo()
        # Demo set: 8 students with a signal, 4 in semester 3; Marieke Ploeg coaches 8.
        self.assertEqual(len(self.rows(self.html("/studenten", aansporen="1"))), 8)
        self.assertEqual(len(self.rows(self.html("/studenten", semester="3"))), 4)
        db.set_setting(str(self.db_path), "portflow_user_name", "Marieke Ploeg")
        self.assertEqual(len(self.rows(self.html("/studenten", wie="coach"))), 8)
        self.assertEqual(len(self.rows(self.html("/studenten", wie="coach", semester="3"))), 4)
        self.assertEqual(len(self.rows(self.html("/studenten", wie="coach", semester="5", aansporen="1"))), 2)
        self.assertEqual(len(self.rows(self.html("/studenten", wie="gilde"))), 0)

    def test_overview_shows_full_table(self):  # F1 (changed): all students, no link
        self.load_demo()
        html = self.html("/")
        self.assertEqual(len(self.rows(html)), 14)
        self.assertIn("14 van 14 studenten", html)
        self.assertNotIn("Alle studenten bekijken", html)
        self.assertIn('class="level level-', html)

    def test_legend_colours_on_and_off(self):  # F23
        self.load_demo()
        html = self.html("/")
        self.assertEqual(len(re.findall(r'name="kleur" value="(n0|n1|n2|pending)" checked', html)), 4)
        self.assertNotIn("colour-off-", html)
        self.client.post("/studenten/kleuren", data={"kleur": ["n1", "n2", "pending"], "next": "/"})
        fresh = create_app(self.db_path).test_client()   # the choice is kept
        html = fresh.get("/").get_data(as_text=True)
        self.assertIn("colour-off-n0", html)
        self.assertNotIn('value="n0" checked', html)
        self.assertIn('value="n1" checked', html)

    def test_custom_value_percentage(self):  # F8
        self.load_demo()
        with self.db() as conn:
            column = conn.execute("SELECT id FROM custom_columns WHERE type = 'percentage'").fetchone()["id"]
            student = conn.execute("SELECT id FROM students WHERE name = 'Iris Bouma'").fetchone()["id"]
        self.client.post(f"/studenten/{student}/kolom/{column}", data={"waarde": "75", "next": "/studenten"})
        response = self.client.post(f"/studenten/{student}/kolom/{column}", data={"waarde": "120", "next": "/studenten"})
        self.assertIn("fout=", response.headers["Location"])
        with self.db() as conn:
            value = conn.execute("SELECT value FROM custom_values WHERE student_id = ? AND column_id = ?",
                                 (student, column)).fetchone()["value"]
        self.assertEqual(value, "75")

    def test_semester_period_setting(self):  # F22
        html = self.html("/instellingen")
        self.assertIn("Semesterperiode", html)
        self.assertIn("vooringevuld", html)
        response = self.client.post("/instellingen/semesterperiode", data={"start": "2027-02-01", "end": "2026-09-01"})
        self.assertIn("fout=", response.headers["Location"])
        self.client.post("/instellingen/semesterperiode", data={"start": "2026-02-01", "end": "2026-08-31"})
        self.assertIn('value="2026-02-01"', self.html("/instellingen"))


class TestStaffPages(PagesTestCase):
    def setUp(self):
        super().setUp()
        self.add_guilds()

    def test_menu_items(self):  # 006 F1, 007 F1
        html = self.html("/")
        # Under Beheer (spec 002, F17): ... Gildes, Gildemeesters, Coaches, Projecten.
        self.assertLess(html.index('href="/gildemeesters"'), html.index('href="/coaches"'))
        self.assertLess(html.index('href="/coaches"'), html.index('href="/projecten"'))
        self.assertIn("Nog geen gildemeesters", self.html("/gildemeesters"))

    def test_add_by_names_skips_duplicates_and_warns_for_unknown(self):  # 006 F6
        html = self.client.post("/gildemeesters/toevoegen/namen", data={"namen": "A. Gilde\na. gilde \n\n"}).get_data(as_text=True)
        self.assertIn("Nog geen evaluaties van deze naam gevonden", html)
        self.client.post("/gildemeesters/toevoegen/namen", data={"namen": "A. Gilde\na. gilde \n\n", "toch": "1"})
        with self.db() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM staff WHERE is_guild_master = 1").fetchone()[0], 1)

    def test_candidates_sorted_per_role(self):  # 006 F5, 007 F3
        with self.db() as conn:
            student = conn.execute("INSERT INTO students (name) VALUES ('Sem Bakker') RETURNING id").fetchone()[0]
            for skill in ["OC", "KO", "JKO", "KPM", "OC"]:
                conn.execute("INSERT INTO evaluations (student_id, skill, kind, level, date, assessor) "
                             "VALUES (?, ?, 'assessed', '1', '2026-10-01', 'A. Gilde')", (student, skill))
            for skill in ["PL", "BD", "SW", "FO", "PH", "RE", "PL"]:
                conn.execute("INSERT INTO evaluations (student_id, skill, kind, level, date, assessor) "
                             "VALUES (?, ?, 'assessed', '1', '2026-10-01', 'B. Coach')", (student, skill))
            self.assertEqual(staff.candidates(conn, "guild_master")[0]["name"], "A. Gilde")
            self.assertEqual(staff.candidates(conn, "coach")[0]["name"], "B. Coach")
        self.client.post("/gildemeesters/toevoegen/portflow", data={"naam": ["A. Gilde"]})
        self.assertIn("A. Gilde", self.html("/gildemeesters"))
        self.assertIn("Al gildemeester", self.html("/gildemeesters/toevoegen/portflow"))

    def test_one_person_two_roles(self):  # 006 F10, 007 F4
        with self.db() as conn:
            staff.add(conn, ["A. de Vries"], "coach")
            staff.add(conn, ["a. de vries"], "guild_master")
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM staff").fetchone()[0], 1)
        self.assertIn("Ook coach", self.html("/gildemeesters"))
        self.assertIn("Ook gildemeester", self.html("/coaches"))

    def test_remove_role_empties_field_and_keeps_other_role(self):  # 006 F8
        with self.db() as conn:
            staff.add(conn, ["A. de Vries"], "coach")
            staff.add(conn, ["A. de Vries"], "guild_master")
            person = conn.execute("SELECT id FROM staff").fetchone()["id"]
            student = conn.execute("INSERT INTO students (name, coach_id) VALUES ('Sem Bakker', ?) RETURNING id", (person,)).fetchone()[0]
            role = conn.execute("SELECT id FROM guilds WHERE code = 'FE'").fetchone()[0]
            conn.execute("INSERT INTO student_guilds (student_id, guild_id, guild_master_id) VALUES (?, ?, ?)", (student, role, person))
        self.assertIn("is bij 1 student ingevuld", self.html("/gildemeesters", verwijder=person))
        self.client.post(f"/gildemeesters/{person}/verwijderen")
        with self.db() as conn:
            student = conn.execute("SELECT s.coach_id, g.guild_master_id FROM students s JOIN student_guilds g ON g.student_id = s.id").fetchone()
            row = conn.execute("SELECT is_coach, is_guild_master FROM staff").fetchone()
        self.assertEqual((student["coach_id"], student["guild_master_id"]), (person, None))
        self.assertEqual((row["is_coach"], row["is_guild_master"]), (1, 0))

    def test_edit_name_and_guilds(self):  # 006 F7
        with self.db() as conn:
            staff.add(conn, ["A Gilde", "B. Ander"], "guild_master")
            person = conn.execute("SELECT id FROM staff WHERE name = 'A Gilde'").fetchone()["id"]
            frontend = conn.execute("SELECT id FROM guilds WHERE code = 'FE'").fetchone()["id"]
        html = self.client.post(f"/gildemeesters/{person}/bewerken",
                                data={"voornaam": "B.", "achternaam": "Ander"}).get_data(as_text=True)
        self.assertIn("staat al iemand", html)
        html = self.client.post(f"/gildemeesters/{person}/bewerken", data={"voornaam": " ", "achternaam": "X"}).get_data(as_text=True)
        self.assertIn("Vul een voornaam in.", html)
        self.client.post(f"/gildemeesters/{person}/bewerken",
                         data={"voornaam": "A.", "achternaam": " Gilde ", "gilde": [str(frontend)]})
        html = self.html("/gildemeesters")
        self.assertIn("A. Gilde", html)
        with self.db() as conn:
            row = conn.execute("SELECT name, first_name, last_name FROM staff WHERE id = ?", (person,)).fetchone()
        self.assertEqual(tuple(row), ("A. Gilde", "A.", "Gilde"))
        self.assertIn('class="guild-dot-item" title="Front-end gilde"', html)   # spec 048, F3

    def test_first_and_last_name_split_at_first_space(self):  # 006 F20
        with self.db() as conn:
            staff.add(conn, ["Rosa van Ree", "Balsam"], "guild_master")
            conn.execute("INSERT INTO staff (name, is_coach) VALUES ('Anna de Coach', 1)")   # e.g. the user
            rows = {r["name"]: (r["first_name"], r["last_name"]) for r in conn.execute("SELECT * FROM staff")}
        self.assertEqual(rows, {"Rosa van Ree": ("Rosa", "van Ree"), "Balsam": ("Balsam", ""),
                                "Anna de Coach": ("Anna", "de Coach")})

    def test_existing_names_are_split_by_migration(self):  # 006 F20
        old = Path(self.tmp.name) / "old.sqlite3"
        conn = sqlite3.connect(old)
        conn.execute("CREATE TABLE staff (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, is_coach INTEGER NOT NULL DEFAULT 0, "
                     "is_guild_master INTEGER NOT NULL DEFAULT 0, is_demo INTEGER NOT NULL DEFAULT 0)")
        conn.execute("INSERT INTO staff (name, is_guild_master) VALUES ('Robert van Seeters', 1)")
        conn.commit()
        conn.close()
        create_app(old)
        conn = sqlite3.connect(old)
        try:
            self.assertEqual(conn.execute("SELECT first_name, last_name FROM staff").fetchone(), ("Robert", "van Seeters"))
        finally:
            conn.close()

    def test_tables_show_first_names_that_may_wrap(self):  # 006 F21
        with self.db() as conn:
            staff.add(conn, ["Roland Middelweerd", "Laura Rademaker"], "guild_master")
            staff.add(conn, ["Marieke Ploeg"], "coach")
            ids = {r["name"]: r["id"] for r in conn.execute("SELECT id, name FROM staff")}
            student = conn.execute("INSERT INTO students (name, semester, coach_id) VALUES ('Sem Bakker', 3, ?) RETURNING id",
                                   (ids["Marieke Ploeg"],)).fetchone()["id"]
            for code, person in (("CS", "Roland Middelweerd"), ("UX", "Laura Rademaker")):
                role = conn.execute("SELECT id FROM guilds WHERE code = ?", (code,)).fetchone()["id"]
                conn.execute("INSERT INTO student_guilds (student_id, guild_id, guild_master_id) VALUES (?, ?, ?)",
                             (student, role, ids[person]))
        html = self.html("/")
        self.assertIn(">Gildemeester</button>", html)   # the column title (spec 006, F21)
        self.assertIn('<td class="col-extra col-names"><span class="name">Roland</span>, <span class="name">Laura</span></td>', html)
        self.client.post("/studenten/kolommen", data={"kolom": ["guild_master_full", "coach"], "next": "/"})
        html = self.html("/")
        self.assertIn('<span class="name">Roland Middelweerd</span>, <span class="name">Laura Rademaker</span>', html)
        self.assertIn('<span class="name">Marieke</span>', html)

    def test_open_ict_guild_masters_preset(self):  # 006 F11
        preset = staff.read_preset()
        self.assertEqual(len(preset), 16)
        self.assertIn(("Peter", "Snoek", "FE"), preset)
        self.assertIn(("Rosa", "van Ree", "AI"), preset)   # F22
        self.assertIn("<h2>Open-ICT-gildemeesters toevoegen</h2>", self.html("/gildemeesters/toevoegen"))
        self.assertNotIn("Open-ICT-gildemeesters", self.html("/coaches/toevoegen"))
        with self.db() as conn:
            staff.add(conn, ["Peter Snoek"], "coach")
        response = self.client.post("/gildemeesters/toevoegen/open-ict")
        self.assertIn("toegevoegd=16", response.headers["Location"])
        self.client.post("/gildemeesters/toevoegen/open-ict")  # twice: no duplicates
        with self.db() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM staff WHERE is_guild_master = 1").fetchone()[0], 16)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM staff_guilds").fetchone()[0], 16)
            # F11 with guilds: the missing Open-ICT guilds were added first (all 9 codes occur).
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM guilds").fetchone()[0], 9)
            rosa = conn.execute("SELECT first_name, last_name FROM staff WHERE name = 'Rosa van Ree'").fetchone()
            self.assertEqual(tuple(rosa), ("Rosa", "van Ree"))
            peter = conn.execute("SELECT s.is_coach, g.code FROM staff s JOIN staff_guilds sg ON sg.staff_id = s.id "
                                 "JOIN guilds g ON g.id = sg.guild_id WHERE s.name = 'Peter Snoek'").fetchone()
        self.assertEqual((peter["is_coach"], peter["code"]), (1, "FE"))

    def test_preset_skips_unknown_guild_code(self):  # 006 F11
        with self.db() as conn:
            staff.add_guild_masters_with_guilds(conn, [("A.", "Gilde", "XX")])
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM staff_guilds").fetchone()[0], 0)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM staff WHERE is_guild_master = 1").fetchone()[0], 1)

    def test_user_added_as_coach_only_once(self):  # 007 F2a
        path = str(self.db_path)
        db.add_user_as_coach(path, "Anna van der Berg")
        with self.db() as conn:
            row = conn.execute("SELECT id, is_coach, is_guild_master FROM staff").fetchone()
        self.assertEqual((row["is_coach"], row["is_guild_master"]), (1, 0))
        self.client.post(f"/coaches/{row['id']}/verwijderen")
        db.add_user_as_coach(path, "Anna van der Berg")
        with self.db() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM staff").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()


class TestGuilds(PagesTestCase):  # spec 006, F12-F19; spec 018

    def test_menu_and_empty_start(self):  # F12, F13
        html = self.html("/gildes")
        self.assertLess(html.index('href="/gildes"'), html.index('href="/gildemeesters"'))
        self.assertLess(html.index('href="/gildes"'), html.index('href="/kolommen"'))
        self.assertIn("Nog geen gildes.", html)

    def test_open_ict_guilds_twice(self):  # F14
        self.assertIn("toegevoegd=9", self.client.post("/gildes/toevoegen/open-ict").headers["Location"])
        self.assertIn("toegevoegd=0", self.client.post("/gildes/toevoegen/open-ict").headers["Location"])
        html = self.html("/gildes")
        self.assertIn("Front-end gilde", html)
        self.assertIn("Front-end developer", html)

    def test_validation(self):  # F15, spec 018 F2
        for code in ("F", "FRON", "F1"):
            html = self.client.post("/gildes/nieuw", data={"code": code, "naam": "X", "beroepsrol": "Y"}).get_data(as_text=True)
            self.assertIn("2 of 3 letters", html)
        html = self.client.post("/gildes/nieuw", data={"code": "FE", "naam": "Front-end gilde", "beroepsrol": " "}).get_data(as_text=True)
        self.assertIn("Vul een beroepsrol in.", html)
        self.assertIn('value="Front-end gilde"', html)   # the form is kept
        self.client.post("/gildes/nieuw", data={"code": "fe", "naam": "Front-end gilde", "beroepsrol": "Front-end developer",
                                                "beschrijving": "Bouwt interfaces", "kleur": "#123456"})
        html = self.client.post("/gildes/nieuw", data={"code": "FE", "naam": "Ander", "beroepsrol": "X"}).get_data(as_text=True)
        self.assertIn("al een gilde met de code FE", html)
        with self.db() as conn:
            row = conn.execute("SELECT code, role_name, description, color FROM guilds").fetchone()
        self.assertEqual(tuple(row), ("FE", "Front-end developer", "Bouwt interfaces", "#123456"))
        html = self.html("/gildes")
        self.assertIn("Front-end developer", html)
        self.assertIn('title="Bouwt interfaces"', html)

    def test_edit_and_delete(self):  # F16, spec 018 F5
        self.client.post("/gildes/toevoegen/open-ict")
        with self.db() as conn:
            staff.add(conn, ["A. Gilde", "B. Gilde"], "guild_master")
            fe = conn.execute("SELECT id FROM guilds WHERE code = 'FE'").fetchone()["id"]
            ux = conn.execute("SELECT id FROM guilds WHERE code = 'UX'").fetchone()["id"]
            for person in conn.execute("SELECT id FROM staff").fetchall():
                conn.execute("INSERT INTO staff_guilds (staff_id, guild_id) VALUES (?, ?)", (person["id"], fe))
            for name in ("Sem Bakker", "Noor Peters", "Lars Koster"):
                sid = conn.execute("INSERT INTO students (name, semester) VALUES (?, 3) RETURNING id", (name,)).fetchone()[0]
                conn.execute("INSERT INTO student_guilds (student_id, guild_id) VALUES (?, ?)", (sid, fe))
            other = conn.execute("INSERT INTO students (name, semester) VALUES ('Iris Bouma', 3) RETURNING id").fetchone()["id"]
            conn.execute("INSERT INTO student_guilds (student_id, guild_id) VALUES (?, ?), (?, ?)", (other, ux, other, fe))
        self.client.post(f"/gildes/{fe}/bewerken", data={"code": "FE", "naam": "Gilde front-end",
                                                         "beroepsrol": "Frontend developer", "kleur": "#909DB9"})
        self.assertIn("Gilde front-end", self.html("/gildemeesters"))
        self.assertIn("Frontend developer", self.html("/gildes"))
        self.assertIn("4 studenten", self.html("/gildes"))
        confirm = self.html("/gildes", verwijder=fe)
        self.assertIn("Bij 4 studenten verdwijnt dit gilde; 3 van hen hebben geen ander gilde", confirm)
        self.assertIn("Het gilde heeft 2 gildemeesters", confirm)
        self.client.post(f"/gildes/{fe}/verwijderen")
        with self.db() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM staff WHERE is_guild_master = 1").fetchone()[0], 2)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM staff_guilds").fetchone()[0], 0)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM student_guilds").fetchone()[0], 1)   # Iris keeps UX
        titles = re.findall(r'class="group-title">([^<]+)<', self.html("/studenten"))
        self.assertIn("Nog in te delen", titles)

    def test_guild_master_chooses_from_guilds(self):  # F18
        self.client.post("/gildes/toevoegen/open-ict")
        with self.db() as conn:
            staff.add(conn, ["A. Gilde"], "guild_master")
            person = conn.execute("SELECT id FROM staff").fetchone()["id"]
        html = self.html(f"/gildemeesters/{person}/bewerken")
        self.assertIn("FE · Front-end gilde", html)

    def test_group_by_guild(self):  # F19
        self.load_demo()
        titles = re.findall(r'class="group-title">([^<]+)<', self.html("/studenten", groep="guild"))
        self.assertIn("FE", titles)                    # spec 016: grouped on the codes of the student's guilds
        self.assertEqual(titles[-1], "Nog in te delen")
        html = self.html("/studenten", groep="guild")
        self.assertIn('class="group-title">FE<', html)
        self.assertIn("Front-end gilde", html)
        # Julia Meijer has CI and CS: she is in both groups
        self.assertEqual(html.count('data-sort-name="julia meijer"'), 2)

    def test_old_guild_links_lapse_on_migration(self):
        with self.db() as conn:
            conn.execute("DROP TABLE staff_guilds")
            conn.execute("CREATE TABLE staff_guilds (staff_id INTEGER, role_id INTEGER)")
            conn.execute("INSERT INTO staff_guilds VALUES (1, 1)")
        create_app(self.db_path)
        with self.db() as conn:
            columns = {r["name"] for r in conn.execute("PRAGMA table_info(staff_guilds)")}
            self.assertEqual(columns, {"staff_id", "guild_id"})
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM staff_guilds").fetchone()[0], 0)


class TestNoRolePages(PagesTestCase):  # spec 018, F1
    def test_role_pages_are_gone(self):
        response = self.client.get("/beroepsrollen")
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers["Location"].endswith("/gildes"))
        for path in ("/beroepsrollen/toevoegen", "/beroepsrollen/nieuw"):
            self.assertEqual(self.client.get(path).status_code, 404, path)
        self.assertNotIn("Beroepsrollen", self.html("/gildes"))

    def test_guild_without_any_role_list(self):  # F2
        html = self.html("/gildes/nieuw")
        self.assertNotIn("Voeg eerst beroepsrollen toe", html)
        self.assertIn('name="beroepsrol"', html)
        self.client.post("/gildes/nieuw", data={"code": "fe", "naam": "Front-end gilde", "beroepsrol": "Front-end developer"})
        self.assertIn("Front-end developer", self.html("/gildes"))

    def test_filter_on_guild(self):  # F7
        self.load_demo()
        html = self.html("/studenten")
        self.assertIn('<select name="gilde">', html)
        self.assertIn("Alle gildes", html)
        self.assertNotIn("Alle beroepsrollen", html)


class TestSemesters(PagesTestCase):  # spec 009
    def add_student(self, name, semester):
        with self.db() as conn:
            conn.execute("INSERT INTO students (name, semester) VALUES (?, ?)", (name, semester))

    def semester_id(self, number):
        with self.db() as conn:
            return conn.execute("SELECT id FROM semesters WHERE number = ?", (number,)).fetchone()["id"]

    def test_empty_page(self):  # F1, F4
        html = self.html("/semesters")
        self.assertIn("Nog geen semesters.", html)
        self.assertIn("+ Semester toevoegen", html)

    def test_open_ict_semesters_twice_and_fields(self):  # F5, F6
        self.assertIn("toegevoegd=8", self.client.post("/semesters/toevoegen/open-ict").headers["Location"])
        self.assertIn("toegevoegd=0", self.client.post("/semesters/toevoegen/open-ict").headers["Location"])
        with self.db() as conn:
            three = dict(conn.execute("SELECT * FROM semesters WHERE number = 3").fetchone())
            six = conn.execute("SELECT osiris_code FROM semesters WHERE number = 6").fetchone()[0]
            eight = dict(conn.execute("SELECT * FROM semesters WHERE number = 8").fetchone())
        self.assertEqual((three["osiris_code"], three["min_level"], three["kpm_level"], three["mastery"]),
                         ("TICT-OV2SE3-26", "4 op 2, 6 op 1", "Minimaal KPM op 1", "Probleemgericht"))
        self.assertEqual(six, "TICT-OV3SE6-26")
        self.assertEqual((eight["min_level"], eight["kpm_level"]), ("", "BOKSA"))

    def test_cards_summary_and_phase(self):  # F2, F3, F9
        self.client.post("/semesters/toevoegen/open-ict")
        for name, semester in (("Sem Bakker", 3), ("Noor Peters", 3), ("Lars Koster", 4), ("Iris Bouma", 5)):
            self.add_student(name, semester)
        html = self.html("/semesters")
        self.assertIn("<strong>8</strong> semesters, waarvan <strong>3</strong> actief", html)   # spec 027
        self.assertIn("<strong>4</strong> studenten", html)
        card7 = html.split("Semester 7</h2>")[0].rsplit('class="eyebrow">', 1)[1]
        self.assertTrue(card7.startswith("Hoofdfase"))
        card8 = html.split("Semester 8</h2>")[0].rsplit('class="eyebrow">', 1)[1]
        self.assertTrue(card8.startswith("Afstudeerfase"))

    def test_validation(self):  # F7
        for number in ("0", "9", "drie", ""):
            html = self.client.post("/semesters/nieuw", data={"number": number}).get_data(as_text=True)
            self.assertIn("1 tot en met 8", html)
        self.client.post("/semesters/nieuw", data={"number": "3", "osiris_code": "TICT-OV2SE3-26"})
        html = self.client.post("/semesters/nieuw", data={"number": "3"}).get_data(as_text=True)
        self.assertIn("Semester 3 bestaat al", html)

    def test_edit_moves_students(self):  # F8
        self.client.post("/semesters/nieuw", data={"number": "6"})
        self.add_student("Sem Bakker", 6)
        self.client.post(f"/semesters/{self.semester_id(6)}/bewerken",
                         data={"number": "7", "min_level": "5 op 3, 5 op 2"})
        with self.db() as conn:
            self.assertEqual(conn.execute("SELECT semester FROM students").fetchone()[0], 7)
        self.assertIn("5 op 3, 5 op 2", self.html("/semesters"))

    def test_delete_moves_students_to_unassigned(self):  # F10
        self.client.post("/semesters/toevoegen/open-ict")
        for name in ("Sem Bakker", "Noor Peters", "Lars Koster", "Iris Bouma"):
            self.add_student(name, 3)
        three = self.semester_id(3)
        self.assertIn("zitten 4 studenten", self.html("/semesters", verwijder=three))
        self.client.post(f"/semesters/{three}/verwijderen")
        with self.db() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM students WHERE semester IS NULL").fetchone()[0], 4)
            self.assertIsNone(conn.execute("SELECT 1 FROM semesters WHERE number = 3").fetchone())


class TestStudentList(PagesTestCase):  # spec 010
    def test_columns_and_values_without_progress(self):  # F1, F4
        self.load_demo()
        html = self.html("/studenten")
        self.assertIn('<h1 class="crumb-title">Studenten</h1>', html)   # spec 002, F8: no intro any more
        heads = re.findall(r'<button type="button">([^<]+)</button></th>', html.split("</thead>")[0])
        self.assertEqual(heads, ["Student", "Semester", "Project", "Tribe", "Invulling", "Rol", "Gilde",   # Tribe: spec 072
                                 "Coach", "Coach (volledig)", "Gildemeester",
                                 "Gildemeester (volledig)", "Portflow", "Aanwezigheid", "Notitie"])   # spec 024: custom columns
        self.assertNotIn('class="level level-', html)
        self.assertNotIn("Product nog leeg</span>", html.split("</thead>")[1])
        row = re.search(r'data-sort-name="lieke jansen">(.*?)</tr>', html, re.S).group(1)
        # Spec 022: most cells are lists now; the chosen option is the value.
        cells = [", ".join(re.findall(r"<option [^>]*selected>([^<]*)</option>", c)) or re.sub(r"<[^>]+>", "", c).strip()
                 for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
        self.assertTrue(cells.pop(2).startswith("–"))   # spec 072: no tribe
        self.assertEqual(cells, ["Sem 3", "Stichting Verzonnen Zorg - Horizon (04)", "Open projecten", "SM", "FE",
                                 "Marieke", "Marieke Ploeg", "Joost", "Joost Hendriks", "Niet gekoppeld",
                                 "%", ""])   # spec 024: the custom columns (the values are in the input fields)
        self.assertIn('title="scrum master" selected>SM<', row)
        julia = re.search(r'data-sort-name="julia meijer">(.*?)</tr>', html, re.S).group(1)
        self.assertRegex(julia, r'guild-dot"[^>]*></span>CI</span><span class="guild-dot-item"[^>]*>'
                                r'<span class="guild-dot"[^>]*></span>CS<')   # spec 016: all guild codes; spec 048, F3

    def test_gear_menu_hides_columns_and_keeps_choice(self):  # F5
        self.load_demo()
        html = self.html("/studenten")
        self.assertIn('aria-label="Kolommen kiezen"', html)
        self.assertEqual(len(re.findall(r'name="kolom" value="(\w+)" checked', html)), 9)   # with Tribe, spec 072
        # Spec 006, F21: the full-name columns are off by default.
        self.assertIn("hide-col-coachfull hide-col-guildmasterfull", html)
        self.assertNotIn("hide-col-track", html)
        keep = ["semester", "project", "squadrole", "guild", "coach", "guildmaster"]   # not track and portflow
        self.client.post("/studenten/lijstkolommen", data={"kolom": keep, "next": "/studenten"})
        html = create_app(self.db_path).test_client().get("/studenten").get_data(as_text=True)   # after a restart
        self.assertIn("hide-col-track", html)
        self.assertIn("hide-col-portflow", html)
        self.assertNotIn('value="track" checked', html)
        self.assertIn('value="coach" checked', html)
        self.assertIn("hide-col-guildmasterfull", html)
        keep.append("guildmasterfull")
        self.client.post("/studenten/lijstkolommen", data={"kolom": keep, "next": "/studenten"})
        self.assertNotIn("hide-col-guildmasterfull", self.html("/studenten"))

    def test_list_choice_saved_before_full_name_columns(self):  # spec 006, F21
        self.load_demo()
        from dashboard import db as db_module
        db_module.set_setting(str(self.db_path), "list_hidden_columns", '["track"]')
        html = self.html("/studenten")
        self.assertIn("hide-col-track", html)
        self.assertIn("hide-col-coachfull", html)

    def test_portflow_column(self):  # F1
        with self.db() as conn:
            conn.execute("INSERT INTO students (name, portflow_user_id) VALUES ('Sem Bakker', 11)")
            conn.execute("INSERT INTO students (name, portflow_user_id, has_access) VALUES ('Noor Peters', 12, 0)")
        html = self.html("/studenten")
        self.assertIn("Gekoppeld</td>", html)
        self.assertIn("Portfolio niet gedeeld", html)

    def test_filters_shared_with_overview(self):  # F2
        self.load_demo()
        db.set_setting(str(self.db_path), "portflow_user_name", "Marieke Ploeg")
        self.assertEqual(len(self.rows(self.html("/studenten", wie="coach", semester="3"))), 4)
        self.assertIn("4 van 14 studenten", self.html("/studenten", wie="coach", semester="3"))
        self.assertIn('id="table-search"', self.html("/studenten"))

    def test_empty_state(self):  # F3
        self.assertIn("Nog geen studenten", self.html("/studenten"))


class TestStudentEdit(PagesTestCase):  # spec 011
    def setUp(self):
        super().setUp()
        self.load_demo()
        with self.db() as conn:
            self.iris = conn.execute("SELECT id FROM students WHERE name = 'Iris Bouma'").fetchone()["id"]
            self.fe = conn.execute("SELECT id FROM guilds WHERE code = 'FE'").fetchone()["id"]
            self.ux = conn.execute("SELECT id FROM guilds WHERE code = 'UX'").fetchone()["id"]
            self.coach = conn.execute("SELECT id FROM staff WHERE name = 'Marieke Ploeg'").fetchone()["id"]

    def test_name_links_to_edit_page_keeping_filters(self):  # F1
        html = self.html("/studenten", semester="3")
        self.assertIn("/bewerken?terug=/studenten?semester%3D3", html)
        page = self.html(f"/studenten/{self.iris}/bewerken")
        self.assertIn("Student bewerken", page)
        self.assertIn('value="Iris Bouma"', page)

    def test_prefilled_values(self):  # F2, F3
        with self.db() as conn:
            lieke = conn.execute("SELECT id FROM students WHERE name = 'Lieke Jansen'").fetchone()["id"]
        page = self.html(f"/studenten/{lieke}/bewerken")
        self.assertRegex(page, r'<option value="3" selected>Semester 3')
        self.assertRegex(page, r'<option value="\d+" selected>SM · scrum master')
        self.assertRegex(page, rf'<option value="{self.coach}" selected>Marieke Ploeg')
        self.assertIn("Niet gekoppeld", page)

    def test_save_moves_student_out_of_unassigned(self):  # F4
        gm = self.coach   # any guild master; Marieke is a coach, so make her a guild master too
        with self.db() as conn:
            conn.execute("UPDATE staff SET is_guild_master = 1 WHERE id = ?", (gm,))
        data = {"name": "Iris Bouma", "semester": "3", "coach_id": str(self.coach),
                "guild": [str(self.fe), str(self.ux), ""], "guild_master": [str(gm), "", ""],
                "terug": "/studenten?semester=3"}
        response = self.client.post(f"/studenten/{self.iris}/bewerken", data=data)
        self.assertTrue(response.headers["Location"].startswith("/studenten?semester=3&melding="))
        with self.db() as conn:
            row = conn.execute("SELECT semester, coach_id FROM students WHERE id = ?", (self.iris,)).fetchone()
            guilds = sorted(tuple(r) for r in conn.execute(
                "SELECT guild_id, guild_master_id FROM student_guilds WHERE student_id = ?", (self.iris,)))
        self.assertEqual(tuple(row), (3, self.coach))
        self.assertEqual(guilds, sorted([(self.fe, gm), (self.ux, None)]))   # spec 016: each guild its own guild master
        html = self.html("/studenten", melding="Gegevens van Iris Bouma opgeslagen.")
        self.assertIn("Gegevens van Iris Bouma opgeslagen.", html)
        unassigned = html.split('class="group-title">Nog in te delen<')
        self.assertTrue(len(unassigned) == 1 or "Iris Bouma" not in unassigned[1])

    def test_validation_keeps_form(self):  # F5
        html = self.client.post(f"/studenten/{self.iris}/bewerken",
                                data={"name": " ", "student_number": "123456"}).get_data(as_text=True)
        self.assertIn("Vul een naam in.", html)
        self.assertIn('value="123456"', html)
        html = self.client.post(f"/studenten/{self.iris}/bewerken",
                                data={"name": "Iris Bouma", "semester": "9"}).get_data(as_text=True)
        self.assertIn("Kies een semester uit de lijst.", html)

    def test_unsafe_back_path_is_ignored(self):
        response = self.client.post(f"/studenten/{self.iris}/bewerken",
                                    data={"name": "Iris Bouma", "terug": "https://example.com/"})
        self.assertTrue(response.headers["Location"].startswith("/studenten?melding="))

    def test_hide_instead_of_remove(self):  # F6 (changed 2026-11-19)
        with self.db() as conn:
            sem = conn.execute("SELECT id FROM students WHERE name = 'Sem Bakker'").fetchone()["id"]
            before = conn.execute("SELECT COUNT(*) FROM evaluations WHERE student_id = ?", (sem,)).fetchone()[0]
        self.assertIn("Sem Bakker verbergen?", self.html(f"/studenten/{sem}/bewerken", bevestig="verbergen"))
        response = self.client.post(f"/studenten/{sem}/verbergen-bevestigd", data={"terug": "/studenten"})
        self.assertIn("is+verborgen", response.headers["Location"])
        with self.db() as conn:
            self.assertEqual(conn.execute("SELECT is_hidden FROM students WHERE id = ?", (sem,)).fetchone()[0], 1)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM evaluations WHERE student_id = ?", (sem,)).fetchone()[0], before)
        page = self.html(f"/studenten/{sem}/bewerken")
        self.assertIn("Weer tonen", page)
        self.assertNotIn("Student verbergen", page)
        self.client.post(f"/studenten/{sem}/verbergen-bevestigd", data={"terug": "/studenten", "tonen": "1"})
        with self.db() as conn:
            self.assertEqual(conn.execute("SELECT is_hidden FROM students WHERE id = ?", (sem,)).fetchone()[0], 0)

    def test_filter_hidden_students_only_on_studenten(self):  # spec 019, F6
        with self.db() as conn:
            conn.execute("UPDATE students SET is_hidden = 1 WHERE name = 'Sem Bakker'")
        html = self.html("/studenten", f="1", wie="verborgen")
        self.assertIn('value="verborgen" selected', html)
        self.assertIn("Sem Bakker", html)
        self.assertNotIn("Iris Bouma", html)
        overview = self.html("/", f="1", wie="verborgen")
        self.assertNotIn('value="verborgen"', overview)   # not a choice on Overzicht: back to the standard
        self.assertIn('value="zichtbaar" selected', overview)


class TestProjects(PagesTestCase):  # spec 012
    def project_id(self, number):
        with self.db() as conn:
            return conn.execute("SELECT id FROM squads WHERE number = ?", (number,)).fetchone()["id"]

    def test_empty_page_and_without_project_bar(self):  # F1, F4
        with self.db() as conn:
            conn.execute("INSERT INTO students (name) VALUES ('Sem Bakker')")
        html = self.html("/projecten")
        self.assertIn("Nog geen projecten.", html)
        self.assertIn("+ Project toevoegen", html)
        self.assertIn("Zonder project", html)
        self.assertIn("1 student</strong>", html)

    def test_open_ict_projects_twice(self):  # F5
        self.assertIn("toegevoegd=19", self.client.post("/projecten/nieuw/open-ict").headers["Location"])
        self.assertIn("toegevoegd=0", self.client.post("/projecten/nieuw/open-ict").headers["Location"])
        with self.db() as conn:
            numbers = [r[0] for r in conn.execute("SELECT number FROM squads ORDER BY number")]
            two = dict(conn.execute("SELECT * FROM squads WHERE number = '02'").fetchone())
        self.assertNotIn("09", numbers)
        self.assertEqual((numbers[0], numbers[-1], len(numbers)), ("01", "20", 19))
        self.assertEqual((two["name"], two["client"], two["full_name"]),
                         ("Gamified Learning", "Condor Arnhem OT", "02 Gamified Learning"))

    def test_cards_and_summary(self):  # F2, F3
        self.client.post("/projecten/nieuw/open-ict")
        with self.db() as conn:
            for name in ("Sem Bakker", "Noor Peters"):
                conn.execute("INSERT INTO students (name, squad_id) VALUES (?, ?)", (name, self.project_id("02")))
            conn.execute("INSERT INTO students (name) VALUES ('Lars Koster')")
        html = self.html("/projecten")
        self.assertIn("<strong>1</strong> actief project", html)
        self.assertIn("<strong>2</strong> studenten", html)
        self.assertIn("<strong>1</strong> zonder project", html)
        self.assertIn(">GL</span>", html)
        self.assertIn(">BE</span>", html)  # one word: "Beheerteam"
        # F3 (2026-11-10): only the initials and the display name; no colour, project name or client.
        self.assertIn('<span class="code-block project-block">GL</span>\n      <h2>Condor - Gamified learning (02)</h2>', html)
        self.assertNotIn("02 Gamified Learning", html)
        self.assertNotIn("Condor Arnhem OT", html)
        self.assertNotIn("style=\"background", html.split('class="staff-cards"')[1])
        self.assertIn("Project toevoegen", html)

    def test_validation_and_number_padding(self):  # F5, F7
        for number in ("123", "a1"):
            html = self.client.post("/projecten/handmatig", data={"nummer": number, "naam": "X"}).get_data(as_text=True)
            self.assertIn("1 of 2 cijfers", html)
        self.assertIn("Vul een naam in.", self.client.post("/projecten/handmatig", data={"naam": " "}).get_data(as_text=True))
        self.client.post("/projecten/handmatig", data={"nummer": "2", "naam": "Gamified Learning"})
        html = self.client.post("/projecten/handmatig", data={"nummer": "02", "naam": "Ander"}).get_data(as_text=True)
        self.assertIn("al een project met nummer 02", html)
        self.client.post("/projecten/handmatig", data={"naam": "Stage"})  # no number is fine
        with self.db() as conn:
            rows = [tuple(r) for r in conn.execute("SELECT number, full_name FROM squads ORDER BY id")]
        self.assertEqual(rows[0], ("02", "02 Gamified Learning"))
        self.assertNotIn('name="kleur"', self.html("/projecten/handmatig"))   # no colour any more
        self.assertEqual(rows[1][:2], (None, "Stage"))

    def test_edit_shows_everywhere(self):  # F8
        self.load_demo()
        self.client.post("/projecten/handmatig", data={"nummer": "02", "naam": "Gamified Learning"})
        with self.db() as conn:
            conn.execute("UPDATE students SET squad_id = ? WHERE name = 'Iris Bouma'", (self.project_id("02"),))
        self.client.post(f"/projecten/{self.project_id('02')}/bewerken",
                         data={"nummer": "02", "naam": "Gamified Learning 2", "opdrachtgever": "Condor",
                               "weergavenaam": "Condor (spel)"})
        with self.db() as conn:
            self.assertEqual(conn.execute("SELECT full_name FROM squads WHERE number = '02'").fetchone()[0],
                             "02 Gamified Learning 2")
        for path in ("/projecten", "/", "/studenten"):   # F12: the display name in the overviews
            self.assertIn("Condor (spel)", self.html(path), path)
        self.assertNotIn("02 Gamified Learning 2", self.html("/studenten"))

    def test_edit_page_and_filters_show_display_name_and_track_labels(self):  # F12; docs/gegevensmodel.md#student
        self.load_demo()
        with self.db() as conn:
            lieke = conn.execute("SELECT id FROM students WHERE name = 'Lieke Jansen'").fetchone()["id"]
        page = self.html(f"/studenten/{lieke}/bewerken")
        self.assertRegex(page, r'selected>Stichting Verzonnen Zorg - Horizon \(04\)</option>')
        self.assertRegex(page, r'<option value="\d+" selected>Open Projecten \(jaar 2\)</option>')
        self.assertIn(">Afstuderen (semester 8)</option>", page)
        with self.db() as conn:   # spec 024: the filter value is the item id
            stage = conn.execute("SELECT id FROM choice_items WHERE code = 'Stage'").fetchone()[0]
        overview = self.html("/studenten", invulling=str(stage))
        self.assertIn(f'<option value="{stage}" selected>Stage (semester 5, 6 of 7)</option>', overview)
        self.assertIn(">Minor (semester 6)</option>", overview)

    def test_display_name_defaults(self):  # F10, F11
        self.client.post("/projecten/nieuw/open-ict")
        with self.db() as conn:
            self.assertEqual(conn.execute("SELECT display_name FROM squads WHERE number = '02'").fetchone()[0],
                             "Condor - Gamified learning (02)")
        self.client.post("/projecten/handmatig", data={"nummer": "21", "naam": "Spel", "opdrachtgever": "Acme"})
        self.client.post("/projecten/handmatig", data={"naam": "Stage"})
        with self.db() as conn:
            rows = dict(conn.execute("SELECT name, display_name FROM squads WHERE name IN ('Spel', 'Stage')").fetchall())
        self.assertEqual(rows, {"Spel": "Acme - Spel (21)", "Stage": "Stage"})
        self.assertIn("Weergavenaam", self.html("/projecten/handmatig"))

    def test_display_name_filled_for_existing_projects(self):  # F11
        with self.db() as conn:
            conn.execute("DROP TABLE squads")
            conn.execute("CREATE TABLE squads (id INTEGER PRIMARY KEY, number TEXT, name TEXT NOT NULL, client TEXT NOT NULL "
                         "DEFAULT '', full_name TEXT NOT NULL, color TEXT NOT NULL DEFAULT '#909DB9', is_demo INTEGER NOT NULL DEFAULT 0)")
            conn.execute("INSERT INTO squads (number, name, client, full_name) VALUES ('02', 'Gamified Learning', 'Condor Arnhem OT', "
                         "'02 Gamified Learning'), ('21', 'Spel', 'Acme', '21 Spel')")
        create_app(self.db_path)
        with self.db() as conn:
            rows = [r[0] for r in conn.execute("SELECT display_name FROM squads ORDER BY number")]
        self.assertEqual(rows, ["Condor - Gamified learning (02)", "Acme - Spel (21)"])
        with self.db() as conn:   # spec 012: the colour column is gone
            self.assertNotIn("color", {r["name"] for r in conn.execute("PRAGMA table_info(squads)")})

    def test_delete_moves_students_without_project(self):  # F9
        self.client.post("/projecten/nieuw/open-ict")
        two = self.project_id("02")
        with self.db() as conn:
            for name in ("Sem Bakker", "Noor Peters", "Lars Koster"):
                conn.execute("INSERT INTO students (name, squad_id) VALUES (?, ?)", (name, two))
        self.assertIn("zitten 3 studenten", self.html("/projecten", verwijder=two))
        self.client.post(f"/projecten/{two}/verwijderen")
        with self.db() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM students WHERE squad_id IS NULL").fetchone()[0], 3)
        self.assertIn("3 studenten</strong>", self.html("/projecten"))

    def test_migration_takes_number_from_full_name(self):
        with self.db() as conn:
            conn.execute("DROP TABLE squads")
            conn.execute("CREATE TABLE squads (id INTEGER PRIMARY KEY, name TEXT NOT NULL, full_name TEXT NOT NULL, "
                         "color TEXT NOT NULL DEFAULT '#909DB9', is_demo INTEGER NOT NULL DEFAULT 0)")
            conn.execute("INSERT INTO squads (name, full_name) VALUES ('Horizon', '04 Horizon'), ('Stage', 'Stage')")
        create_app(self.db_path)
        with self.db() as conn:
            rows = [tuple(r) for r in conn.execute("SELECT number, name, client FROM squads ORDER BY id")]
        self.assertEqual(rows, [("04", "Horizon", ""), (None, "Stage", "")])


class TestGroupingUnassigned(unittest.TestCase):
    """Spec 001, F16 (2026-12-02): a student in "Nog in te delen" goes to the group he has a value
    for. Invented names."""

    @staticmethod
    def row(name, semester=None, guilds=(), squad=None, track=None, stage=False, custom=None):
        number, squad_name = squad if squad else (None, None)
        return {
            "name": name, "semester": semester, "unassigned": semester is None or not guilds,
            "guilds": [{"code": g, "guild_name": g, "guild_color": None} for g in guilds],
            "squad_id": int(number) + 1 if squad else None, "squad_name": squad_name,
            "squad": f"{squad_name} ({number})" if squad else None,
            "squad_sort": f"{number} {squad_name}" if squad else "",
            "track": track, "track_position": 1, "stage_without_project": stage, "custom": custom or {},
        }

    def titles(self, rows, grouping, items=None):
        return {g["title"]: [r["name"] for r in g["rows"]] for g in overview.group_rows(rows, grouping, items)}

    def test_each_grouping(self):
        tess = self.row("Tess Verhoef", semester=3, squad=("00", "(Gestopt)"), track="OP", custom={7: "1"})
        noor = self.row("Noor Jansen", guilds=["FE"])
        items = {"1": {"id": 1, "code": "A", "description": "", "position": 1}}
        self.assertEqual(self.titles([tess], "squad"), {"(Gestopt) (00)": ["Tess Verhoef"]})
        self.assertEqual(self.titles([tess], "semester"), {"Semester 3": ["Tess Verhoef"]})
        self.assertEqual(self.titles([tess], "guild"), {"Nog in te delen": ["Tess Verhoef"]})
        self.assertEqual(self.titles([tess], "track"), {"OP": ["Tess Verhoef"]})
        self.assertEqual(self.titles([tess], "kolom7", items), {"A": ["Tess Verhoef"]})
        self.assertEqual(self.titles([noor], "guild"), {"FE": ["Noor Jansen"]})
        for grouping in ("squad", "semester", "track", "kolom7"):
            self.assertEqual(self.titles([noor], grouping, items), {"Nog in te delen": ["Noor Jansen"]})

    def test_stage_and_assigned_students(self):
        stage = self.row("Daan Smit", track="Stage", stage=True)
        lone = self.row("Femke Visser")
        assigned = self.row("Ruben de Wit", semester=4, guilds=["BE"])
        groups = self.titles([stage, lone, assigned], "squad")
        self.assertEqual(groups, {"(Stage)": ["Daan Smit"], "Zonder project": ["Ruben de Wit"],
                                  "Nog in te delen": ["Femke Visser"]})
        self.assertEqual(list(groups), ["(Stage)", "Zonder project", "Nog in te delen"])
        self.assertEqual(self.titles([assigned], "track"), {"Zonder invulling": ["Ruben de Wit"]})

    def test_bracketed_projects_come_after_the_others(self):
        rows = [self.row("A", 3, ["FE"], squad=("00", "(Gestopt)")), self.row("B", 3, ["FE"], squad=("02", "Condor")),
                self.row("C", 3, ["FE"], squad=("01", "Life Sciences")), self.row("D", 3, ["FE"], track="Stage", stage=True),
                self.row("E", 3, ["FE"])]
        self.assertEqual(list(self.titles(rows, "squad")),
                         ["Life Sciences (01)", "Condor (02)", "(Gestopt) (00)", "(Stage)", "Zonder project"])
        self.assertTrue(overview.is_bracketed(" (Gestopt) "))
        self.assertFalse(overview.is_bracketed("Condor (02)"))
