"""Start the Portflow coach dashboard.

    python app.py              # http://127.0.0.1:5050
    python app.py --port 8000  # choose another port
    python app.py --no-browser # do not open the browser

Port 5000 is avoided on purpose: on macOS it is taken by the AirPlay receiver.
"""

import argparse
import json
import os
import signal
import socket
import sys
import threading
import time
import urllib.request

from pathlib import Path

LAUNCHER_BUNDLE_ID = "nl.openict.portflow-coach-dashboard"   # the shortcut app of install-macos.sh
LAUNCHER_QUIT_GRACE_S = 60.0


def survive_launcher_quit(environ=os.environ, platform: str = sys.platform) -> bool:
    """Spec 020, I4 (macOS 27): survive the single SIGTERM macOS sends when the shortcut app has finished.

    macOS 27 (Background App Activity) stops what an app started once that app quits, unless it has a
    window or Dock icon. The shortcut is a script that quits after starting the dashboard, so about a
    second later the dashboard got a SIGTERM and stopped without a message. Started from the shortcut
    (LaunchServices sets __CFBundleIdentifier), a SIGTERM in the first minute is ignored; a later one
    stops the dashboard as before (installer, updater, logging out). Called before the slower imports.
    """
    if platform != "darwin" or environ.get("__CFBundleIdentifier") != LAUNCHER_BUNDLE_ID:
        return False
    started = time.monotonic()

    def on_sigterm(signum, frame):
        if time.monotonic() - started < LAUNCHER_QUIT_GRACE_S:
            os.write(2, b"SIGTERM van macOS na het sluiten van de snelkoppeling genegeerd (spec 020, I4)\n")
            return
        signal.signal(signal.SIGTERM, signal.SIG_DFL)
        os.kill(os.getpid(), signal.SIGTERM)

    signal.signal(signal.SIGTERM, on_sigterm)
    return True


survive_launcher_quit()

from dashboard import DATA_DIR, DEFAULT_DATABASE, browsers, create_app  # noqa: E402 (after the signal handler)
from dashboard.update_routes import APP_ID  # noqa: E402

HOST = "127.0.0.1"
DEFAULT_PORT = 5050

BANNER = r"""
  ____            _    __ _
 |  _ \ ___  _ __| |_ / _| | _____      __
 | |_) / _ \| '__| __| |_| |/ _ \ \ /\ / /
 |  __/ (_) | |  | |_|  _| | (_) \ V  V /
 |_|   \___/|_|   \__|_| |_|\___/ \_/\_/
      coach dashboard
"""


def port_is_free(port: int, host: str = HOST) -> bool:
    """Return True if nothing is listening on host:port yet.

    A connection the stopped dashboard closed itself (an open tab's live updates, spec 063) stays in
    TIME_WAIT for about 30 s on macOS and Linux; without SO_REUSEADDR the bind below then fails, and
    the updater saw "De nieuwe versie startte niet" (spec 020, U8; melding 2026-12-09). The web server
    itself already reuses the address. A listening dashboard still blocks the bind, and the check
    below still finds it. Not on Windows: there SO_REUSEADDR would let us bind over a listener, and
    TIME_WAIT does not block a bind."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        if os.name != "nt":
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind((host, port))
        except OSError:
            return False
    # A wildcard listener (such as macOS AirPlay on *:5000) does not always
    # block a bind on 127.0.0.1, so also check whether something answers.
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.3)
        return sock.connect_ex((host, port)) != 0


def running_dashboard(port: int, host: str = HOST) -> bool:
    """Spec 020, I4: is the dashboard itself already listening on this port?"""
    try:
        with urllib.request.urlopen(f"http://{host}:{port}/versie", timeout=2) as response:
            return json.loads(response.read()).get("app") == APP_ID
    except (OSError, ValueError):
        return False


def log_without_terminal(data_dir: Path) -> None:
    """Started from the shortcut (pythonw on Windows) there is no terminal: write to a log file.

    Output that goes to a file (for instance dashboard.log when the updater starts the dashboard)
    gets the system encoding, on Windows cp1252, which cannot write characters such as '→'.
    So the output is always written as UTF-8, and a character that still fails becomes '?'.
    """
    if sys.stdout is None or sys.stderr is None:
        data_dir.mkdir(parents=True, exist_ok=True)
        log = open(data_dir / "dashboard.log", "a", encoding="utf-8", buffering=1)
        sys.stdout = sys.stdout or log
        sys.stderr = sys.stderr or log
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass   # not a text stream that can be reconfigured; keep it as it is


def database_from_option(value: str) -> Path | None:
    """Spec 031, F4, F5: the chosen database file, or None (with a message) if it does not exist."""
    path = Path(value).expanduser().resolve()
    if not path.is_file():
        print(f"Het databestand {path} bestaat niet. Controleer het pad.")
        return None
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description="Portflow coach dashboard")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help=f"poort (standaard {DEFAULT_PORT})")
    parser.add_argument("--no-browser", action="store_true", help="browser niet automatisch openen")
    parser.add_argument("--database", metavar="PAD",
                        help="ander databestand; browserprofielen en reservekopieën komen in dezelfde map")
    args = parser.parse_args()
    database = None
    if args.database:
        database = database_from_option(args.database)
        if database is None:
            sys.exit(1)
    log_without_terminal(database.parent if database else DATA_DIR)

    url = f"http://{HOST}:{args.port}"
    if not port_is_free(args.port):
        if running_dashboard(args.port):   # spec 020, I4: a second click opens the dashboard
            if not args.no_browser:
                browsers.open_dashboard(url, str(database or DEFAULT_DATABASE))   # spec 045, F10
            print(f"Het dashboard draait al: {url}")
            if database:   # spec 031, F6
                print(f"Let op: het draaiende dashboard gebruikt misschien een ander databestand dan {database}.")
            return
        print(f"Poort {args.port} is al in gebruik. Draait het dashboard al?")
        print(f"Kies een andere poort, bijvoorbeeld: python app.py --port {args.port + 1}")
        sys.exit(1)

    print(BANNER)
    print(f"  → {url}")
    print("  Stoppen: Ctrl+C\n")

    if database:
        print(f"  Databestand: {database}")
    app = create_app(database, start_background=True,  # connects to Portflow (spec 003)
                     data_source="opdrachtregel" if database else None)
    if not args.no_browser:   # spec 045, F10: in the chosen dashboard browser
        threading.Timer(1.0, browsers.open_dashboard, args=(url, app.config["DATABASE"])).start()
    app.run(host=HOST, port=args.port, debug=False)


if __name__ == "__main__":
    main()
