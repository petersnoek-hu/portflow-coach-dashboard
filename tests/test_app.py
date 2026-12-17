"""Tests for the shell (spec 002). Run with: python -m unittest"""

import re
import sqlite3
import sys
import tempfile
import time
import unittest
from contextlib import contextmanager
from pathlib import Path

from app import port_is_free
from dashboard import create_app
from dashboard.routes import PAGES


class ShellTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "data" / "test.sqlite3"
        self.app = create_app(self.db_path)
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    @contextmanager
    def db(self):
        """Open the test database, commit and always close it."""
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            with conn:
                yield conn
        finally:
            conn.close()


class TestPages(ShellTestCase):
    def test_database_is_created_without_guilds(self):  # F3; spec 018
        self.assertTrue(self.db_path.exists())
        with self.db() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM guilds").fetchone()[0], 0)
            self.assertIsNone(conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'professional_roles'").fetchone())
            conn.execute("INSERT INTO guilds (code, name, role_name) VALUES ('FE', 'Front-end gilde', 'Front-end developer')")
        create_app(self.db_path)  # a second start reuses the database and adds no guilds
        with self.db() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM guilds").fetchone()[0], 1)

    def test_every_page_loads_with_shell(self):  # F5, F7, F8, F9
        with self.db() as conn:  # a student, so Overzicht shows its placeholder (spec 004, F1)
            conn.execute("INSERT INTO students (name) VALUES ('Verzonnen Student')")
        for page in PAGES:
            with self.subTest(page=page["label"]):
                response = self.client.get(page["path"])
                html = response.get_data(as_text=True)
                self.assertEqual(response.status_code, 200)
                self.assertIn("portflow", html)
                self.assertIn("Niet verbonden", html)
                self.assertIn("Gebruiker", html)
                self.assertIn('aria-current="page"', html)
                self.assertRegex(html, rf'is-active"\s+href="{re.escape(page["path"])}"')
                if page["group"]:   # spec 002, F8: "Beheer ›" only for the pages in that group
                    self.assertRegex(html, rf'(?s)crumb-section">Beheer</span>.*?<h1 class="crumb-title">{page["title"]}</h1>')
                else:
                    self.assertNotIn("crumb-section", html)
                    self.assertIn(f'<h1 class="crumb-title">{page["title"]}</h1>', html)
                self.assertNotIn("page-info", html)
                if page["placeholder"]:
                    self.assertIn(page["placeholder"], html)

    def test_management_menu_group(self):  # F17
        html = self.client.get("/").get_data(as_text=True)
        group = re.search(r'<details class="nav-group"([^>]*)>(.*?)</details>', html, re.S)
        self.assertNotIn("open", group.group(1))
        self.assertIn("Beheer", group.group(2))
        order = re.findall(r'href="(/[a-z]+)"', group.group(2))
        self.assertEqual(order, ["/studenten", "/semesters", "/gildes", "/gildemeesters", "/coaches", "/projecten",
                                 "/kolommen", "/keuzelijsten"])
        outside = html.replace(group.group(0), "")
        for path in ("/", "/evaluaties", "/instellingen"):
            self.assertIn(f'href="{path}"', outside)
        html = self.client.get("/gildes").get_data(as_text=True)
        group = re.search(r'<details class="nav-group"([^>]*)>(.*?)</details>', html, re.S)
        self.assertIn("open", group.group(1))
        self.assertIn('aria-current="page"', group.group(2))

    def test_no_external_resources(self):  # F14
        html = self.client.get("/").get_data(as_text=True)
        css = (Path(self.app.static_folder) / "app.css").read_text()
        self.assertNotRegex(html, r'(src|href)="https?://')
        self.assertNotIn("http", css)

    def test_breadcrumb_follows_the_menu(self):  # spec 002, F8
        html = self.client.get("/semesters").get_data(as_text=True)
        self.assertIn('crumb-section">Beheer</span>', html)
        html = self.client.get("/instellingen").get_data(as_text=True)
        self.assertNotIn("Werkruimte</span>", html)
        self.assertNotIn("page-header", html)
        html = self.client.get("/").get_data(as_text=True)
        self.assertNotIn("crumb-date", html)        # no date and no greeting any more
        self.assertNotIn("Goedemiddag", html)

    def test_subpage_links_back_to_its_menu_page(self):  # spec 002, F8
        html = self.client.get("/projecten/nieuw").get_data(as_text=True)
        self.assertRegex(html, r'(?s)crumb-section">Beheer</span>.*?<a class="crumb-link" href="/projecten">Projecten</a>'
                               r'.*?<h1 class="crumb-title">Project toevoegen</h1>')

    def test_primary_button_in_toolbar_or_above_content(self):  # spec 002, F8
        with self.db() as conn:
            conn.execute("INSERT INTO students (name) VALUES ('Verzonnen Student')")
        html = self.client.get("/").get_data(as_text=True)
        self.assertRegex(html, r'(?s)id="table-filters".*?toolbar-action" href="/studenten/toevoegen">\+ Student toevoegen</a>\s*</form>')
        self.assertNotIn('class="page-actions"', html)
        html = self.client.get("/studenten").get_data(as_text=True)   # spec 027: in the management bar
        self.assertRegex(html, r'(?s)class="management-bar.*?href="/studenten/toevoegen">\+ Student toevoegen</a>')
        self.assertNotIn("toolbar-action", html)
        html = self.client.get("/projecten").get_data(as_text=True)   # no projects: no bar (spec 027, F4)
        self.assertRegex(html, r'class="page-actions"><a class="button button-primary" href="/projecten/nieuw">')

    def test_requests_from_other_hosts_or_sites_are_refused(self):
        self.assertEqual(self.client.get("/", headers={"Host": "evil.example"}).status_code, 400)
        response = self.client.post("/instellingen/demodata/laden", headers={"Origin": "https://evil.example"})
        self.assertEqual(response.status_code, 403)


class TestDemoData(ShellTestCase):
    def add_real_student(self):
        with self.db() as conn:
            conn.execute("INSERT INTO students (name, semester) VALUES ('Echte Student', 3)")

    def test_load_shows_counts_and_banner(self):  # F10, F12
        self.assertNotIn("Je bekijkt demodata", self.client.get("/").get_data(as_text=True))
        response = self.client.post("/instellingen/demodata/laden", follow_redirects=True)
        html = response.get_data(as_text=True)
        self.assertIn("Je bekijkt demodata", html)
        self.assertRegex(html, r"Studenten</th><td>\d+")
        self.assertRegex(html, r"Demodata laden\s*</button>")
        self.assertIn("disabled", html)

    def test_loading_twice_adds_nothing(self):  # F10
        self.client.post("/instellingen/demodata/laden")
        with self.db() as conn:
            before = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        self.client.post("/instellingen/demodata/laden")
        with self.db() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM students").fetchone()[0], before)

    def test_remove_asks_for_confirmation_first(self):  # F11
        self.client.post("/instellingen/demodata/laden")
        html = self.client.get("/instellingen?bevestig=demodata-verwijderen").get_data(as_text=True)
        self.assertIn("Alle demodata verwijderen?", html)
        self.assertIn("Annuleren", html)

    def test_remove_keeps_real_records(self):  # F11, F12
        self.add_real_student()
        with self.db() as conn:  # a real guild stays; the demo only removes the guilds it added
            conn.execute("INSERT INTO guilds (code, name, role_name) VALUES ('FE', 'Front-end gilde', 'Front-end developer')")
        self.client.post("/instellingen/demodata/laden")
        response = self.client.post("/instellingen/demodata/verwijderen", follow_redirects=True)
        self.assertNotIn("Je bekijkt demodata", response.get_data(as_text=True))
        with self.db() as conn:
            names = [row[0] for row in conn.execute("SELECT name FROM students")]
            for table in ("squads", "staff", "evaluations"):
                self.assertEqual(conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0], 0, table)
            self.assertEqual([r[0] for r in conn.execute("SELECT code FROM guilds")], ["FE"])
        self.assertEqual(names, ["Echte Student"])


