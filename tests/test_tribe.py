"""Tests for spec 072: Tribe as a standard field. All names are invented."""

import json
import re
import unittest
from datetime import date

from dashboard import create_app, db, overview
from tests.test_columns_choices import Case

USER = "Marieke Ploeg"


class TribeCase(Case):
    def setUp(self):
        super().setUp()
        db.set_setting(self.db_path, "portflow_user_name", USER)
        self.sql("INSERT INTO staff (id, name, is_coach) VALUES (1, ?, 1), (2, 'Joost Visser', 1)", (USER,))

    def add_tribe(self, code, description=""):
        self.client.post(f"/keuzelijsten/{self.list_of('tribe')}/items", data={"code": code, "omschrijving": description})
        return self.item(code)

    def who(self, page=None):
        conn = db.connect(self.db_path)
        try:
            return overview.who_options(conn, USER, page)
        finally:
            conn.close()

    def names(self, **args):
        conn = db.connect(self.db_path)
        try:
            return [r["name"] for r in overview.apply_filters(overview.student_rows(conn, date(2026, 12, 10)), args, USER)]
        finally:
            conn.close()

    def settings(self):
        return dict(self.sql("SELECT key, value FROM settings"))


class TestField(TribeCase):
    def test_list_starts_empty_without_standard(self):   # F1
        html = self.html("/keuzelijsten")
        card = re.search(r'id="tribe">(.*?)</section>', html, re.S).group(1)
        self.assertIn("Nog geen keuzes.", card)
        self.assertNotIn("Open-ICT-standaard", card)
        self.assertNotIn("Keuzelijstkolom", card)

    def test_fill_in_the_list(self):   # F2
        tribe = self.add_tribe("David/Peter")
        self.assertEqual(self.client.post("/studenten/1/veld/tribe", data={"waarde": str(tribe)},
                                          headers={"X-Requested-With": "fetch"}).status_code, 204)
        self.assertRegex(self.html("/studenten"), rf'<option value="{tribe}" title="" selected>David/Peter</option>')
        bad = self.client.post("/studenten/1/veld/tribe", data={"waarde": str(self.item("Stage"))},
                               headers={"X-Requested-With": "fetch"})
        self.assertEqual(bad.status_code, 400)   # an item of another list
        self.assertEqual(self.sql("SELECT tribe_id FROM students WHERE id = 1"), [(tribe,)])

    def test_edit_form_and_new_student(self):   # F2
        tribe = self.add_tribe("David/Peter")
        self.assertIn("David/Peter", self.html("/studenten/1/bewerken"))
        self.client.post("/studenten/1/bewerken", data={"name": "Lotte Bakker", "tribe": str(tribe)})
        self.client.post("/studenten/toevoegen/handmatig", data={"name": "Noor Smit", "tribe": str(tribe)})
        self.assertEqual(self.sql("SELECT name FROM students WHERE tribe_id = ? ORDER BY name", (tribe,)),
                         [("Lotte Bakker",), ("Noor Smit",)])
        self.assertIn("Kies een tribe uit de lijst.", self.client.post(
            "/studenten/1/bewerken", data={"name": "Lotte Bakker", "tribe": "999"}).get_data(as_text=True))

    def test_removing_a_tribe_empties_the_field(self):
        tribe = self.add_tribe("David/Peter")
        self.sql("UPDATE students SET tribe_id = ?", (tribe,))
        self.assertIn("2 studenten hebben deze keuze", self.html("/keuzelijsten", verwijder=str(tribe)))
        self.client.post(f"/keuzelijsten/items/{tribe}/verwijderen")
        self.assertEqual(self.sql("SELECT DISTINCT tribe_id FROM students"), [(None,)])

    def test_column_filter_and_grouping(self):   # F6
        tribe = self.add_tribe("David/Peter")
        self.sql("UPDATE students SET tribe_id = ? WHERE id = 1", (tribe,))
        self.assertNotIn('data-sort="tribe"', self.html("/"))   # off by default in the progress table
        self.client.post("/studenten/kolommen", data={"kolom": ["tribe"]})
        self.assertIn('data-sort="tribe"', self.html("/"))
        html = self.html("/studenten", f="1", wie="iedereen", tribe=str(tribe))
        self.assertIn('data-student-id="1"', html)
        self.assertNotIn('data-student-id="2"', html)
        titles = re.findall(r'<span class="group-title">([^<]+)</span>', self.html("/studenten", f="1", groep="tribe"))
        self.assertEqual(titles, ["David/Peter", "Nog in te delen"])


