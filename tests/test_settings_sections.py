"""Tests for spec 053: Instellingen in groups of sections that fold open and shut. Invented data."""

import re
import unittest
from types import SimpleNamespace
from unittest import mock

from dashboard import browsers
from dashboard.routes import demo_summary, settings_sections
from tests.test_ai_advice import AdviceCase, FakeOllama
from tests.test_app import ShellTestCase

ORDER = [("Verbinding", ["portflow-koppeling", "browsers"]),
         ("Weergave", ["kleuren", "semesterperiode", "overzicht", "evaluaties", "notities", "aanwezigheid", "menu"]),   # notities: spec 058, F16; aanwezigheid: spec 071; evaluaties: spec 065; overzicht: spec 066; menu: spec 069
         ("AI", ["ai-advies"]),
         ("Onderhoud", ["versie", "data", "demodata", "alles-verwijderen"])]


def sections_in(html: str) -> dict:
    """{id: (is open, says "Actie nodig")} of the sections of Instellingen."""
    found = {}
    for match in re.finditer(r'<details class="card setting([^"]*)" id="([^"]+)"( open)?>', html):
        found[match.group(2)] = (bool(match.group(3)), "needs-action" in match.group(1))
    return found


class TestSettingsPage(ShellTestCase):
    def page(self, query=""):
        return self.client.get("/instellingen" + query).get_data(as_text=True)

    def test_groups_and_order(self):   # F5
        html = self.page()
        groups = re.findall(r'<p class="eyebrow settings-eyebrow">([^<]+)</p>', html)
        self.assertEqual(groups, [name for name, _ in ORDER])
        self.assertEqual(list(sections_in(html)), [key for _, keys in ORDER for key in keys])

    def test_closed_unless_action_needed(self):   # F2, F8: a fresh dashboard is not connected
        found = sections_in(self.page())
        self.assertEqual({key for key, (is_open, _) in found.items() if is_open}, {"portflow-koppeling"})
        self.assertEqual({key for key, (_, attention) in found.items() if attention}, {"portflow-koppeling"})
        self.assertIn('Portflow-koppeling <span class="attention">Actie nodig</span>', self.page())

    def test_newer_version_needs_action(self):   # F8
        updater = self.app.extensions["updater"]
        with mock.patch.object(updater, "available", return_value={"version": "9.9.9"}):
            html = self.page()
        self.assertEqual(sections_in(html)["versie"], (True, True))
        self.assertIn("Versie 9.9.9 is beschikbaar (je hebt", html)

    def test_missing_browser_needs_action(self):   # F8
        with mock.patch.object(browsers, "dashboard_choice", return_value=SimpleNamespace(missing="Firefox", browser=None)):
            html = self.page()
        self.assertEqual(sections_in(html)["browsers"], (True, True))
        self.assertIn("Firefox is niet gevonden · dashboard in de standaardbrowser", html)

    def test_semester_not_saved_is_no_action(self):   # F8, F4
        html = self.page()
        self.assertEqual(sections_in(html)["semesterperiode"], (False, False))
        self.assertRegex(html, r"\d+ \w+ \d{4} – \d+ \w+ \d{4} · nog niet opgeslagen")

    def test_pointed_section_is_open(self):   # F9
        for query, key in [("?bevestig=verbinding-verbreken", "portflow-koppeling"), ("?browsers=opgeslagen", "browsers"),
                           ("?kleuren=ok", "kleuren"), ("?kleuren_ingediend=ok", "kleuren"),
                           ("?fout=Einddatum+voor+begindatum", "semesterperiode"), ("?laptop=ok", "ai-advies"),
                           ("?model=ok", "ai-advies"), ("?versie=actueel", "versie"),
                           ("?bevestig=alles-verwijderen", "alles-verwijderen"), ("?reset_fout=x", "alles-verwijderen")]:
            with self.subTest(query=query):
                self.assertTrue(sections_in(self.page(query))[key][0])
        self.assertIn('<details class="subsetting" id="kleuren-ingediend" open>', self.page("?kleuren_ingediend=ok"))
        self.assertIn('<details class="subsetting" id="kleuren-ingediend">', self.page())

    def test_demo_data_section(self):   # F4, F9
        self.assertIn("Niet geladen", self.page())
        response = self.client.post("/instellingen/demodata/laden")
        self.assertTrue(response.headers["Location"].endswith("/instellingen#demodata"))
        html = self.page()
        self.assertRegex(html, r"Geladen: \d+ studenten, \d+ squads, \d+ evaluaties")
        self.assertIn('href="/instellingen#demodata">Naar Instellingen</a>', self.client.get("/").get_data(as_text=True))
        self.assertTrue(sections_in(self.page("?bevestig=demodata-verwijderen"))["demodata"][0])
        response = self.client.post("/instellingen/demodata/verwijderen")
        self.assertTrue(response.headers["Location"].endswith("/instellingen#demodata"))

    def test_portflow_redirects_have_anchor(self):   # F9
        response = self.client.post("/portflow/instellingen", data={"canvas_url": "https://canvas.example/tool"})
        self.assertTrue(response.headers["Location"].endswith("/instellingen#portflow-koppeling"))
        response = self.client.post("/portflow/verbreken")
        self.assertTrue(response.headers["Location"].endswith("/instellingen#portflow-koppeling"))

    def test_summaries_and_toolbar(self):   # F4, F6
        html = self.page()
        self.assertIn("Niet verbonden", re.search(r'id="portflow-koppeling".*?</summary>', html, re.S).group(0))
        self.assertIn("Inloggen met ", html)
        self.assertIn('<span class="summary-samples">', html)
        self.assertIn("Database, browserprofielen, reservekopieën en logbestand", html)
        self.assertIn("Zet het dashboard terug in de begintoestand", html)
        self.assertIn("Ollama controleren…</span>", html)   # filled in by app.js from the fragment
        self.assertIn('data-settings-all="open">Alles openklappen', html)
        self.assertIn('data-settings-all="close">Alles dichtklappen', html)
        self.assertNotIn("van 9 open", html)


