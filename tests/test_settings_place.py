"""Tests for spec 069: choosing where the menu item Instellingen is. Run with: python -m unittest"""

from dashboard import db, reset
from tests.test_app import ShellTestCase


def part(html: str, start: str, end: str) -> str:
    return html[html.index(start):html.index(end, html.index(start))]


class TestSettingsPlace(ShellTestCase):
    def html(self, path="/"):
        return self.client.get(path).get_data(as_text=True)

    def places(self, path="/"):
        """(in the sidebar, in the user menu)"""
        html = self.html(path)
        sidebar = part(html, '<aside class="sidebar">', "</aside>")
        topbar = part(html, '<header class="topbar">', "</header>")
        return 'href="/instellingen"' in sidebar, 'href="/instellingen"' in topbar

    def choose(self, place):
        return self.client.post("/instellingen/menu", data={"plek": place})

    def test_default_is_the_user_menu(self):   # F1 acceptance
        self.assertEqual(self.places(), (False, True))

    def test_each_choice(self):   # F2, F3
        for place, expected in (("links", (True, False)), ("allebei", (True, True)), ("rechtsboven", (False, True))):
            with self.subTest(place=place):
                response = self.choose(place)
                self.assertTrue(response.headers["Location"].endswith("/instellingen?menu=ok#menu"))
                self.assertEqual(self.places(), expected)

    def test_sidebar_item_after_beheer_and_marked(self):   # F2
        self.choose("links")
        html = self.html("/instellingen")
        sidebar = part(html, '<aside class="sidebar">', "</aside>")
        self.assertLess(sidebar.index("Keuzelijsten"), sidebar.index('href="/instellingen"'))
        self.assertRegex(sidebar, r'class="nav-item is-active"[^>]*href="/instellingen"|href="/instellingen"[^>]*class="nav-item is-active"')
        self.assertIn('title="Instellingen"', sidebar)   # for the collapsed sidebar (spec 061)

    def test_unknown_value_keeps_the_choice(self):   # F5
        self.choose("links")
        self.choose("nergens")
        self.assertEqual(self.places(), (True, False))
        db.set_setting(self.db_path, db.S_SETTINGS_PLACE, "kapot")
        self.assertEqual(self.places(), (False, True))

    def test_section_and_summary(self):   # F1, F4
        self.choose("allebei")
        html = self.html("/instellingen?menu=ok")
        self.assertIn('<details class="card setting" id="menu" open>', html)
        self.assertIn("Instellingen allebei", html)
        self.assertIn("Positie van menuitem Instellingen", html)
        self.assertIn('value="allebei" checked', html)
        self.assertIn("✓ Opgeslagen", part(html, 'id="menu"', "</details>"))

    def test_reset_brings_back_the_default(self):   # F6
        self.choose("links")
        self.assertNotIn(db.S_SETTINGS_PLACE, reset.KEPT_SETTINGS)
        reset.reset_all(self.app)
        self.assertEqual(self.places(), (False, True))
