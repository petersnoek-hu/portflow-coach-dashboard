"""Tests for spec 071: Aanwezigheid. All names are invented."""

import json
import re
import unittest
from datetime import date, datetime
from unittest import mock

from dashboard import attendance, db, hide_names, overview
from tests.test_tribe import USER, TribeCase

FETCH = {"X-Requested-With": "fetch"}
TODAY = date(2026, 12, 10)   # a Thursday


class AttendanceCase(TribeCase):
    """Tribe David/Peter: Lotte (1), Sem (2), Noor (3) and Daan (4, stopped). The user coaches Lotte
    and Daan; Sem is in the guild of the user."""

    def setUp(self):
        super().setUp()
        self.at("08:30")
        self.sql("INSERT INTO squads (id, name, full_name) VALUES (51, 'Alfa', 'Alfa'), (52, 'Beta', 'Beta'), (53, '(Gestopt)', '(Gestopt)')")
        self.sql("INSERT INTO students (id, name, semester) VALUES (3, 'Noor Vermeer', 3), (4, 'Daan Smit', 3), (5, 'Iris Kok', 4)")
        self.tribe = self.add_tribe("David/Peter")
        self.sql("UPDATE students SET tribe_id = ? WHERE id < 5", (self.tribe,))
        self.sql("UPDATE students SET coach_id = 1 WHERE id IN (1, 4)")
        self.sql("UPDATE students SET squad_id = CASE id WHEN 1 THEN 51 WHEN 2 THEN 52 WHEN 3 THEN 51 WHEN 4 THEN 53 END")
        self.guild = 7
        self.sql("INSERT INTO guilds (id, code, name) VALUES (?, 'FE', 'Front-end gilde')", (self.guild,))
        self.sql("UPDATE staff SET is_guild_master = 1 WHERE id = 1")
        self.sql("INSERT INTO staff_guilds (staff_id, guild_id) VALUES (1, ?)", (self.guild,))
        self.sql("INSERT INTO student_guilds (student_id, guild_id, guild_master_id) VALUES (2, ?, 1)", (self.guild,))
        db.set_setting(self.db_path, overview.S_SEMESTER_START, "2026-09-01")
        db.set_setting(self.db_path, overview.S_SEMESTER_END, "2027-01-29")

    def at(self, clock, day="2026-12-10"):
        if getattr(self, "clock", None):
            self.clock.stop()
        self.clock = mock.patch.object(attendance, "now", return_value=datetime.fromisoformat(f"{day}T{clock}"))
        self.clock.start()

    def tearDown(self):
        self.clock.stop()
        super().tearDown()

    def new(self, group=None, **fields):
        form = {"groep": group or f"tribe-{self.tribe}", "naam": "Tribe David/Peter", "datum": "2026-12-10",
                "begin": "09:00", "eind": "12:00", **fields}
        response = self.client.post("/aanwezigheid/nieuw", data=form)
        self.assertEqual(response.status_code, 302, response.get_data(as_text=True)[-3000:])
        return int(response.headers["Location"].rsplit("/", 1)[1])

    def in_meeting(self, meeting):
        return [r[0] for r in self.sql("SELECT student_id FROM attendance WHERE meeting_id = ? ORDER BY student_id", (meeting,))]

    def change(self, meeting, student, **fields):
        return self.client.post(f"/aanwezigheid/{meeting}/student/{student}", data=fields, headers=FETCH)

    def page(self, group=None, **query):
        return self.html("/aanwezigheid", groep=group or f"tribe-{self.tribe}", **query)

    def row(self, html, name):
        """The row of a student: (kinds and texts of the boxes, the totals, at school)."""
        row = next(r for r in re.findall(r'<tr class="att-row">.*?</tr>', html, re.S) if f">{name}</th>" in r)
        cells = [(kind, text) for kind, text in re.findall(r'class="att-cell st-(\w+)"[^>]*><i>(.*?)</i>', row)]
        totals = [re.sub(r"<.*?>", " ", t).split() for t in re.findall(r'<td class="att-num.*?>(.*?)</td>', row, re.S)]
        return cells, totals, re.search(r'<td class="att-pct">(.*?)</td>', row).group(1)

    def groups(self):
        conn = db.connect(self.db_path)
        try:
            return attendance.groups(conn, USER)
        finally:
            conn.close()


