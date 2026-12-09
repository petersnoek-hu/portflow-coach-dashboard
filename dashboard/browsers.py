"""Which browser logs in to Portflow and which one shows the dashboard (spec 045).

Two settings, both changed only in Instellingen › Browsers (the installer sets them once):
- login_browser: "auto" (the first of Chrome, Edge, Firefox that is installed) or one of them;
- dashboard_browser: "os-default", "same-as-login", a known browser id, or "app:<path>" for any
  other browser the operating system knows.

The decision rules (resolve_login, resolve_dashboard) are pure functions; finding and opening
browsers is kept apart so tests never touch the real system.
"""

import json
import os
import platform
import re
import shlex
import shutil
import sqlite3
import subprocess
import time
import webbrowser
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable

from . import db

S_LOGIN = "login_browser"
S_DASHBOARD = "dashboard_browser"
AUTO = "auto"
OS_DEFAULT = "os-default"
SAME_AS_LOGIN = "same-as-login"
INSTALLER_FILE = "browserkeuze.json"   # written by the installer at a first installation (F3)

LOGIN_ORDER = ("chrome", "edge", "firefox")          # F1: the order of "Automatisch"
NAMES = {"safari": "Safari", "chrome": "Chrome", "edge": "Edge", "firefox": "Firefox"}
DASHBOARD_ORDER = ("safari", "chrome", "edge", "firefox")

# The program folder (macOS) or executable (Windows) of the known browsers.
MAC_APPS = {
    "safari": "Safari.app",
    "chrome": "Google Chrome.app",
    "edge": "Microsoft Edge.app",
    "firefox": "Firefox.app",
}
WINDOWS_EXES = {
    "chrome": "Google/Chrome/Application/chrome.exe",
    "edge": "Microsoft/Edge/Application/msedge.exe",
    "firefox": "Mozilla Firefox/firefox.exe",
}
EXE_IDS = {"chrome.exe": "chrome", "msedge.exe": "edge", "firefox.exe": "firefox"}
# On Linux the browsers are found on PATH, with a few usual install folders as a fallback.
LINUX_COMMANDS = {
    "chrome": ("google-chrome", "google-chrome-stable", "chrome"),
    "edge": ("microsoft-edge", "microsoft-edge-stable", "msedge"),
    "firefox": ("firefox",),
}
LINUX_PATHS = {
    "chrome": ("/usr/bin/google-chrome", "/usr/bin/google-chrome-stable",
               "/opt/google/chrome/chrome", "/opt/google/chrome/google-chrome"),
    "edge": ("/usr/bin/microsoft-edge", "/opt/microsoft/msedge/microsoft-edge"),
    "firefox": ("/usr/bin/firefox", "/opt/firefox/firefox", "/usr/lib/firefox/firefox"),
}
LINUX_EXE_IDS = {
    "google-chrome": "chrome", "google-chrome-stable": "chrome", "chrome": "chrome",
    "microsoft-edge": "edge", "microsoft-edge-stable": "edge", "msedge": "edge",
    "firefox": "firefox",
}
# A .desktop file can start a wrapper instead of the browser itself.
LINUX_WRAPPERS = {"env", "sh", "bash", "flatpak", "snap"}

MISSING_NO_LOGIN = ("Geen browser gevonden waarmee het dashboard kan inloggen. "
                    "Installeer Chrome, Edge of Firefox, of plak een token.")


@dataclass(frozen=True)
class Browser:
    id: str      # "chrome", … or "app:<path>"
    name: str    # shown to the user
    path: str    # macOS: the .app folder; Windows/Linux: the .exe


def name_of(browser_id: str) -> str:
    if browser_id.startswith("app:"):
        return re.split(r"[\\/]", browser_id[4:])[-1].rsplit(".", 1)[0]
    return NAMES.get(browser_id, browser_id)


# Finding browsers -------------------------------------------------------------------------


def _mac_dirs() -> list[Path]:
    return [Path("/Applications"), Path.home() / "Applications"]


def _windows_dirs() -> list[Path]:
    return [Path(os.environ[var]) for var in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")
            if os.environ.get(var)]


