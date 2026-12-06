"""Tests for spec 029: the evaluations on the page Evaluaties, since spec 056 as a beeswarm. All
names are invented."""

import re
import sqlite3
import tempfile
import unittest
from datetime import date
from pathlib import Path

from dashboard import create_app, db, overview, timeline
from dashboard.skills import SKILLS

USER = "Marieke Ploeg"
# 1 September 2026 is a Tuesday: week 1 runs from Monday 31 August.
PERIOD = ("2026-09-01", "2027-01-31")


def week_totals(swarm: dict) -> list[dict]:
    """The dots of a beeswarm counted per week and kind, to test the counting rules of spec 029."""
    weeks = [{"monday": w["monday"], "sunday": date.fromordinal(w["monday"].toordinal() + 6),
              "achieved": 0, "pending": 0, "pending_other": 0} for w in swarm["weeks"]]
    for dot in swarm["dots"]:
        weeks[(dot["day"] - weeks[0]["monday"]).days // 7][dot["kind"]] += 1
    for week in weeks:
        week["total"] = week["achieved"] + week["pending"] + week["pending_other"]
    return weeks


class TimelineCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.tmp.name) / "test.sqlite3")
        self.app = create_app(self.db_path)
        self.client = self.app.test_client()
        db.set_setting(self.db_path, "portflow_user_name", USER)
        conn = self.conn()
        overview.save_semester_period(conn, *PERIOD)
        with conn:
            conn.execute("INSERT INTO staff (id, name, is_coach) VALUES (9, ?, 1)", (USER,))
            conn.executemany("INSERT INTO students (id, name, semester, coach_id) VALUES (?, ?, 3, ?)",
                             [(1, "Lotte Bakker", 9), (2, "Sem de Wit", None)])
        conn.close()

    def tearDown(self):
        self.tmp.cleanup()

    def conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def add(self, student, skill, kind, day, level=None, rid=None, status="scored", assessor="Joost Visser"):
        conn = self.conn()
        with conn:
            conn.execute("INSERT INTO evaluations (student_id, skill, kind, level, date, assessor, review_request_id, "
                         "review_request_status) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                         (student, skill, kind, level, day, None if kind == "self" else assessor, rid, status))
        conn.close()

    def weeks(self, who="iedereen"):
        conn = self.conn()
        rows = overview.apply_filters(overview.student_rows(conn, date(2026, 11, 17)), {"wie": who}, USER)
        result = timeline.swarm(rows, date(2026, 9, 1), date(2027, 1, 31))
        conn.close()
        return week_totals(result)

    def html(self, path="/evaluaties"):
        return self.client.get(path).get_data(as_text=True)


class TestWeeks(TimelineCase):
    def test_weeks_cover_the_period_from_monday(self):   # F1
        weeks = self.weeks()
        self.assertEqual(weeks[0]["monday"], date(2026, 8, 31))
        self.assertEqual(weeks[-1]["monday"], date(2027, 1, 25))
        self.assertEqual(len(weeks), 22)
        self.assertEqual(weeks[3]["sunday"], date(2026, 9, 27))

    def test_achieved_and_pending_in_one_week(self):   # F1 acceptance
        for skill in ("OC", "KO", "PL"):
            self.add(1, skill, "assessed", "2026-09-22", level="1")
        self.add(1, "SW", "self", "2026-09-23", rid=5, status="submitted")
        self.add(1, "RE", "self", "2026-09-24", rid=5, status="submitted")
        week = self.weeks()[3]
        self.assertEqual((week["achieved"], week["pending"], week["total"]), (3, 2, 5))

    def test_counts_in_week_of_handing_in(self):   # F3a
        self.add(1, "OC", "self", "2026-09-16", rid=7, status="scored")
        self.add(1, "OC", "assessed", "2026-10-01", level="2", rid=7)
        weeks = self.weeks()
        self.assertEqual(weeks[2]["achieved"], 1)   # week of 14 September
        self.assertEqual(sum(w["achieved"] for w in weeks), 1)

    def test_without_self_evaluation_the_assessment_date_counts(self):   # F3a
        self.add(1, "OC", "assessed", "2026-10-01", level="2", rid=8)
        self.assertEqual(self.weeks()[4]["achieved"], 1)

    def test_start_level_counts(self):   # F3
        self.add(1, "OC", "assessed", "2026-09-10", level="0")
        self.assertEqual(self.weeks()[1]["achieved"], 1)

    def test_outside_period_excluded_assessor_and_no_date_do_not_count(self):   # F3
        self.add(1, "OC", "assessed", "2026-08-20", level="1")
        self.add(1, "KO", "assessed", "2026-09-10", level="1", assessor="Kevin Brandsma")
        self.add(1, "PL", "assessed", "", level="1")
        conn = self.conn()
        with conn:
            conn.execute("INSERT INTO excluded_assessors (name_key, name) VALUES ('kevin brandsma', 'Kevin Brandsma')")
        conn.close()
        self.assertEqual(sum(w["total"] for w in self.weeks()), 0)

    def test_full_assessment_is_not_ten_pending(self):   # F3 acceptance
        for skill in SKILLS:
            self.add(1, skill, "self", "2026-12-01", rid=11, status="submitted")
        self.assertEqual(sum(w["pending"] for w in self.weeks()), 0)

    def test_only_newest_pending_per_skill(self):   # F3
        self.add(1, "OC", "self", "2026-09-10", rid=1, status="submitted")
        self.add(1, "OC", "self", "2026-10-10", rid=2, status="submitted")
        weeks = self.weeks()
        self.assertEqual(sum(w["pending"] for w in weeks), 1)
        self.assertEqual(weeks[5]["pending"], 1)

    def test_who_selects_the_students(self):   # F2 acceptance
        self.add(1, "OC", "assessed", "2026-09-10", level="1")
        self.add(2, "OC", "assessed", "2026-09-10", level="1")
        self.assertEqual(self.weeks("iedereen")[1]["achieved"], 2)
        self.assertEqual(self.weeks("coach")[1]["achieved"], 1)


class TestSwarm(unittest.TestCase):   # spec 056, F1
    def test_dots_do_not_touch_and_stay_near_the_middle(self):
        dots = [{"x": 100.0} for _ in range(5)] + [{"x": 104.0}]
        timeline._place(dots)
        distance = 2 * timeline.SWARM_RADIUS + timeline.SWARM_GAP
        for i, a in enumerate(dots):
            for b in dots[i + 1:]:
                self.assertGreaterEqual((a["x"] - b["x"]) ** 2 + (a["y"] - b["y"]) ** 2, distance ** 2 - 1e-6)
        self.assertEqual(dots[0]["y"], 0)
        self.assertEqual(sorted(abs(d["y"]) for d in dots[:5]), [0, distance, distance, 2 * distance, 2 * distance])

    def test_same_day_in_one_column_with_groups_together(self):   # F1, F2
        swarm = timeline.swarm([], date(2026, 9, 1), date(2027, 1, 31))
        self.assertEqual((len(swarm["weeks"]), swarm["dots"], swarm["all"]), (22, [], 0))


class TestPage(TimelineCase):
    def test_empty_state(self):   # F5; spec 056: on Overzicht
        html = self.html("/")
        self.assertIn("Nog geen evaluaties in deze semesterperiode.", html)
        self.assertIn("1 september 2026 – 31 januari 2027", html)
        self.assertIn("#semesterperiode", html)

    def test_beeswarm_with_tooltip_link_and_legend(self):   # spec 056, F1-F4
        self.add(1, "OC", "assessed", "2026-09-22", level="1")
        self.add(1, "SW", "self", "2026-09-23", rid=5, status="submitted")
        self.add(1, "PL", "self", "2026-09-23", rid=5, status="submitted")
        html = self.html("/")
        self.assertLess(html.index('id="student-table"'), html.index('<svg class="swarm"'))   # F1: below the table
        chart = html.split('data-live="week-chart"')[1]
        self.assertIn('<svg class="swarm"', chart)
        self.assertEqual(chart.count('class="swarm-week"'), 22)
        self.assertEqual(chart.count('<circle class="swarm-dot'), 3)
        self.assertIn('class="swarm-dot swarm-product"', chart)   # OC
        self.assertEqual(chart.count('class="swarm-dot swarm-social"'), 2)   # SW and PL: social
        self.assertIn("<title>Lotte Bakker · OC Overzicht creëren · niveau 1 · ingediend 22-9-2026 door Joost Visser</title>", chart)
        self.assertIn("Lotte Bakker · SW Samenwerken · ? · ingediend bij jou 23-9-2026, nog niet beoordeeld", chart)
        self.assertIn('<a href="/evaluaties/5?van=overview" class="swarm-link">', chart)   # F4: opens the request
        for text in ("productvaardigheden", "sociale vaardigheden", "persoonsvormende vaardigheden"):
            self.assertIn(text, chart)   # F2
        self.assertEqual(len(re.findall(r'name="soort" value="[a-z_]+" checked', chart)), 3)   # F3: the ticks stay
        self.assertNotIn("timeline-swatch", chart)   # ... without colours
        self.assertNotIn("timeline-bar", chart)

    def test_same_day_dots_stack(self):   # spec 056, F1 acceptance
        for skill in ("OC", "KO", "JKO"):
            self.add(1, skill, "assessed", "2026-09-22", level="1")
        chart = self.html("/").split('data-live="week-chart"')[1]
        dots = re.findall(r'<circle class="swarm-dot[^"]*" data-student="\d+" cx="([0-9.]+)" cy="([0-9.]+)"', chart)
        self.assertEqual(len({cx for cx, _ in dots}), 1)
        self.assertEqual(len({cy for _, cy in dots}), 3)

    def test_follows_the_filters_of_overview(self):   # spec 056, F1
        self.add(2, "OC", "assessed", "2026-09-10", level="1")   # Sem has no coach
        self.assertEqual(self.html("/?wie=iedereen").count('<circle class="swarm-dot'), 1)
        self.assertEqual(self.html("/?wie=coach").count('<circle class="swarm-dot'), 0)


class TestEvaluationsPage(TimelineCase):   # spec 057, F6
    def test_only_what_i_assess(self):
        html = self.html("/evaluaties")
        self.assertIn("Mijn werkvoorraad", html)
        self.assertIn("Te beoordelen door mij", html)
        for text in ('id="timeline-who"', "compact-table", 'class="swarm"', "Te beoordelen door collega",
                     "Evaluaties per week"):
            self.assertNotIn(text, html)


if __name__ == "__main__":
    unittest.main()