class TestMenuAndSetting(AttendanceCase):
    def test_menu(self):   # F1
        self.assertRegex(self.html("/aanwezigheid"), r'href="/aanwezigheid"[^>]*aria-current="page"')
        self.assertIn('href="/aanwezigheid"', self.html("/"))

    def test_off_and_on_again(self):   # F2
        meeting = self.new()
        times = {"morning_start": "09:00", "morning_end": "12:00", "afternoon_start": "13:30", "afternoon_end": "16:30"}
        self.client.post("/instellingen/aanwezigheid", data=times)
        self.assertNotIn('href="/aanwezigheid"', self.html("/"))
        self.assertIn("Aanwezigheid staat uit", self.html("/aanwezigheid"))
        self.assertEqual(self.change(meeting, 1, status="present").status_code, 404)
        self.assertIn("Uit · 1 bijeenkomst bewaard", self.html("/instellingen"))
        self.client.post("/instellingen/aanwezigheid", data=dict(times, aan="1"))
        self.assertIn('href="/aanwezigheid"', self.html("/"))
        self.assertIn("Tribe David/Peter", self.page())

    def test_standard_times(self):   # F2a
        meeting = self.new()
        form = {"aan": "1", "morning_start": "09:30", "morning_end": "12:30", "afternoon_start": "13:30", "afternoon_end": "16:30"}
        self.client.post("/instellingen/aanwezigheid", data=form)
        html = self.html("/aanwezigheid/nieuw")
        self.assertIn('name="begin" value="09:30"', html)
        self.assertIn('name="eind" value="12:30"', html)
        self.assertEqual(self.sql("SELECT start_time, end_time FROM meetings WHERE id = ?", (meeting,)), [("09:00", "12:00")])
        self.at("12:00")
        self.assertIn('name="begin" value="13:30"', self.html("/aanwezigheid/nieuw"))

    def test_wrong_times_are_not_saved(self):   # F2a
        form = {"morning_start": "12:00", "morning_end": "09:00", "afternoon_start": "13:30", "afternoon_end": "16:30"}
        response = self.client.post("/instellingen/aanwezigheid", data=form, follow_redirects=True)
        self.assertIn("Bij Ochtend ligt de eindtijd niet na de begintijd.", response.get_data(as_text=True))
        self.assertIn('href="/aanwezigheid"', self.html("/"))   # still on


