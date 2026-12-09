"""Spec 045: choosing the browser that logs in and the one that shows the dashboard."""

import json
import tempfile
import threading
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

from dashboard import browsers, create_app, db, firefox_login
from dashboard.browsers import AUTO, OS_DEFAULT, SAME_AS_LOGIN, resolve_dashboard, resolve_login
from dashboard.portflow_connection import PortflowConnection, State
from dashboard.portflow_login import CaptureResult, LoginError
from dashboard.portflow_token import TokenStore
from tests.test_portflow import FakeApi, FakeBrowser, make_token

NOW = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)


class ResolveLoginTest(unittest.TestCase):
    def test_automatic_takes_chrome_then_edge_then_firefox(self):   # F1
        self.assertEqual(resolve_login(AUTO, ["chrome", "firefox"]).browser, "chrome")
        self.assertEqual(resolve_login(None, ["firefox", "edge"]).browser, "edge")
        self.assertEqual(resolve_login(AUTO, ["firefox"]).browser, "firefox")

    def test_automatic_moves_on_without_a_message(self):   # F1: Chrome removed -> Firefox
        choice = resolve_login(AUTO, ["firefox"])
        self.assertEqual((choice.browser, choice.message), ("firefox", None))

    def test_no_login_browser_at_all(self):   # F9
        choice = resolve_login(AUTO, [])
        self.assertIsNone(choice.browser)
        self.assertIn("Installeer Chrome, Edge of Firefox", choice.message)

    def test_fixed_choice_that_is_missing_gives_a_message_not_another_browser(self):   # F9
        choice = resolve_login("firefox", ["chrome", "edge"])
        self.assertIsNone(choice.browser)
        self.assertEqual(choice.message, "Firefox is niet gevonden. Kies een andere browser in "
                                         "Instellingen › Browsers, of plak een token.")

    def test_fixed_choice_that_is_there(self):
        self.assertEqual(resolve_login("edge", ["chrome", "edge"]).browser, "edge")


class ResolveDashboardTest(unittest.TestCase):
    def installed(self, *ids):
        return lambda browser: browser in ids

    def test_default_browser(self):   # F2
        self.assertEqual(resolve_dashboard(OS_DEFAULT, AUTO, self.installed(), []), browsers.DashboardChoice(None, None))
        self.assertEqual(resolve_dashboard(None, AUTO, self.installed(), []), browsers.DashboardChoice(None, None))

    def test_chosen_browser(self):   # F10
        self.assertEqual(resolve_dashboard("firefox", AUTO, self.installed("firefox"), []).browser, "firefox")

    def test_missing_browser_opens_the_default_with_its_name(self):   # F10
        choice = resolve_dashboard("firefox", AUTO, self.installed("safari"), [])
        self.assertEqual((choice.browser, choice.missing), (None, "Firefox"))

    def test_same_as_login(self):   # F2
        self.assertEqual(resolve_dashboard(SAME_AS_LOGIN, AUTO, self.installed(), ["edge", "firefox"]).browser, "edge")
        self.assertEqual(resolve_dashboard(SAME_AS_LOGIN, "firefox", self.installed(), ["firefox"]).browser, "firefox")

    def test_same_as_login_when_the_login_browser_is_missing(self):
        self.assertEqual(resolve_dashboard(SAME_AS_LOGIN, "firefox", self.installed(), ["chrome"]).missing, "Firefox")
        self.assertEqual(resolve_dashboard(SAME_AS_LOGIN, AUTO, self.installed(), []), browsers.DashboardChoice(None, None))

    def test_other_browser_by_path(self):   # F2: browsers the operating system knows
        with tempfile.TemporaryDirectory() as folder:
            app = Path(folder) / "Brave Browser.app"
            app.mkdir()
            self.assertTrue(browsers.is_installed("app:" + str(app)))
            self.assertEqual(browsers.name_of("app:" + str(app)), "Brave Browser")
        self.assertFalse(browsers.is_installed("app:" + str(app)))


