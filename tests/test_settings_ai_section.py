"""Tests for spec 050: Instellingen does not wait for Ollama; the section AI-overzicht follows separately.
A fake Ollama; invented names."""

import unittest
from unittest import mock

from dashboard import ai_log, ollama
from tests.test_ai_advice import AdviceCase, FakeOllama


class TestSettingsSection(AdviceCase):
    def test_settings_do_not_ask_ollama(self):   # F1
        with mock.patch.object(ollama, "version", side_effect=AssertionError("Instellingen vroeg Ollama")), \
                mock.patch.object(ollama, "models", side_effect=AssertionError("Instellingen vroeg Ollama")):
            response = self.client.get("/instellingen")
        html = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn('<details class="card setting" id="ai-advies">', html)   # spec 053
        self.assertIn('data-load-fragment="/instellingen/ollama"', html)
        self.assertIn("Ollama controleren…", html)
        self.assertNotIn("AI-overzicht instellen", html)   # the content follows separately
        self.assertEqual(ai_log.recent(self.conn), [])  # F4: no check yet, so no line

    def test_saved_message_goes_along(self):   # F2
        html = self.client.get("/instellingen?model=ok").get_data(as_text=True)
        self.assertIn('data-load-fragment="/instellingen/ollama?model=ok"', html)
        html = self.client.get("/instellingen?laptop=ok").get_data(as_text=True)
        self.assertIn('data-load-fragment="/instellingen/ollama?laptop=ok"', html)

    def test_acceptance_ollama_stopped(self):   # F1, F4
        with FakeOllama(running=False):
            html = self.client.get("/instellingen/ollama").get_data(as_text=True)
        self.assertIn("Ollama is niet gevonden op deze laptop.", html)
        self.assertIn("AI-overzicht instellen", html)
        self.assertIn('id="ai-logboek"', html)   # spec 042: the log is part of the section
        self.assertEqual([(r["topic"], r["ok"]) for r in ai_log.recent(self.conn)], [("Ollama", False)])

    def test_acceptance_ollama_running(self):   # F1, F2
        with FakeOllama():
            html = self.client.get("/instellingen/ollama").get_data(as_text=True)
        self.assertIn(f"model <strong>{ollama.DEFAULT_MODEL}</strong> is geïnstalleerd", html)
        for part in ("Standaardmodel", "Modellen downloaden", 'id="ai-laptop"', "data-cores-output",
                     "data-pull-status", "data-copy-log"):
            self.assertIn(part, html)
        self.assertTrue(html.lstrip().startswith("<div class=\"ai-status\">"))   # one piece for app.js
        self.assertNotIn("<html", html)


if __name__ == "__main__":
    unittest.main()