class TestGroups(AttendanceCase):
    def test_groups_and_names(self):   # F3, F9a, F16
        found = {g["key"]: g for g in self.groups()}
        self.assertEqual(found["coach"]["ids"], [1])   # Daan stopped
        self.assertEqual(found["gilde"]["ids"], [2])
        self.assertEqual(found[f"gilde-{self.guild}"]["ids"], [2])
        self.assertCountEqual(found[f"tribe-{self.tribe}"]["ids"], [1, 2, 3])
        self.assertCountEqual(found["project-51"]["ids"], [1, 3])
        self.assertEqual([k for k, g in found.items() if g["project"]], ["project-51"])   # not (Gestopt)
        self.assertEqual({k: g["name"] for k, g in found.items()},
                         {"coach": "Tribe David/Peter", "gilde": "Bijeenkomst", f"tribe-{self.tribe}": "Tribe David/Peter",
                          f"gilde-{self.guild}": "Gilde Front-end", "iedereen": "Bijeenkomst", "project-51": "Bijeenkomst"})

    def test_first_visit_shows_the_tribe(self):
        self.assertRegex(self.html("/aanwezigheid"), rf'<option value="tribe-{self.tribe}" selected>')

    def test_grouped_by_project(self):   # F3a
        self.new()
        self.new(f"gilde-{self.guild}", naam="Gilde Front-end")
        self.assertRegex(self.page(), r'(?s)class="att-block".*?Alfa.*?Beta')
        guild = f"gilde-{self.guild}"
        self.assertNotIn('class="att-block"', self.page(guild))
        self.assertIn('class="att-block"', self.page(guild, f="1", voor=guild, project="1"))
        self.assertIn('class="att-block"', self.page(guild))   # remembered
        self.assertIn('class="att-block"', self.page())

    def test_which_meetings(self):   # F3b
        self.new()
        self.new("project-51", naam="Sprintreview", datum="2026-12-09")
        tribe = f"tribe-{self.tribe}"
        own = self.page()
        self.assertIn('<option value="Tribe David/Peter" selected>', own)
        self.assertIn('<option value="Sprintreview">', own)
        self.assertEqual(len(self.row(own, "Lotte Bakker")[0]), 1)
        everything = self.page(f="1", voor=tribe, naam="")
        self.assertEqual(len(self.row(everything, "Lotte Bakker")[0]), 2)
        self.assertEqual(len(self.row(everything, "Sem de Wit")[0]), 1)   # was not in the other one
        self.assertEqual(len(self.row(self.page("coach"), "Lotte Bakker")[0]), 2)

    def test_changing_group_resets_the_meeting_filter(self):   # F3b
        self.new()
        self.new(f"gilde-{self.guild}", naam="Gilde Front-end")
        html = self.page(f"gilde-{self.guild}", f="1", voor=f"tribe-{self.tribe}", naam="Tribe David/Peter", project="1")
        self.assertIn('<option value="Gilde Front-end" selected>', html)
        self.assertNotIn('class="att-block"', html)   # the tick belonged to the tribe

    def test_everyone_shows_only_who_took_part(self):   # F3
        self.new("hand", studenten="5", naam="Gesprek")
        html = self.page("iedereen")
        self.assertIn(">Iris Kok</th>", html)
        self.assertNotIn(">Lotte Bakker</th>", html)


class TestOverview(AttendanceCase):
    def test_late_box_and_totals(self):   # F4, F5
        first, second = self.new(datum="2026-12-03"), self.new()
        for meeting, minutes in ((first, 10), (second, 25)):
            self.change(meeting, 1, status="late")
            self.change(meeting, 1, minuten=minutes)
        cells, totals, at_school = self.row(self.page(), "Lotte Bakker")
        self.assertEqual(cells, [("late", "10"), ("late", "25")])
        self.assertEqual(totals, [["0"], ["2", "35m"], ["0"], ["0"], ["0"], ["0"], ["0"]])
        self.assertEqual(at_school, "100%")

    def test_at_school(self):   # F5a
        records = [{"status": s, "minutes_late": None} for s in
                   ["present"] * 6 + ["late"] + ["online"] + ["study"] * 2 + [None] * 3]
        tally = attendance.tally(records)
        self.assertEqual((tally["percentage"], tally["filled"], tally["empty"]), (88, 10, 3))
        self.assertIsNone(attendance.tally([{"status": "study", "minutes_late": None}])["percentage"])
        self.new()
        self.assertEqual(self.row(self.page(), "Lotte Bakker")[2], "–")

    def test_headings(self):   # F4a
        self.new(datum="2026-11-04")
        tribe = f"tribe-{self.tribe}"
        self.assertRegex(self.page(), r'att-month">nov</span>\s*<span>04</span>')
        week = self.page(f="1", voor=tribe, koppen="week")
        self.assertRegex(week, r'title="Week 45">45</span>')
        self.assertIn("<span>wo</span>", week)
        self.assertIn("woensdag 4 november 2026", week)
        self.assertIn("att-by-week", self.page())   # remembered
        self.assertIn("<span>4-nov</span>", self.page(f="1", voor=tribe, koppen="upright"))
        self.assertIn("<span>04</span>", self.page(f="1", voor=tribe, koppen="day"))

    def test_box_tells_and_links(self):   # F6
        meeting = self.new()
        self.change(meeting, 1, status="study")
        self.change(meeting, 1, toelichting="Conferentie")
        html = self.page()
        self.assertIn(f'href="/aanwezigheid/{meeting}#student-1"', html)
        self.assertIn("Lotte Bakker\ndo 10 dec, Tribe David/Peter 09:00\nStudieactiviteit\nConferentie", html)

    def test_today_until_the_end(self):   # F7
        meeting = self.new()
        self.assertIn("Begint straks", self.page())
        self.change(meeting, 1, status="present")
        self.at("11:59")
        html = self.page("gilde")   # whatever group is chosen
        self.assertIn("1 van 3 ingevuld, 2 nog niet", html)
        self.assertIn("Verder invullen", html)
        self.at("12:00")
        self.assertNotIn("att-today-row", self.page())
        self.assertEqual(len(self.row(self.page(), "Lotte Bakker")[0]), 1)

    def test_planned(self):   # F9d
        meeting = self.new(datum="2026-12-17")
        html = self.page()
        self.assertIn('class="card att-planned"', html)
        self.assertNotIn('class="att-row"', html)
        self.change(meeting, 1, status="excused")
        html = self.page()
        self.assertEqual(self.row(html, "Lotte Bakker")[0], [("excused", "F")])
        self.assertEqual(self.row(html, "Sem de Wit")[0], [("planned", "")])
        self.assertEqual(self.row(html, "Lotte Bakker")[2], "–")   # not yet in the totals

    def test_other_semester(self):
        self.new(datum="2026-05-20")
        html = self.page()
        self.assertNotIn('class="att-row"', html)
        key = re.search(r'<option value="(2026-0[1-5]-\d\d)"', html).group(1)
        self.assertEqual(len(self.row(self.page(f="1", voor=f"tribe-{self.tribe}", semester=key), "Lotte Bakker")[0]), 1)

    def test_stopped_student(self):   # F16
        first = self.new(datum="2026-12-03")
        self.change(first, 3, status="present")
        self.sql("UPDATE students SET squad_id = 53 WHERE id = 3")
        self.assertEqual(self.in_meeting(self.new()), [1, 2])
        html = self.page()
        self.assertEqual(self.row(html, "Noor Vermeer")[0], [("present", "A")])
        self.assertNotIn(">Daan Smit</th>", html)
        self.assertIn(4, self.in_meeting(self.new("hand", studenten="4,1")))   # by hand it can

    def test_past_does_not_change_with_the_student(self):
        meeting = self.new()
        self.sql("UPDATE students SET tribe_id = NULL WHERE id = 2")
        self.assertEqual(self.in_meeting(meeting), [1, 2, 3])