class TestStart(unittest.TestCase):
    def test_port_in_use_is_detected(self):  # F4
        import socket

        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            sock.listen()
            self.assertFalse(port_is_free(sock.getsockname()[1]))

    def test_port_free_while_a_closed_connection_waits(self):  # spec 020, U8 (melding 2026-12-09)
        """The stopped dashboard closed an open tab's connection itself: that socket waits in
        TIME_WAIT, nothing listens, and the new version must be able to start."""
        import socket

        server = socket.socket()
        server.bind(("127.0.0.1", 0))
        server.listen()
        port = server.getsockname()[1]
        client = socket.create_connection(("127.0.0.1", port))
        connection, _ = server.accept()
        connection.close()   # the server closes first, so its side waits in TIME_WAIT
        server.close()
        time.sleep(0.2)
        client.close()
        self.assertTrue(port_is_free(port))

    def test_output_to_a_file_survives_windows_encoding(self):  # spec 020, U8 (melding 2026-12-07)
        """Started by the updater, output goes to dashboard.log; on Windows Python then writes cp1252,
        which has no '→'. Simulated here with PYTHONIOENCODING=cp1252."""
        import os
        import subprocess
        import sys

        root = Path(__file__).resolve().parent.parent
        with tempfile.TemporaryDirectory() as tmp:
            log_path = Path(tmp) / "dashboard.log"
            env = {key: value for key, value in os.environ.items() if key != "PYTHONUTF8"}
            env["PYTHONIOENCODING"] = "cp1252"
            code = ("from pathlib import Path; import sys, app; app.log_without_terminal(Path(sys.argv[1])); "
                    "print('  \\u2192 http://127.0.0.1:5050'); print('fout \\u2192', file=sys.stderr)")
            with open(log_path, "wb") as log:
                done = subprocess.run([sys.executable, "-c", code, tmp], cwd=root, env=env,
                                      stdout=log, stderr=log, timeout=60)
            output = log_path.read_bytes().decode("utf-8")
        self.assertEqual(done.returncode, 0, output)
        self.assertIn("  → http://127.0.0.1:5050", output)
        self.assertIn("fout →", output)

    def test_launcher_quit_signal_only_handled_for_the_macos_shortcut(self):   # spec 020, I4 (macOS 27)
        import app

        shortcut = {"__CFBundleIdentifier": app.LAUNCHER_BUNDLE_ID}
        self.assertFalse(app.survive_launcher_quit(environ={}, platform="darwin"))
        self.assertFalse(app.survive_launcher_quit(environ={"__CFBundleIdentifier": "com.apple.Terminal"},
                                                   platform="darwin"))
        self.assertFalse(app.survive_launcher_quit(environ=shortcut, platform="win32"))

    @unittest.skipIf(sys.platform == "win32", "SIGTERM alleen op macOS en Linux")
    def test_first_sigterm_after_shortcut_start_is_ignored(self):   # spec 020, I4 (melding 2026-12-09)
        """macOS 27 sends one SIGTERM when the shortcut script ends; later ones must still stop it."""
        import signal
        import subprocess
        import time

        root = Path(__file__).resolve().parent.parent
        code = ("import sys, time, app; app.LAUNCHER_QUIT_GRACE_S = 1.5; "
                "app.survive_launcher_quit(environ={'__CFBundleIdentifier': app.LAUNCHER_BUNDLE_ID}, "
                "platform='darwin'); print('klaar', flush=True); time.sleep(30)")
        process = subprocess.Popen([sys.executable, "-c", code], cwd=root, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE)
        try:
            self.assertEqual(process.stdout.readline().strip(), b"klaar")
            process.send_signal(signal.SIGTERM)   # within the grace period: ignored
            time.sleep(0.5)
            self.assertIsNone(process.poll())
            time.sleep(1.5)
            process.send_signal(signal.SIGTERM)   # after it: stops as before
            self.assertEqual(process.wait(timeout=10), -signal.SIGTERM)
            self.assertIn(b"genegeerd", process.stderr.read())
        finally:
            if process.poll() is None:
                process.kill()
            process.stdout.close()
            process.stderr.close()


if __name__ == "__main__":
    unittest.main()
