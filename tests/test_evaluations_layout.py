"""Tests for spec 065: choosing the parts of Evaluaties (and the beeswarm on Overzicht). All names are invented."""

import re
import sqlite3
import tempfile
import unittest
from pathlib import Path

from dashboard import create_app, db, evaluations_layout, reset

USER = "Marieke Ploeg"


class LayoutCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.tmp.name) / "test.sqlite3")
        self.app = create_app(self.db_path)
        db.set_setting(self.db_path, "portflow_user_name", USER)
        self.conn = sqlite3.connect(self.db_path)
        with self.conn:
            self.conn.execute("INSERT INTO students (id, name, portflow_user_id) VALUES (1, 'Lotte Bakker', 11)")
        self.client = self.app.test_client()

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def save(self, *keys):
        return self.client.post("/instellingen/evaluaties", data={"onderdeel": list(keys)})

    def evaluations(self):
        return self.client.get("/evaluaties").get_data(as_text=True)

    def titles(self, html):
        return re.findall(r'<h2 id="(?:progress|week-chart|workload|to-review|colleague)-title">([^<]+?)(?: <span|</h2>)', html)


class TestDefaults(LayoutCase):
    def test_new_installation(self):   # F2 acceptance
        self.assertEqual(evaluations_layout.shown(self.conn), {"week_chart", "workload", "to_review"})
        self.assertEqual(self.titles(self.evaluations()), ["Evaluaties per week", "Mijn werkvoorraad", "Te beoordelen door mij"])
        self.assertNotIn('id="swarm-title"', self.client.get("/?wie=iedereen").get_data(as_text=True))   # spec 066, F6

    def test_unreadable_setting_means_defaults(self):
        db.set_setting(self.db_path, evaluations_layout.S_SHOWN, "kapot")
        self.assertEqual(evaluations_layout.shown(self.conn), {"week_chart", "workload", "to_review"})


class TestChoosing(LayoutCase):
    def test_save_and_fixed_order(self):   # F2, F3
        response = self.save("colleague", "progress", "onbekend", "to_review")
        self.assertIn("evaluaties=ok", response.headers["Location"])
        self.assertEqual(self.titles(self.evaluations()), ["Voortgang", "Te beoordelen door mij", "Te beoordelen door collega"])

    def test_who_only_with_a_part_that_uses_it(self):   # F4 acceptance
        self.save("workload", "to_review")
        html = self.evaluations()
        self.assertNotIn('name="wie"', html)
        self.assertNotIn("data-refresh-students", html)
        self.save("week_chart")
        html = self.evaluations()
        self.assertIn('name="wie"', html)
        self.assertIn('data-refresh-students="1"', html)   # F6: Verversen knows the students without the table
        self.save("progress")
        self.assertNotIn("data-refresh-students", self.evaluations())   # the table rows tell it then

    def test_everything_off(self):   # F5
        self.save()
        html = self.evaluations()
        self.assertIn("Je hebt alle onderdelen uitgezet.", html)
        self.assertIn('href="/instellingen#evaluaties"', html)
        self.assertEqual(self.titles(html), [])

    def test_swarm_off(self):   # spec 056, F7
        self.save("week_chart")
        self.assertNotIn('id="swarm-title"', self.client.get("/?wie=iedereen").get_data(as_text=True))

    def test_settings_section_and_summary(self):   # F1
        html = self.client.get("/instellingen").get_data(as_text=True)
        self.assertIn('id="evaluaties"', html)
        self.assertIn("Evaluaties per week, werkvoorraad, te beoordelen door mij", html)
        self.save("progress")
        self.assertEqual(evaluations_layout.summary(evaluations_layout.shown(self.conn)), "Compacte tabel")   # spec 068, F15
        self.assertEqual(evaluations_layout.summary(set()), "Niets op Evaluaties")

    def test_reset_brings_back_the_defaults(self):   # F8
        self.save("progress")
        self.assertNotIn(evaluations_layout.S_SHOWN, reset.KEPT_SETTINGS)
        self.assertNotIn(evaluations_layout.S_OVERVIEW, reset.KEPT_SETTINGS)   # spec 066, F9
        reset.reset_all(self.app)
        self.conn.close()
        self.conn = sqlite3.connect(self.db_path)
        self.assertEqual(evaluations_layout.shown(self.conn), {"week_chart", "workload", "to_review"})


class TestOverview(LayoutCase):   # spec 066
    def overview(self):
        return self.client.get("/?wie=iedereen").get_data(as_text=True)

    def blocks(self, html):
        found = [("table", 'id="student-table"'), ("swarm", 'id="swarm-title"'), ("week_chart", 'id="week-chart-title"')]
        return [key for key, mark in sorted(found, key=lambda f: html.find(f[1])) if mark in html]

    def save_overview(self, *keys):
        return self.client.post("/instellingen/overzicht", data={"blok": list(keys)})

    def test_defaults_and_order(self):   # F2, F3
        self.assertEqual(self.blocks(self.overview()), ["table", "week_chart"])
        self.assertIn("overzicht=ok", self.save_overview("week_chart", "swarm", "table").headers["Location"])
        self.assertEqual(self.blocks(self.overview()), ["table", "swarm", "week_chart"])

    def test_filters_without_table(self):   # F4, F8
        self.save_overview("week_chart")
        html = self.overview()
        self.assertEqual(self.blocks(html), ["week_chart"])
        self.assertIn('id="table-filters"', html)
        self.assertNotIn('id="table-search"', html)   # searching belongs to the table
        self.assertIn('data-refresh-students="1"', html)
        with self.conn:
            self.conn.execute("INSERT INTO students (id, name, portflow_user_id, semester) VALUES (2, 'Daan Vos', 12, 3)")
        html = self.client.get("/?f=1&wie=iedereen&semester=3").get_data(as_text=True)
        self.assertIn('data-refresh-students="2"', html)   # the chart follows the filters

    def test_swarm_is_one_choice_in_both_sections(self):   # F6
        self.save_overview("table", "swarm")
        self.assertIn("swarm", evaluations_layout.shown(self.conn))
        self.save("week_chart")   # the section Evaluaties without the beeswarm tick
        self.assertEqual(evaluations_layout.overview_shown(self.conn), {"table"})
        self.save("week_chart", "swarm")
        self.assertEqual(evaluations_layout.overview_shown(self.conn), {"table", "swarm"})
        self.assertEqual(evaluations_layout.shown(self.conn), {"week_chart", "swarm"})

    def test_everything_off(self):   # F7
        self.save_overview()
        html = self.overview()
        self.assertIn("Je hebt alle blokken uitgezet.", html)
        self.assertIn('href="/instellingen#overzicht"', html)
        self.assertNotIn('id="table-filters"', html)

    def test_section_and_summary(self):   # F1
        html = self.client.get("/instellingen").get_data(as_text=True)
        self.assertIn('id="overzicht"', html)
        self.assertIn("Gedetailleerde tabel, evaluaties per week", html)   # spec 068, F15
        self.assertEqual(evaluations_layout.overview_summary(set()), "Niets op Overzicht")


if __name__ == "__main__":
    unittest.main()