class FindBrowsersTest(unittest.TestCase):
    def test_registered_browsers_known_ones_first(self):   # F2
        with mock.patch.object(browsers, "known_path", return_value=None):
            found = browsers.installed_browsers("Windows", registered=lambda: [
                ("Vivaldi", r"C:\Vivaldi\vivaldi.exe"), ("Mozilla Firefox", r"C:\Firefox\firefox.exe"),
                ("Google Chrome", r"C:\Chrome\chrome.exe")])
        self.assertEqual([b.id for b in found], ["chrome", "firefox", "app:C:\\Vivaldi\\vivaldi.exe"])
        self.assertEqual(found[2].name, "Vivaldi")

    def test_known_path_wins_and_no_doubles(self):
        def known(browser_id, system=None):
            return Path("/Applications/Firefox.app") if browser_id == "firefox" else None

        with mock.patch.object(browsers, "known_path", known):
            found = browsers.installed_browsers("Darwin", registered=lambda: [
                "/Applications/Firefox.app", "/System/Applications/Safari.app"])
        self.assertEqual([(b.id, b.path) for b in found],
                         [("safari", "/System/Applications/Safari.app"),
                          ("firefox", str(Path("/Applications/Firefox.app")))])   # Windows writes \


class LinuxBrowsersTest(unittest.TestCase):
    def test_known_browsers_on_path(self):   # Linux: Chrome, Edge and Firefox from PATH
        with tempfile.TemporaryDirectory() as folder:
            chrome, firefox = Path(folder) / "google-chrome", Path(folder) / "firefox"
            chrome.touch()
            firefox.touch()
            programs = {"google-chrome": chrome, "firefox": firefox}

            def which(name):
                return str(programs[name]) if name in programs else None

            with mock.patch.object(browsers.shutil, "which", which), \
                 mock.patch.object(browsers, "LINUX_PATHS", {}), \
                 mock.patch.object(browsers.platform, "system", return_value="Linux"):
                self.assertEqual(browsers.known_path("chrome", "Linux"), chrome)
                self.assertEqual(browsers.known_path("firefox", "Linux"), firefox)
                self.assertIsNone(browsers.known_path("edge", "Linux"))
                self.assertEqual(browsers.installed_login_ids(), ["chrome", "firefox"])
                self.assertEqual(browsers.firefox_executable(), firefox)

    def test_usual_install_folder_as_fallback(self):
        with tempfile.TemporaryDirectory() as folder:
            firefox = Path(folder) / "firefox"
            firefox.touch()
            with mock.patch.object(browsers.shutil, "which", lambda name: None), \
                 mock.patch.object(browsers, "LINUX_PATHS", {"firefox": (str(firefox),)}):
                self.assertEqual(browsers.known_path("firefox", "Linux"), firefox)

    def test_registered_browsers_from_desktop_entries(self):   # F2
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            firefox, brave = directory / "firefox", directory / "brave"
            firefox.touch()
            brave.touch()
            (directory / "firefox.desktop").write_text(
                "[Desktop Entry]\nName=Firefox\nExec=firefox %u\nMimeType=text/html;x-scheme-handler/http;\n")
            (directory / "brave.desktop").write_text(
                f"[Desktop Entry]\nName=Brave Browser\nExec={brave} %u\nCategories=Network;WebBrowser;\n")
            (directory / "hidden.desktop").write_text(
                f"[Desktop Entry]\nName=Hidden\nExec={brave}\nNoDisplay=true\nMimeType=x-scheme-handler/http;\n")
            (directory / "terminal.desktop").write_text(
                f"[Desktop Entry]\nName=Terminal\nExec=env BROWSER=1 {brave}\nMimeType=x-scheme-handler/http;\n")

            with mock.patch.object(browsers.shutil, "which",
                                   lambda name: str(firefox) if name == "firefox" else None), \
                 mock.patch.object(browsers, "known_path", return_value=None), \
                 mock.patch.object(browsers, "_linux_desktop_dirs", return_value=[directory]):
                found = browsers.installed_browsers("Linux")
            self.assertEqual([b.id for b in found], ["firefox", "app:" + str(brave)])
            self.assertEqual(found[1].name, "Brave Browser")


class SettingsAndInstallerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.database = str(Path(self.tmp.name) / "dashboard.sqlite3")
        db.init_db(self.database)
        self.file = Path(self.tmp.name) / browsers.INSTALLER_FILE

    def tearDown(self):
        self.tmp.cleanup()

    def test_defaults(self):   # F5
        self.assertEqual(browsers.login_setting(self.database), AUTO)
        self.assertEqual(browsers.dashboard_setting(self.database), OS_DEFAULT)

    def test_no_database_yet_gives_defaults(self):   # a second click before the first start
        self.assertEqual(browsers.dashboard_setting(str(Path(self.tmp.name) / "nothing.sqlite3")), OS_DEFAULT)

    def test_installer_answers_are_taken_over_once(self):   # F3
        self.file.write_text(json.dumps({"login_browser": "firefox", "dashboard_browser": "safari"}))
        browsers.import_installer_choice(self.database)
        self.assertEqual(browsers.login_setting(self.database), "firefox")
        self.assertEqual(browsers.dashboard_setting(self.database), "safari")
        self.assertFalse(self.file.exists())

    def test_installer_answers_do_not_overwrite_a_choice(self):   # F4
        browsers.save(self.database, "edge", "chrome")
        self.file.write_text(json.dumps({"login_browser": "firefox", "dashboard_browser": "safari"}))
        browsers.import_installer_choice(self.database)
        self.assertEqual(browsers.login_setting(self.database), "edge")
        self.assertFalse(self.file.exists())

    def test_wrong_installer_answers_give_the_defaults(self):
        self.file.write_text("{not json")
        browsers.import_installer_choice(self.database)
        self.assertEqual(browsers.login_setting(self.database), AUTO)

    def test_only_valid_choices_are_saved(self):
        self.assertFalse(browsers.save(self.database, "safari", OS_DEFAULT))   # Safari cannot log in
        self.assertFalse(browsers.save(self.database, AUTO, "app:"))
        self.assertTrue(browsers.save(self.database, AUTO, "app:/Applications/Arc.app"))


class ConnectionBrowserTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.database = str(Path(self.tmp.name) / "test.sqlite3")
        db.init_db(self.database)
        self.browser = FakeBrowser()
        self.installed = ["chrome", "firefox"]
        self.api = FakeApi()
        self.token = make_token(NOW.replace(hour=20))
        self.api.valid.add(self.token)
        self.conn = PortflowConnection(
            self.database, TokenStore(self.database), Path(self.tmp.name) / "browser-profile",
            capture=self.browser, api=self.api, now=lambda: NOW, spawn=lambda work: work(),
            login_browsers=lambda: self.installed)

    def tearDown(self):
        self.tmp.cleanup()

    def test_login_with_the_chosen_browser_and_its_own_profile(self):   # F6
        browsers.save(self.database, "firefox", OS_DEFAULT)
        self.browser.script = [CaptureResult(self.token, "23588")]
        self.conn.connect()
        self.assertEqual(self.browser.browsers, [("firefox", "browser-profile-firefox")])
        self.assertEqual(self.conn.state, State.CONNECTED)

    def test_chrome_keeps_its_profile(self):
        self.browser.script = [CaptureResult(self.token, "23588")]
        self.conn.connect()
        self.assertEqual(self.browser.browsers, [("chrome", "browser-profile")])

    def test_missing_login_browser_opens_nothing(self):   # F9
        browsers.save(self.database, "edge", OS_DEFAULT)
        self.conn.connect()
        self.assertEqual(self.browser.calls, [])
        self.assertEqual(self.conn.state, State.DISCONNECTED)
        self.assertIn("Edge is niet gevonden", self.conn.message)

    def test_texts_name_the_browser(self):   # F8
        browsers.save(self.database, "firefox", OS_DEFAULT)
        self.conn.state = State.LOGGING_IN
        self.assertEqual(self.conn.status()["sub"], "Log in in het Firefox-venster")
        self.installed = []
        self.assertEqual(self.conn.status()["browser"], "browser")


class SettingsPageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.app = create_app(Path(self.tmp.name) / "dashboard.sqlite3")
        self.database = self.app.config["DATABASE"]
        self.app.extensions["portflow"].login_browsers = lambda: ["chrome", "firefox"]
        self.app.config["INSTALLED_BROWSERS"] = lambda: [
            browsers.Browser("safari", "Safari", "/Applications/Safari.app"),
            browsers.Browser("firefox", "Firefox", "/Applications/Firefox.app"),
            browsers.Browser("app:/Applications/Arc.app", "Arc", "/Applications/Arc.app")]
        self.opened = []
        self.app.config["OPEN_BROWSER"] = lambda url, browser: self.opened.append((url, browser))
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def test_card_shows_the_choices(self):   # F11
        html = self.client.get("/instellingen").get_data(as_text=True)
        self.assertIn('<option value="auto" selected>Automatisch (nu: Chrome)</option>', html)
        self.assertIn('<option value="firefox">Firefox</option>', html)
        self.assertNotIn('<option value="edge">', html)
        self.assertIn('<option value="app:/Applications/Arc.app" data-open="Arc">Arc</option>', html)
        self.assertIn("Nu openen in de standaardbrowser", html)
        self.assertIn("Er opent een Chrome-venster", html)   # F8

    def test_logging_in_says_where_to_look(self):   # spec 003, F19
        self.app.extensions["portflow"].state = State.LOGGING_IN
        with mock.patch("dashboard.portflow_connection.platform.system", return_value="Windows"):
            html = self.client.get("/instellingen").get_data(as_text=True)
        self.assertIn("Log in in het Chrome-venster. Zie je het niet? Kijk in de taakbalk.", html)   # panel
        self.assertIn('title="Portflow: Inloggen…, Log in in het Chrome-venster. Zie je het niet? Kijk in de taakbalk."',
                      html)                                                                       # top bar
        self.assertIn('<span class="status-sub">Log in in het Chrome-venster</span>', html)   # short

    def test_save_and_open_now(self):   # F11
        with mock.patch.object(browsers, "is_installed", lambda b: b == "firefox"):
            self.client.post("/instellingen/browsers", data={"login_browser": "firefox", "dashboard_browser": "firefox",
                                                             "openen": "1"})
            html = self.client.get("/instellingen?browsers=geopend").get_data(as_text=True)
        self.assertEqual(browsers.login_setting(self.database), "firefox")
        self.assertEqual(self.opened, [("http://localhost/instellingen", "firefox")])
        self.assertIn("Opgeslagen en geopend in Firefox", html)
        self.assertIn("Er opent een Firefox-venster", html)

    def test_invalid_choice_is_refused(self):
        response = self.client.post("/instellingen/browsers", data={"login_browser": "safari", "dashboard_browser": OS_DEFAULT})
        self.assertEqual(response.status_code, 400)

    def test_missing_choices_stay_visible_and_the_banner_shows(self):   # F10, F11
        browsers.save(self.database, "edge", "app:/Applications/Gone.app")
        html = self.client.get("/").get_data(as_text=True)
        self.assertIn("Gone is niet gevonden, daarom staat het dashboard in je standaardbrowser.", html)
        html = self.client.get("/instellingen").get_data(as_text=True)
        self.assertIn('<option value="edge" selected>Edge (niet gevonden)</option>', html)
        self.assertIn("Gone (niet gevonden)", html)


# Firefox through WebDriver BiDi (F7) ---------------------------------------------------------


class FakeProcess:
    pid = 4242

    def __init__(self):
        self.killed = False

    def poll(self):
        return None

    def wait(self, timeout=None):
        return 0

    def kill(self):
        self.killed = True


