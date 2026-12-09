"""Shared set-up for all tests (runs before any test module is imported).

SQLite in the tests: every test makes its own database in a temporary folder, and the suite opens
tens of thousands of connections. By default SQLite waits for the disk after every write and makes
and removes a journal file for it; on Windows (virus scanner, slow flushes) that made the suite take
4 to 5 times longer than on macOS. Test databases are thrown away, so they need neither. The
dashboard itself keeps SQLite's safe defaults; this only applies when the tests run.
"""

import sqlite3

_connect = sqlite3.connect


def _fast_connect(*args, **kwargs):
    conn = _connect(*args, **kwargs)
    conn.execute("PRAGMA synchronous = OFF")
    conn.execute("PRAGMA journal_mode = MEMORY")
    return conn


sqlite3.connect = _fast_connect
