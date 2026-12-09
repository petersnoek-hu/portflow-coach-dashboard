"""Spec 070: the evaluation page opens without waiting for Ollama; the tab AI-overzicht follows."""

import unittest
from unittest import mock

from dashboard import ai_log, ollama
from tests.test_ai_advice import AdviceCase, FakeOllama


class TestEvaluationPageWithoutWaiting(AdviceCase):
    def count_ollama(self):
        """Counts every request the dashboard sends to Ollama (a stopped Ollama refuses each one)."""
        calls = []
        original = ollama._request

        def request(url, path, *args, **kwargs):
            calls.append(path)
            return original(url, path, *args, **kwargs)
        patcher = mock.patch.object(ollama, "_request", request)
        patcher.start()
        self.addCleanup(patcher.stop)
        return calls

    def test_page_does_not_ask_ollama(self):   # F1
        calls = self.count_ollama()
        html = self.page().get_data(as_text=True)
        self.assertEqual(calls, [])
        self.assertIn('data-load-fragment="/evaluaties/70/advies"', html)
        self.assertIn('data-load-error="Het AI-overzicht kon niet worden geladen."', html)   # F4
        self.assertIn('<p class="muted">AI-overzicht laden…</p>', html)
        self.assertIn('data-tab="ai-advies">AI-overzicht</button>', html)
        self.assertNotIn('id="ai-advies"', html)   # the card itself comes with the tab

    def test_tab_asks_a_stopped_ollama_once(self):   # F1, F3
        calls = self.count_ollama()
        html = self.card().get_data(as_text=True)
        self.assertEqual(calls, ["/api/version"])
        self.assertIn('id="ai-advies"', html)
        self.assertIn("Er is nog geen AI ingesteld (Ollama is niet gevonden op deze laptop).", html)

    def test_tab_asks_a_running_ollama_for_the_models_once(self):   # F3
        with FakeOllama() as fake:
            asked = []
            original = fake.models
            with mock.patch.object(ollama, "models", lambda url: asked.append(url) or original(url)):
                html = self.card().get_data(as_text=True)
        self.assertEqual(len(asked), 1)
        self.assertRegex(html, rf'<option value="lokaal:{ollama.DEFAULT_MODEL}"\s+selected>')   # the choice (spec 040, F14)
        self.assertNotIn("Er is nog geen AI ingesteld", html)                                    # and the state (F10)

    def test_one_log_line_per_opened_evaluation(self):   # F5
        self.page()
        self.card()
        self.page()
        self.card()
        lines = [r for r in ai_log.recent(self.conn) if r["topic"] == "Ollama"]
        self.assertEqual(len(lines), 1)
        self.assertEqual(lines[0]["times"], 2)


if __name__ == "__main__":
    unittest.main()