class FakeFirefox:
    """A WebDriver BiDi endpoint: answers commands and sends the events of a Portflow page."""

    def __init__(self, token="good", close_window=False):
        self.token = token
        self.close_window = close_window
        self.queue = []
        self.sent = []
        self.navigated = False

    def send(self, raw):
        message = json.loads(raw)
        self.sent.append(message["method"])
        result = {}
        if message["method"] == "browsingContext.getTree":
            result = {"contexts": [] if self.close_window and self.navigated else [
                {"context": "tab", "url": "https://canvas.hu.nl/x", "children": [
                    {"context": "frame", "url": "https://portfolio.drieam.app/p", "children": []}]}]}
        elif message["method"] == "script.callFunction":
            result = {"type": "success", "result": {"type": "string", "value": "23588"}}
        self.queue.append({"type": "success", "id": message["id"], "result": result})
        if message["method"] == "browsingContext.navigate":
            self.navigated = True
            if self.close_window:
                self.queue.append({"type": "event", "method": "browsingContext.contextDestroyed",
                                   "params": {"context": "tab", "parent": None}})
            else:
                self.queue.append(self.request("https://canvas.hu.nl/api/v1/x", "Bearer other"))
                self.queue.append(self.request("https://portfolio.drieam.app/api/v1/capabilities", "Bearer " + self.token))

    @staticmethod
    def request(url, auth):
        return {"type": "event", "method": "network.beforeRequestSent", "params": {"request": {
            "url": url, "headers": [{"name": "Authorization", "value": {"type": "string", "value": auth}}]}}}

    def recv(self):
        import websocket

        if not self.queue:
            raise websocket.WebSocketTimeoutException()
        return json.dumps(self.queue.pop(0))

    def close(self):
        pass


class FirefoxLoginTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.profile = Path(self.tmp.name) / "browser-profile-firefox"
        self.commands = []
        self.forward = []

    def tearDown(self):
        self.tmp.cleanup()

    def capture(self, firefox, timeout_s=2, headless=False):
        def start(command, **kwargs):
            self.commands.append(command)
            return FakeProcess()

        return firefox_login.capture_token(
            "https://canvas.hu.nl/tool", self.profile, headless=headless, timeout_s=timeout_s,
            validate=lambda token: token == "good", cancel=threading.Event(),
            executable=Path("/fake/firefox"), connect=lambda url: firefox, start=start,
            bring_forward=lambda **kwargs: self.forward.append(kwargs))

    def test_window_comes_to_the_front(self):   # spec 003, F18
        self.capture(FakeFirefox())
        self.assertEqual(len(self.forward), 1)
        self.assertEqual(self.forward[0]["pid"](), 4242)        # the Firefox that was started
        self.assertTrue(self.forward[0]["stop"].is_set())       # stops looking once logging in ends

    def test_headless_does_not_come_to_the_front(self):   # spec 003, F18
        self.capture(FakeFirefox(), headless=True)
        self.assertEqual(self.forward, [])

    def test_token_and_portfolio_id(self):
        firefox = FakeFirefox()
        result = self.capture(firefox)
        self.assertEqual((result.token, result.portfolio_id), ("good", "23588"))
        self.assertEqual(firefox.sent[:4], ["session.new", "session.subscribe", "browsingContext.getTree",
                                            "browsingContext.navigate"])
        self.assertEqual(firefox.sent[-1], "browser.close")
        command = self.commands[0]
        self.assertIn("--remote-debugging-port", command)
        self.assertEqual(command[command.index("--profile") + 1], str(self.profile))
        self.assertIn("--no-remote", command)
        self.assertIn('user_pref("browser.aboutwelcome.enabled", false);', (self.profile / "user.js").read_text())

    def test_invalid_token_times_out(self):
        with self.assertRaises(LoginError) as caught:
            self.capture(FakeFirefox(token="bad"), timeout_s=0.5)
        self.assertEqual(caught.exception.kind, "timeout")

    def test_closing_the_window_stops(self):   # spec 003, F4
        with self.assertRaises(LoginError) as caught:
            self.capture(FakeFirefox(close_window=True))
        self.assertEqual(caught.exception.kind, "closed")

    def test_missing_firefox(self):
        with mock.patch.object(browsers, "firefox_executable", return_value=None):
            with self.assertRaises(LoginError) as caught:
                firefox_login.capture_token("https://x", self.profile, headless=True, timeout_s=1,
                                            validate=lambda t: True, cancel=threading.Event())
        self.assertEqual(caught.exception.kind, "browser_missing")

    def test_bearer_token_only_from_portflow_hosts(self):
        self.assertEqual(firefox_login.bearer_token(FakeFirefox.request("https://portfolio.drieam.app/a", "Bearer t")), "t")
        self.assertIsNone(firefox_login.bearer_token(FakeFirefox.request("https://evil.example/a", "Bearer t")))


if __name__ == "__main__":
    unittest.main()
