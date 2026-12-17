"""Tests for spec 083: the own period of a student (own start and end date). All names are invented."""

import unittest
from datetime import date

from dashboard import overview, timeline
from dashboard.progress import own_period
from tests.test_autofill import FillTest
from tests.test_evaluation_page import PageCase, day
from tests.test_overview_pages import PagesTestCase
from tests.test_progress import assessed, progress
from tests.test_student_page import StudentPageCase

PERIOD = (date(2026, 9, 1), date(2027, 1, 31))


class TestOwnPeriod(unittest.TestCase):   # F3
    def test_without_own_dates_the_semester_period(self):
        self.assertEqual(own_period(PERIOD), PERIOD)
        self.assertEqual(own_period(PERIOD, "", None), PERIOD)

    def test_own_start_and_end(self):
        self.assertEqual(own_period(PERIOD, "2026-02-02"), (date(2026, 2, 2), date(2027, 1, 31)))
        self.assertEqual(own_period(PERIOD, None, "2026-11-30"), (date(2026, 9, 1), date(2026, 11, 30)))
        self.assertEqual(own_period(PERIOD, "2026-02-02", "2026-11-30"), (date(2026, 2, 2), date(2026, 11, 30)))

    def test_unreadable_date_is_ignored(self):
        self.assertEqual(own_period(PERIOD, "februari", "31-01-2027"), PERIOD)

    def test_end_before_start_is_an_empty_period(self):
        start, end = own_period(PERIOD, None, "2026-08-31")
        self.assertGreater(start, end)
        cell = progress([assessed("OC", "1", "2026-08-20"), assessed("OC", "2", "2026-10-01")],
                        end_date="2026-08-31").cells["OC"]
        self.assertEqual(cell.text, "-/-")

    def test_progress_uses_own_start_and_end(self):   # F3, acceptance
        rows = [assessed("OC", "1", "2026-03-10"), assessed("OC", "2", "2026-12-10")]
        self.assertEqual(progress(rows, start_date="2026-02-02").cells["OC"].text, "1/2")
        self.assertEqual(progress(rows, start_date="2026-02-02", end_date="2026-11-30").cells["OC"].text, "1")


class TestEditForm(PagesTestCase):   # F1, F2
    def setUp(self):
        super().setUp()
        self.load_demo()
        with self.db() as conn:
            self.iris = conn.execute("SELECT id FROM students WHERE name = 'Iris Bouma'").fetchone()["id"]

    def post(self, **fields):
        return self.client.post(f"/studenten/{self.iris}/bewerken", data=dict(name="Iris Bouma", **fields))

    def end_date(self):
        with self.db() as conn:
            return conn.execute("SELECT start_date, end_date FROM students WHERE id = ?", (self.iris,)).fetchone()

    def test_field_saved_and_shown(self):
        self.assertIn("Afwijkende semester einddatum", self.html(f"/studenten/{self.iris}/bewerken"))
        self.assertEqual(self.post(start_date="2026-02-02", end_date="2027-01-31").status_code, 302)
        self.assertEqual(tuple(self.end_date()), ("2026-02-02", "2027-01-31"))
        self.assertIn('name="end_date" value="2027-01-31"', self.html(f"/studenten/{self.iris}/bewerken"))
        self.post(start_date="2026-02-02", end_date="")
        self.assertIsNone(self.end_date()["end_date"])

    def test_checks(self):
        html = self.post(end_date="31-01-2027").get_data(as_text=True)
        self.assertIn("Vul een geldige einddatum in, of laat het veld leeg.", html)
        html = self.post(start_date="2026-12-01", end_date="2026-11-30").get_data(as_text=True)
        self.assertIn("De einddatum ligt voor de startdatum. Pas een van de twee aan.", html)
        self.assertIn('name="end_date" value="2026-11-30"', html)
        self.assertIsNone(self.end_date()["end_date"])

    def test_add_student_with_end_date(self):   # spec 017
        self.client.post("/studenten/toevoegen/handmatig", data={"name": "Bram Kok", "end_date": "2027-01-31"})
        with self.db() as conn:
            row = conn.execute("SELECT end_date FROM students WHERE name = 'Bram Kok'").fetchone()
        self.assertEqual(row["end_date"], "2027-01-31")