class TestNewMeeting(AttendanceCase):
    def test_everyone_empty(self):   # F9, F10
        meeting = self.new()
        self.assertEqual(self.in_meeting(meeting), [1, 2, 3])
        self.assertEqual(self.sql("SELECT DISTINCT status FROM attendance"), [(None,)])

    def test_panel(self):   # F9-F9b
        html = self.client.get("/aanwezigheid/nieuw?groep=coach", headers=FETCH).get_data(as_text=True)
        self.assertNotIn("<html", html)
        self.assertIn('data-ids="1" data-name="Tribe David/Peter" selected', html)
        self.assertIn("Handmatig studenten selecteren…", html)
        response = self.client.post("/aanwezigheid/nieuw", headers=FETCH, data={
            "groep": "project-51", "naam": "", "datum": "2026-12-10", "begin": "9:00", "eind": "12:00"})
        self.assertEqual(response.status_code, 201)
        meeting = int(response.get_json()["href"].rsplit("/", 1)[1])
        self.assertEqual(self.in_meeting(meeting), [1, 3])
        self.assertEqual(self.sql("SELECT name, start_time FROM meetings"), [("Bijeenkomst", "09:00")])

    def test_mistakes(self):
        good = {"groep": "coach", "naam": "X", "datum": "2026-12-10", "begin": "09:00", "eind": "12:00"}
        for wrong, message in [({"datum": ""}, "Vul een geldige datum in."), ({"eind": "09:00"}, "De eindtijd ligt niet na de begintijd."),
                               ({"begin": "25:00"}, "Vul een begin- en eindtijd in."), ({"groep": "hand"}, "Kies minstens één student."),
                               ({"groep": "onzin"}, "Kies minstens één student."), ({"groep": "hand", "studenten": "999"}, "Kies minstens één student.")]:
            with self.subTest(wrong=wrong):
                response = self.client.post("/aanwezigheid/nieuw", data=dict(good, **wrong))
                self.assertEqual(response.status_code, 400)
                self.assertIn(message, response.get_data(as_text=True))
        self.assertEqual(self.sql("SELECT COUNT(*) FROM meetings"), [(0,)])

    def test_weekly(self):   # F9d
        self.new(herhalen="1")
        self.assertEqual([r[0] for r in self.sql("SELECT date FROM meetings ORDER BY date")],
                         ["2026-12-10", "2026-12-17", "2026-12-24", "2026-12-31", "2027-01-07", "2027-01-14", "2027-01-21", "2027-01-28"])
        self.assertEqual(self.sql("SELECT COUNT(*) FROM attendance"), [(24,)])


