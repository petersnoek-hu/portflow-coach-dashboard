"""Tests for spec 057: my workload (in, assessed, open) and spec 056, F6. All names are invented."""

import sqlite3
import tempfile
import unittest
from datetime import date
from pathlib import Path

from dashboard import create_app, db, workload
from dashboard.portflow_fetch import S_REQUESTS_FETCHED

USER = "Marieke Ploeg"
START, END = date(2026, 9, 1), date(2027, 1, 31)   # week 1 from Monday 31 August
TODAY = date(2026, 10, 7)                          # Wednesday of week 6


class WorkloadCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.tmp.name) / "test.sqlite3")
        self.app = create_app(self.db_path)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        with self.conn:
            self.conn.execute("INSERT INTO students (id, name, portflow_user_id) VALUES (1, 'Lotte Bakker', 11)")

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def request(self, rid, created, status, assessed=None, assessor=USER):
        with self.conn:
            self.conn.execute("INSERT INTO received_requests (review_request_id, title, student_name, student_portflow_id, "
                              "status, created_at) VALUES (?, 'Evaluatie', 'Lotte Bakker', 11, ?, ?)",
                              (rid, status, f"{created}T10:00:00+00:00"))
            for skill in ("OC", "KO"):   # two skills: still one request (F2)
                self.conn.execute("INSERT INTO evaluations (student_id, skill, kind, level, date, review_request_id, "
                                  "review_request_status) VALUES (1, ?, 'self', '1', ?, ?, ?)", (skill, created, rid, status))
                if assessed:
                    self.conn.execute("INSERT INTO evaluations (student_id, skill, kind, level, date, assessor, "
                                      "review_request_id, review_request_status) VALUES (1, ?, 'assessed', '1', ?, ?, ?, 'scored')",
                                      (skill, assessed, assessor, rid))

    def data(self):
        return workload.weeks(self.conn, START, END, TODAY, USER)

    def weeks(self):
        return self.data()["weeks"]


class TestCounts(WorkloadCase):
    def test_acceptance(self):   # F2: 3 in W4, 1 assessed in W5
        self.request(1, "2026-09-22", "scored", assessed="2026-09-29")
        self.request(2, "2026-09-23", "not_started")
        self.request(3, "2026-09-24", "in_progress")
        weeks = self.weeks()
        self.assertEqual((weeks[3]["in"], weeks[3]["assessed"], weeks[3]["open"]), (3, 0, 3))
        self.assertEqual((weeks[4]["in"], weeks[4]["assessed"], weeks[4]["open"]), (0, 1, 2))
        self.assertEqual(weeks[5]["open"], 2)       # this week: as Te beoordelen
        self.assertIsNone(weeks[6]["open"])          # F2: no line in the future
        self.assertEqual(sum(w["in"] for w in weeks), 3)
        daily = dict(self.data()["daily_open"])   # the black line, per day
        self.assertEqual([daily[date(2026, 9, d)] for d in (21, 22, 23, 24, 28, 29)], [0, 1, 2, 3, 3, 2])
        self.assertEqual(max(daily), TODAY)   # up to today

    def test_unknown_date_and_denied_never_open(self):   # F2
        self.request(4, "2026-09-15", "denied")
        self.request(5, "2026-09-15", "scored")     # assessed, but no date known
        weeks = self.weeks()
        self.assertEqual(sum(w["in"] for w in weeks), 0)
        self.assertEqual(sum(w["assessed"] for w in weeks), 0)
        self.assertTrue(all(not w["open"] for w in weeks))

    def test_own_assessment_date_first(self):   # F2: the user's own assessment in the request
        self.request(6, "2026-09-08", "scored", assessed="2026-09-30", assessor="Joost Visser")
        with self.conn:
            self.conn.execute("INSERT INTO evaluations (student_id, skill, kind, level, date, assessor, review_request_id, "
                              "review_request_status) VALUES (1, 'PL', 'assessed', '2', '2026-09-16', ?, 6, 'scored')", (USER,))
        weeks = self.weeks()
        self.assertEqual(weeks[2]["assessed"], 1)   # week of 14 September
        self.assertEqual(weeks[1]["open"], 1)
        self.assertEqual(weeks[2]["open"], 0)

    def test_chart_same_scale_not_same_height(self):   # F3 (changed 2026-12-06)
        data = {"first": date(2026, 8, 31),
                "weeks": [{"in": 13, "assessed": 9, "open": 31}, {"in": 2, "assessed": 1, "open": 20}],
                "daily_open": [(date(2026, 9, 1), 31), (date(2026, 9, 2), 20)]}
        c = workload.chart(data)
        unit = (c["zero"] - next(t["y"] for t in c["ticks"] if t["value"] == 10 and t["y"] < c["zero"])) / 10
        below = next(t["y"] for t in c["ticks"] if t["value"] == 10 and t["y"] > c["zero"])
        self.assertAlmostEqual(below - c["zero"], 10 * unit, places=1)           # the same scale
        self.assertAlmostEqual(c["zero"] / (workload.HEIGHT - c["zero"]), 40 / 10, places=2)   # up to 40, down to 10
        self.assertTrue(c["any"])

    def test_chart_line_per_day(self):   # F3
        self.request(1, "2026-09-22", "scored", assessed="2026-09-29")
        c = workload.chart(self.data())
        self.assertEqual(len(c["open_line"].split()), (TODAY - START).days + 1)   # a point per day up to today


class TestPage(WorkloadCase):
    def html(self):
        return self.app.test_client().get("/evaluaties?wie=iedereen").get_data(as_text=True)

    def test_not_fetched_and_empty(self):   # F5
        self.assertIn("Klik op Verversen om je evaluatieverzoeken op te halen.", self.html())
        db.set_setting(self.db_path, S_REQUESTS_FETCHED, "2026-10-01T10:00:00+00:00")
        self.assertIn("Nog geen evaluatieverzoeken aan jou in deze semesterperiode.", self.html())

    def test_chart_on_evaluations(self):   # F1, F3, F4, F6
        db.set_setting(self.db_path, S_REQUESTS_FETCHED, "2026-10-01T10:00:00+00:00")
        self.request(2, date.today().isoformat(), "not_started")
        html = self.html()
        self.assertNotIn('data-live="week-chart"', html)   # spec 057, F6: the beeswarm is on Overzicht
        chart = html.split('data-live="workload-chart"')[1]
        for text in ("Mijn werkvoorraad", 'class="workload-in"', 'class="workload-assessed"', 'class="workload-open"',
                     "1 binnen, 0 nagekeken, 1 open", ">binnen<", ">nagekeken<", ">open<"):
            self.assertIn(text, chart)

    def test_dots_know_their_student(self):   # spec 056, F6
        with self.conn:
            self.conn.execute("INSERT INTO evaluations (student_id, skill, kind, level, date, assessor) "
                              "VALUES (1, 'OC', 'assessed', '1', ?, 'Joost Visser')", (date.today().isoformat(),))
        self.assertIn('data-student="1"', self.app.test_client().get("/?wie=iedereen").get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