class TestStudentPage(StudentPageCase):   # F4, F5
    def own(self, start=None, end=None):
        conn = self.conn()
        with conn:
            conn.execute("UPDATE students SET start_date = ?, end_date = ? WHERE id = 1", (start, end))
        conn.close()

    def test_header_timeline_and_assessed_follow_the_own_period(self):
        self.add("OC", "self", "2026-03-01", "1", rid=5, title="Voorjaar")
        self.add("OC", "assessed", "2026-03-10", "1", rid=5, title="Voorjaar")
        self.add("KO", "assessed", "2026-10-10", "2", rid=6, title="Najaar")
        html = self.html()
        self.assertNotIn("Voorjaar", html)
        self.assertNotIn("eigen periode", html)
        self.own("2026-02-02", "2027-01-31")
        html = self.html()
        self.assertIn("2 februari 2026 – 31 januari 2027 (eigen periode)", html)
        self.assertIn("Voorjaar", html)
        self.assertIn("Najaar", html)
        self.assertIn("OC 1", html)   # a block in the week of 2 March 2026

    def test_own_end_hides_later_evaluations(self):
        self.add("KO", "assessed", "2026-10-10", "2", rid=6, title="Najaar")
        self.add("PL", "assessed", "2026-12-10", "2", rid=7, title="Winter")
        self.own(None, "2026-11-30")
        html = self.html()
        self.assertIn("1 september 2026 – 30 november 2026 (eigen periode)", html)
        self.assertIn("Najaar", html)
        self.assertNotIn("Winter", html)

    def test_empty_own_period_shows_the_empty_state(self):
        self.add("KO", "assessed", "2026-10-10", "2", rid=6, title="Najaar")
        self.own(None, "2026-08-31")
        response = self.client.get("/studenten/1")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("Najaar", response.get_data(as_text=True))

    def test_student_period(self):   # F3
        conn = self.conn()
        try:
            self.assertEqual(overview.student_period(conn, 1, date(2026, 11, 18)), (*PERIOD, False))
            conn.execute("UPDATE students SET start_date = '2026-02-02' WHERE id = 1")
            self.assertEqual(overview.student_period(conn, 1, date(2026, 11, 18)), (date(2026, 2, 2), PERIOD[1], True))
            self.assertEqual(overview.student_period(conn, 2, date(2026, 11, 18)), (*PERIOD, False))
            self.assertEqual(overview.student_period(conn, None, date(2026, 11, 18)), (*PERIOD, False))
        finally:
            conn.close()

    def test_weeks_start_in_the_week_of_the_own_start(self):
        self.own("2026-02-02")
        conn = self.conn()
        try:
            start, end, _ = overview.student_period(conn, 1, date(2026, 11, 18))
        finally:
            conn.close()
        weeks = timeline.student_weeks(self.row(), start, end)
        self.assertEqual(weeks[0]["monday"], date(2026, 2, 2))


class TestEvaluationPage(PageCase):   # F4: earlier evaluations in the own period
    def test_own_end_date_limits_earlier_in_period(self):
        pl = next(s for s in self.build()["skills"] if s["code"] == "PL")
        self.assertEqual(len(pl["earlier_in_period"]), 1)   # 30 days ago
        with self.conn:
            self.conn.execute("UPDATE students SET end_date = ? WHERE id = 1", (day(40),))
        pl = next(s for s in self.build()["skills"] if s["code"] == "PL")
        self.assertEqual(pl["earlier_in_period"], [])

    def test_own_start_date_adds_older_evaluations(self):
        with self.conn:
            self.conn.execute(
                "INSERT INTO evaluations (student_id, skill, kind, level, date, assessor, review_request_id, "
                "review_request_title, review_request_status) VALUES (1, 'PL', 'assessed', '0', ?, 'Noor Smit', 50, "
                "'PL oud', 'scored')", (day(200),))
        pl = next(s for s in self.build()["skills"] if s["code"] == "PL")
        self.assertEqual(len(pl["earlier_in_period"]), 1)
        with self.conn:
            self.conn.execute("UPDATE students SET start_date = ? WHERE id = 1", (day(250),))
        pl = next(s for s in self.build()["skills"] if s["code"] == "PL")
        self.assertEqual(len(pl["earlier_in_period"]), 2)


class TestAutofill(unittest.TestCase):   # F4: spec 079 looks at the own period
    setUp, tearDown, staff, evaluation, fill, row = (FillTest.setUp, FillTest.tearDown, FillTest.staff,
                                                     FillTest.evaluation, FillTest.fill, FillTest.row)

    def test_coach_from_the_own_period(self):
        for _ in range(3):
            self.evaluation("SW", "Bas de Wit", day="2026-03-01")
        self.evaluation("SW", "Anouk Smit")
        self.fill()
        self.assertEqual(self.row()["coach_id"], self.coach)   # only Anouk in the semester period
        with self.conn:
            self.conn.execute("UPDATE students SET coach_id = NULL, start_date = '2026-02-02' WHERE id = ?", (self.student,))
            self.conn.execute("DELETE FROM autofilled")
        self.fill()
        self.assertEqual(self.row()["coach_id"], self.other)


# The imported test classes would otherwise run twice.
del FillTest, PageCase, PagesTestCase, StudentPageCase

if __name__ == "__main__":
    unittest.main()
