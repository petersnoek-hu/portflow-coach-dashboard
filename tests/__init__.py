"""Shared set-up for all tests (runs before any test module is imported).

SQLite in the tests: every test makes its own database in a temporary folder, and the suite opens
tens of thousands of connections. By default SQLite waits for the disk after every write and makes
and removes a journal file for it; on Windows (virus scanner, slow flushes) that made the suite take
4 to 5 times longer than on macOS. Test databases are thrown away, so they need neither. The
dashboard itself keeps SQLite's safe defaults; this only applies when the tests run.

Ollama in the tests: nothing listens at Ollama's address, and pages such as the evaluation page ask
it whether it runs. On Windows a connection to a port where nothing listens is refused only after
about 2 seconds (on macOS at once), which cost many tests 2 or 4 seconds. The connection to Ollama's
address, and to port 9 that tests use for "nothing there", is refused at once instead; the
dashboard's own handling of that refusal still runs. Tests that need Ollama use FakeOllama or
OllamaServer (tests/test_ai_advice.py). This also keeps an Ollama on the developer's laptop out of
the tests.
"""

import errno
import sqlite3
import urllib.error
import urllib.request

from dashboard import ollama

_connect = sqlite3.connect


def _fast_connect(*args, **kwargs):
    conn = _connect(*args, **kwargs)
    conn.execute("PRAGMA synchronous = OFF")
    conn.execute("PRAGMA journal_mode = MEMORY")
    return conn


sqlite3.connect = _fast_connect

_NOTHING_THERE = (ollama.DEFAULT_URL + "/", "http://127.0.0.1:9/")
_urlopen = urllib.request.urlopen


def _urlopen_refused_at_once(request, *args, **kwargs):
    url = request.full_url if isinstance(request, urllib.request.Request) else str(request)
    if url.startswith(_NOTHING_THERE):
        raise urllib.error.URLError(ConnectionRefusedError(errno.ECONNREFUSED, "Connection refused"))
    return _urlopen(request, *args, **kwargs)


urllib.request.urlopen = _urlopen_refused_at_once