def known_path(browser_id: str, system: str | None = None) -> Path | None:
    """The installed program of a known browser, from the usual places, or None."""
    system = system or platform.system()
    if system == "Darwin" and browser_id in MAC_APPS:
        candidates = [folder / MAC_APPS[browser_id] for folder in _mac_dirs()]
    elif system == "Windows" and browser_id in WINDOWS_EXES:
        candidates = [folder / WINDOWS_EXES[browser_id] for folder in _windows_dirs()]
    elif system == "Linux" and browser_id in LINUX_COMMANDS:
        found = (shutil.which(name) for name in LINUX_COMMANDS[browser_id])
        candidates = [Path(p) for p in found if p]
        candidates += [Path(p) for p in LINUX_PATHS.get(browser_id, ())]
    else:
        return None
    return next((c for c in candidates if c.exists()), None)


def firefox_executable(system: str | None = None) -> Path | None:
    """The program file that starts Firefox (inside the .app on macOS)."""
    system = system or platform.system()
    path = known_path("firefox", system)
    if path and system == "Darwin":
        path = path / "Contents" / "MacOS" / "firefox"
    return path if path and path.exists() else None


def installed_login_ids() -> list[str]:
    """F1: the login browsers on this laptop, in the order of "Automatisch"."""
    return [b for b in LOGIN_ORDER if known_path(b)]


def is_installed(browser_id: str) -> bool:
    if browser_id.startswith("app:"):
        return Path(browser_id[4:]).exists()
    return known_path(browser_id) is not None


_MAC_FIND_JS = """
ObjC.import('AppKit');
const urls = $.NSWorkspace.sharedWorkspace.URLsForApplicationsToOpenURL(
  $.NSURL.URLWithString('https://example.org'));
const out = [];
for (let i = 0; i < urls.count; i++) {
  const url = urls.objectAtIndex(i);
  out.push([ObjC.unwrap(url.path), ObjC.unwrap($.NSBundle.bundleWithURL(url).bundleIdentifier) || '']);
}
JSON.stringify(out);
"""

# macOS lets any app open web addresses (iTerm does too), so only known browsers count.
MAC_BROWSER_BUNDLES = {
    "com.apple.safari", "com.google.chrome", "com.microsoft.edgemac", "org.mozilla.firefox",
    "com.brave.browser", "company.thebrowser.browser", "com.operasoftware.opera", "com.vivaldi.vivaldi",
    "org.chromium.chromium", "com.kagi.kagimacos", "com.duckduckgo.macos.browser", "app.zen-browser.zen",
    "org.torproject.torbrowser", "org.mozilla.firefoxdeveloperedition", "com.google.chrome.beta",
}


def _mac_registered() -> list[str]:
    try:
        result = subprocess.run(["osascript", "-l", "JavaScript", "-e", _MAC_FIND_JS],
                                capture_output=True, text=True, timeout=5)
        return [path for path, bundle in json.loads(result.stdout or "[]")
                if path.endswith(".app") and bundle.lower() in MAC_BROWSER_BUNDLES]
    except (OSError, ValueError, subprocess.SubprocessError):
        return []