class TestMyTribe(TribeCase):
    def setUp(self):
        super().setUp()
        self.one, self.two = self.add_tribe("David/Peter"), self.add_tribe("Aad/Willem")
        # Lotte is mine, Sem belongs to a colleague in the same tribe, Noor is in another tribe.
        self.sql("UPDATE students SET coach_id = 1, tribe_id = ? WHERE id = 1", (self.one,))
        self.sql("UPDATE students SET coach_id = 2, tribe_id = ? WHERE id = 2", (self.one,))
        self.sql("INSERT INTO students (id, name, coach_id, tribe_id) VALUES (3, 'Noor Smit', 2, ?)", (self.two,))

    def test_all_students_of_my_tribe(self):   # F3
        options = self.who()
        values = [v for v, _ in options]
        self.assertEqual(values.index(f"tribe-{self.one}"), values.index("coach") + 1)
        self.assertIn((f"tribe-{self.one}", "Alle studenten in mijn tribe"), options)
        self.assertEqual(self.names(wie=f"tribe-{self.one}"), ["Lotte Bakker", "Sem de Wit"])
        for page in ("/", "/studenten", "/evaluaties"):
            with self.subTest(page=page):
                self.assertIn("Alle studenten in mijn tribe</option>", self.html(page))

    def test_more_tribes_have_their_name(self):   # F4
        self.sql("UPDATE students SET coach_id = 1 WHERE id = 3")
        labels = [label for value, label in self.who() if value.startswith("tribe-")]
        self.assertEqual(labels, ["Alle studenten in mijn tribe David/Peter", "Alle studenten in mijn tribe Aad/Willem"])

    def test_no_tribe_no_choice(self):   # F4
        self.sql("UPDATE students SET tribe_id = NULL WHERE id = 1")
        self.assertFalse([v for v, _ in self.who() if v.startswith("tribe-")])


class TestOwnColumn(TribeCase):
    """F5, F6: the choice column "Tribe" the user made before."""

    def restart(self, adopt=True):
        if adopt:   # as a database from before this version
            self.sql("DELETE FROM settings WHERE key = 'tribe_column_adopted'")
        create_app(self.db_path)

    def own_column(self, name="Tribe", kind="choice"):
        column = self.new_column("TR", name, kind)
        if kind == "choice":
            lid = self.sql("SELECT id FROM choice_lists WHERE column_id = ?", (column,))[0][0]
            self.client.post(f"/keuzelijsten/{lid}/items", data={"code": "David/Peter"})
            self.client.post(f"/studenten/1/kolom/{column}", data={"waarde": str(self.item("David/Peter"))})
            self.sql("INSERT OR REPLACE INTO custom_values (student_id, column_id, value) VALUES (1, ?, ?)",
                     (column, str(self.item("David/Peter"))))
        return column

    def test_values_move_and_the_column_goes(self):
        self.own_column()
        item = self.item("David/Peter")
        self.restart()
        self.assertEqual(self.sql("SELECT id, tribe_id FROM students ORDER BY id"), [(1, item), (2, None)])
        self.assertEqual(self.sql("SELECT COUNT(*) FROM custom_columns"), [(0,)])
        self.assertEqual(self.sql("SELECT list_id FROM choice_items WHERE id = ?", (item,)), [(self.list_of("tribe"),)])
        self.assertIn('data-sort="tribe"', self.html("/"))   # it was shown, so it still is
        self.assertEqual(len(re.findall(r'data-sort="tribe"', self.html("/studenten"))), 1)

    def test_remembered_choices_keep_working(self):   # F6
        column, item = self.own_column(), self.item("David/Peter")
        db.set_setting(self.db_path, "filters_overview", json.dumps({"groep": f"kolom{column}", f"kolom{column}": str(item)}))
        db.set_setting(self.db_path, "overview_visible_columns", json.dumps({f"custom:{column}": False, "track": True}))
        db.set_setting(self.db_path, "compact_table_columns",
                       json.dumps({"on": ["levels", f"custom:{column}"], "order": [f"custom:{column}", "levels"]}))
        self.restart()
        stored = self.settings()
        self.assertEqual(json.loads(stored["filters_overview"]), {"groep": "tribe", "tribe": str(item)})
        self.assertEqual(json.loads(stored["overview_visible_columns"]), {"tribe": False, "track": True})
        self.assertEqual(json.loads(stored["compact_table_columns"]),
                         {"on": ["levels", "tribe"], "order": ["tribe", "levels"]})
        self.assertIn('<span class="group-title">David/Peter</span>', self.html("/"))

    def test_other_type_and_other_name_stay(self):
        text, other = self.own_column(kind="text"), self.new_column("WP", "Werkplek", "choice")
        self.restart()
        self.assertEqual(self.sql("SELECT id FROM custom_columns ORDER BY id"), [(text,), (other,)])

    def test_only_once(self):
        column = self.own_column()
        self.restart(adopt=False)   # made after the field existed: stays the user's own
        self.assertEqual(self.sql("SELECT id FROM custom_columns"), [(column,)])


if __name__ == "__main__":
    unittest.main()