class TestSettingsSectionsRule(unittest.TestCase):   # F8, F9
    def test_portflow_states(self):
        for state, attention in [("expired", True), ("needs_login", True), ("disconnected", True),
                                 ("connected", False), ("logging_in", False), ("refreshing", False)]:
            with self.subTest(state=state):
                result = settings_sections({}, state, None, None)
                self.assertEqual("portflow-koppeling" in result["attention"], attention)
                self.assertEqual(result["open"], result["attention"])

    def test_nothing_pointed_nothing_open(self):   # F2
        self.assertEqual(settings_sections({}, "connected", None, None), {"open": set(), "attention": set()})

    def test_demo_summary(self):
        counts = [("Studenten", 12), ("Squads", 3), ("Coaches en gildemeesters", 4), ("Evaluaties", 40),
                  ("Gildes", "gebruikt je bestaande 5")]
        self.assertEqual(demo_summary(counts), "12 studenten, 3 squads, 40 evaluaties")


class TestAiSection(AdviceCase):   # F4, F7
    def test_fragment_parts_fold(self):
        with FakeOllama():
            html = self.client.get("/instellingen/ollama").get_data(as_text=True)
        self.assertIn("<span hidden data-setting-summary><span class=\"ai-ok\">✓</span> Ollama draait · standaardmodel", html)
        self.assertIn('<details class="subsetting">\n  <summary><span class="sub-chevron" aria-hidden="true">›</span><h3>Modellen downloaden</h3>', html)
        self.assertIn('<details class="subsetting" id="ai-laptop">', html)
        with FakeOllama():
            html = self.client.get("/instellingen/ollama?laptop=ok").get_data(as_text=True)
        self.assertIn('<details class="subsetting" id="ai-laptop" open>', html)

    def test_summary_without_ollama(self):
        with FakeOllama(running=False):
            html = self.client.get("/instellingen/ollama").get_data(as_text=True)
        self.assertIn("data-setting-summary>Ollama is niet gevonden op deze laptop</span>", html)


if __name__ == "__main__":
    unittest.main()