def _windows_registered() -> list[tuple[str, str]]:
    """(name, exe) of the browsers registered under StartMenuInternet."""
    try:
        import winreg
    except ImportError:
        return []
    found = []
    for hive, key in ((winreg.HKEY_CURRENT_USER, r"SOFTWARE\Clients\StartMenuInternet"),
                      (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Clients\StartMenuInternet"),
                      (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Clients\StartMenuInternet")):
        try:
            root = winreg.OpenKey(hive, key)
        except OSError:
            continue
        index = 0
        while True:
            try:
                sub = winreg.EnumKey(root, index)
            except OSError:
                break
            index += 1
            try:
                name = winreg.QueryValue(root, sub) or sub
                command = winreg.QueryValue(root, sub + r"\shell\open\command")
            except OSError:
                continue
            exe = command.strip().split('"')[1] if command.strip().startswith('"') else command.split()[0]
            found.append((name, exe))
    return found


def _linux_desktop_dirs() -> list[Path]:
    """The folders where Linux desktops register applications (freedesktop.org)."""
    roots = [Path(os.environ["XDG_DATA_HOME"])] if os.environ.get("XDG_DATA_HOME") else []
    roots += [Path(p) for p in os.environ.get("XDG_DATA_DIRS", "/usr/local/share:/usr/share").split(":") if p]
    roots += [Path("/var/lib/snapd/desktop"), Path.home() / ".local" / "share"]
    folders = []
    for root in roots:
        folder = root / "applications"
        if folder not in folders:
            folders.append(folder)
    return folders


def _desktop_entries(directories: Iterable[Path]) -> list[tuple[str, str]]:
    """(name, executable) of the web browsers registered through .desktop files."""
    found = []
    for directory in directories:
        try:
            files = sorted(directory.glob("*.desktop"))
        except OSError:
            continue
        for file in files:
            try:
                lines = file.read_text(encoding="utf-8").splitlines()
            except (OSError, UnicodeError):
                continue
            fields = {}
            for line in lines:
                if "=" in line and not line.startswith(("#", "[")):
                    key, value = line.split("=", 1)
                    if "[" not in key:   # skip translated fields such as Name[nl]
                        fields[key] = value.strip()
            if fields.get("Hidden", "").lower() == "true" or fields.get("NoDisplay", "").lower() == "true":
                continue
            if not ("x-scheme-handler/http" in fields.get("MimeType", "").lower()
                    or "WebBrowser" in fields.get("Categories", "")):
                continue
            try:
                command = shlex.split(fields.get("Exec", ""), posix=True)
            except ValueError:
                continue
            if not command or Path(command[0]).name in LINUX_WRAPPERS:
                continue
            program = command[0]
            if not Path(program).is_absolute():
                program = shutil.which(program) or program
            if Path(program).exists():
                found.append((fields.get("Name") or file.stem, program))
    return found


def _linux_registered(directories: Iterable[Path] | None = None) -> list[tuple[str, str]]:
    """(name, executable) of the browsers registered with the Linux desktop."""
    return _desktop_entries(directories if directories is not None else _linux_desktop_dirs())


def browser_from_path(path: str, name: str | None = None) -> Browser:
    """A known browser if the program is one of ours, otherwise an "app:" browser."""
    file = re.split(r"[\\/]", path)[-1]
    for browser_id, app in MAC_APPS.items():
        if file == app:
            return Browser(browser_id, NAMES[browser_id], path)
    if file.lower() in EXE_IDS:
        browser_id = EXE_IDS[file.lower()]
        return Browser(browser_id, NAMES[browser_id], path)
    if file.lower() in LINUX_EXE_IDS:
        browser_id = LINUX_EXE_IDS[file.lower()]
        return Browser(browser_id, NAMES[browser_id], path)
    return Browser("app:" + path, name or name_of("app:" + path), path)


def installed_browsers(system: str | None = None,
                       registered: Callable[[], Iterable] | None = None) -> list[Browser]:
    """F2: every browser the operating system knows, the known ones first (in a fixed order)."""
    system = system or platform.system()
    seen: dict[str, Browser] = {}
    for browser_id in DASHBOARD_ORDER:
        path = known_path(browser_id, system)
        if path:
            seen[browser_id] = Browser(browser_id, NAMES[browser_id], str(path))
    if registered is None:
        registered = {"Darwin": _mac_registered, "Windows": _windows_registered,
                      "Linux": _linux_registered}.get(system, list)
    for item in registered():
        browser = browser_from_path(item[1], item[0]) if isinstance(item, tuple) else browser_from_path(item)
        if browser.id == "safari" and system != "Darwin":
            continue
        seen.setdefault(browser.id, browser)
    known = [seen[b] for b in DASHBOARD_ORDER if b in seen]
    others = sorted((b for b in seen.values() if b.id.startswith("app:")), key=lambda b: b.name.lower())
    return known + others


_cache: dict = {"at": 0.0, "browsers": None}


def installed_browsers_cached(seconds: float = 30) -> list[Browser]:
    """Instellingen asks for the browsers on every visit; finding them takes a moment on macOS."""
    if _cache["browsers"] is None or time.monotonic() - _cache["at"] > seconds:
        _cache["browsers"], _cache["at"] = installed_browsers(), time.monotonic()
    return _cache["browsers"]


# Decision rules (pure) ----------------------------------------------------------------------


@dataclass(frozen=True)
class LoginChoice:
    browser: str | None      # the browser to log in with, or None
    message: str | None      # why there is none (F9)


def resolve_login(choice: str | None, installed: list[str]) -> LoginChoice:
    """F1, F9: which browser logs in. A fixed choice that is missing gives a message, never another browser."""
    choice = choice or AUTO
    if choice == AUTO:
        first = next((b for b in LOGIN_ORDER if b in installed), None)
        return LoginChoice(first, None if first else MISSING_NO_LOGIN)
    if choice in installed:
        return LoginChoice(choice, None)
    return LoginChoice(None, f"{name_of(choice)} is niet gevonden. Kies een andere browser in "
                             "Instellingen › Browsers, of plak een token.")


@dataclass(frozen=True)
class DashboardChoice:
    browser: str | None      # None = the default browser of the operating system
    missing: str | None      # the name of the chosen browser that is not there (F10)


def resolve_dashboard(choice: str | None, login_choice: str | None, installed: Callable[[str], bool],
                      login_installed: list[str]) -> DashboardChoice:
    """F2, F10: where the dashboard opens. A missing browser: the default browser, with a notice."""
    choice = choice or OS_DEFAULT
    if choice == OS_DEFAULT:
        return DashboardChoice(None, None)
    if choice == SAME_AS_LOGIN:
        login = resolve_login(login_choice, login_installed)
        if login.browser:
            return DashboardChoice(login.browser, None)
        # Automatisch without any login browser: nothing was chosen that is missing.
        missing = None if (login_choice or AUTO) == AUTO else name_of(login_choice)
        return DashboardChoice(None, missing)
    if installed(choice):
        return DashboardChoice(choice, None)
    return DashboardChoice(None, name_of(choice))


# Settings -------------------------------------------------------------------------------------


def _setting(database: str, key: str) -> str | None:
    """Also read by a second click on the shortcut, before or without a usable database."""
    if not Path(database).exists():
        return None
    try:
        return db.get_setting(database, key)
    except sqlite3.Error:
        return None


def login_setting(database: str) -> str:
    return _setting(database, S_LOGIN) or AUTO


def dashboard_setting(database: str) -> str:
    return _setting(database, S_DASHBOARD) or OS_DEFAULT


def valid_login(value: str) -> bool:
    return value == AUTO or value in LOGIN_ORDER


def valid_dashboard(value: str) -> bool:
    return (value in (OS_DEFAULT, SAME_AS_LOGIN) or value in NAMES
            or (value.startswith("app:") and len(value) > 4))


def save(database: str, login: str, dashboard: str) -> bool:
    if not (valid_login(login) and valid_dashboard(dashboard)):
        return False
    db.set_setting(database, S_LOGIN, login)
    db.set_setting(database, S_DASHBOARD, dashboard)
    return True


def import_installer_choice(database: str) -> None:
    """F3: take over the answers of the installer once, only if nothing is chosen yet."""
    file = Path(database).parent / INSTALLER_FILE
    if not file.exists():
        return
    try:
        answers = json.loads(file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        answers = {}
    if db.get_setting(database, S_LOGIN) is None and db.get_setting(database, S_DASHBOARD) is None:
        login, dashboard = str(answers.get("login_browser", AUTO)), str(answers.get("dashboard_browser", OS_DEFAULT))
        if not save(database, login, dashboard):
            save(database, AUTO, OS_DEFAULT)
    try:
        file.unlink()
    except OSError:
        pass


def dashboard_choice(database: str) -> DashboardChoice:
    return resolve_dashboard(dashboard_setting(database), login_setting(database), is_installed,
                             installed_login_ids())


def login_choice(database: str) -> LoginChoice:
    return resolve_login(login_setting(database), installed_login_ids())


# Opening the dashboard (F10) ----------------------------------------------------------------


def program_of(browser_id: str) -> str | None:
    if browser_id.startswith("app:"):
        return browser_id[4:]
    path = known_path(browser_id)
    return str(path) if path else None


def open_url(url: str, browser_id: str | None, run: Callable = subprocess.Popen) -> bool:
    """Open url in a browser (with the user's own profile), or in the default browser for None."""
    if browser_id is None:
        return webbrowser.open(url)
    program = program_of(browser_id)
    if not program:
        return webbrowser.open(url)
    command = ["open", "-a", program, url] if platform.system() == "Darwin" else [program, url]
    try:
        run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except OSError:
        return webbrowser.open(url)


def open_dashboard(url: str, database: str) -> DashboardChoice:
    """F10: at start-up and at a second click on the shortcut."""
    choice = dashboard_choice(database)
    if choice.missing:
        print(f"{choice.missing} is niet gevonden; het dashboard opent in de standaardbrowser.")
    open_url(url, choice.browser)
    return choice