class TestMeeting(AttendanceCase):
    def setUp(self):
        super().setUp()
        self.meeting = self.new()

    def record(self, student=1):
        return self.sql("SELECT status, minutes_late, left_early, note FROM attendance WHERE meeting_id = ? AND student_id = ?",
                        (self.meeting, student))[0]

    def test_status_is_kept_and_cleared(self):   # F10
        self.assertEqual(self.change(self.meeting, 1, status="excused").get_json()["status"], "excused")
        self.assertRegex(self.html(f"/aanwezigheid/{self.meeting}"), r'id="student-1"[^>]*data-status="excused"')
        self.assertEqual(self.change(self.meeting, 1, status="").get_json()["status"], "")
        self.assertIsNone(self.record()[0])
        self.assertEqual(self.change(self.meeting, 1, status="onzin").status_code, 400)
        self.assertEqual(self.change(self.meeting, 5, status="present").status_code, 404)   # does not take part
        self.assertEqual(self.change(999, 1, status="present").status_code, 404)

    def test_minutes_late(self):   # F11
        self.at("09:17")
        self.assertEqual(self.change(self.meeting, 1, status="late").get_json()["minutes"], 17)
        self.at("09:30")
        self.assertEqual(self.change(self.meeting, 1, status="late").get_json()["minutes"], 17)
        self.assertEqual(self.change(self.meeting, 1, minuten="15").get_json()["minutes"], 15)
        wrong = self.change(self.meeting, 1, minuten="veel")
        self.assertEqual((wrong.status_code, wrong.get_json()["minutes"]), (400, 15))
        self.at("14:00")
        self.assertIsNone(self.change(self.meeting, 2, status="late").get_json()["minutes"])
        self.assertEqual(self.row(self.page(), "Sem de Wit")[0], [("late", "?")])
        self.at("09:20", "2026-12-11")
        self.assertIsNone(self.change(self.meeting, 3, status="late").get_json()["minutes"])
        self.change(self.meeting, 1, status="present")
        self.assertEqual(self.record()[:2], ("present", None))   # the minutes belong to Te laat

    def test_rest_at_once(self):   # F12
        self.change(self.meeting, 1, status="sick")
        self.assertIn("Overige <span data-rest-count>2</span>", self.html(f"/aanwezigheid/{self.meeting}"))
        self.client.post(f"/aanwezigheid/{self.meeting}/overige", data={"status": "present"})
        self.assertEqual([self.record(s)[0] for s in (1, 2, 3)], ["sick", "present", "present"])

    def test_show_only_empty(self):   # F12
        self.change(self.meeting, 1, status="sick")
        html = self.html(f"/aanwezigheid/{self.meeting}", toon="empty")
        self.assertRegex(html, r'id="student-1"[^>]* hidden>')
        self.assertNotRegex(html, r'id="student-2"[^>]* hidden>')

    def test_note_and_left_early(self):   # F13
        self.change(self.meeting, 1, status="present")
        self.assertTrue(self.change(self.meeting, 1, eerder_weg="1").get_json()["left_early"])
        self.change(self.meeting, 1, toelichting="  <b>Trein</b>  ")
        self.assertEqual(self.record(), ("present", None, 1, "<b>Trein</b>"))
        self.assertNotIn("<b>Trein</b>", self.page() + self.html(f"/aanwezigheid/{self.meeting}"))
        self.change(self.meeting, 1, status="online")
        self.assertEqual(self.record(), ("online", None, 0, "<b>Trein</b>"))

    def test_without_javascript(self):
        response = self.client.post(f"/aanwezigheid/{self.meeting}/student/1", data={"status": "present"})
        self.assertTrue(response.headers["Location"].endswith(f"/aanwezigheid/{self.meeting}#student-1"))

    def test_close_and_reopen(self):   # F15
        self.at("10:00")
        url = f"/aanwezigheid/{self.meeting}"
        response = self.client.post(f"{url}/afsluiten")
        self.assertIn("afsluiten=1", response.headers["Location"])   # asks first
        self.assertIn("3 studenten hebben nog geen status.", self.html(url, afsluiten="1"))
        self.assertIn("att-today-row", self.page())
        self.client.post(f"{url}/afsluiten", data={"overige": ""})
        self.assertIsNone(self.record()[0])
        self.assertNotIn("att-today-row", self.page())
        self.assertIn(f'href="{url}"', self.page())
        self.assertIn('<span class="tag">Afgesloten</span>', self.html(url))
        self.assertEqual(self.change(self.meeting, 1, status="present").status_code, 200)   # can still be changed
        self.client.post(f"{url}/heropenen")
        self.assertIn("att-today-row", self.page())
        self.client.post(f"{url}/afsluiten", data={"overige": "absent"})
        self.assertEqual([self.record(s)[0] for s in (1, 2, 3)], ["present", "absent", "absent"])

    def test_change_name_and_times(self):   # F9
        url = f"/aanwezigheid/{self.meeting}"
        good = {"naam": "Tribedag", "datum": "2026-12-11", "begin": "10:00", "eind": "11:00"}
        self.assertEqual(self.client.post(url, data=good, headers=FETCH).get_json()["title"], "Tribedag, vr 11 dec")
        wrong = self.client.post(url, data=dict(good, eind="09:00"), headers=FETCH)
        self.assertEqual(wrong.status_code, 400)
        self.assertEqual(self.sql("SELECT name, date, start_time, end_time FROM meetings"), [("Tribedag", "2026-12-11", "10:00", "11:00")])

    def test_choose_students(self):   # F9c
        self.change(self.meeting, 1, status="present")
        self.change(self.meeting, 2, status="present")
        popup = self.client.get(f"/aanwezigheid/{self.meeting}/studenten", headers=FETCH).get_data(as_text=True)
        self.assertIn('value="1" checked data-was="aanwezig"', popup)
        self.assertIn('value="5">', popup)
        self.client.post(f"/aanwezigheid/{self.meeting}/studenten", data={"student": ["1", "5"]})
        self.assertEqual(self.in_meeting(self.meeting), [1, 5])
        self.assertEqual((self.record(1)[0], self.record(5)[0]), ("present", None))
        self.assertEqual(self.sql("SELECT tribe_id, squad_id FROM students WHERE id = 2"), [(self.tribe, 52)])
        self.assertEqual(self.client.post(f"/aanwezigheid/{self.meeting}/studenten", data={}).status_code, 400)
        self.assertEqual(self.in_meeting(self.meeting), [1, 5])

    def test_delete(self):   # F9e
        other = self.new(datum="2026-12-03")
        self.change(self.meeting, 1, status="present")
        html = self.html(f"/aanwezigheid/{self.meeting}", verwijderen="1")
        self.assertIn("De status van 1 student verdwijnt mee.", html)
        self.assertEqual(self.sql("SELECT COUNT(*) FROM meetings"), [(2,)])
        self.client.post(f"/aanwezigheid/{self.meeting}/verwijderen")
        self.assertEqual(self.sql("SELECT DISTINCT meeting_id FROM attendance"), [(other,)])
        self.assertEqual(self.client.get(f"/aanwezigheid/{self.meeting}").status_code, 404)

    def test_names_hidden(self):   # spec 033
        hide_names.set_on(self.app, True)
        self.change(self.meeting, 1, status="present")
        for url in ("/aanwezigheid", f"/aanwezigheid/{self.meeting}", f"/aanwezigheid/{self.meeting}/studenten"):
            html = self.html(url).casefold()
            self.assertNotIn("bakker", html, url)
            self.assertNotIn("vermeer", html, url)


if __name__ == "__main__":
    unittest.main()
