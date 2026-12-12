import json
import sqlite3
import threading
from contextlib import contextmanager

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS companies(
  id INTEGER PRIMARY KEY, slug TEXT UNIQUE, name TEXT, api_key TEXT UNIQUE,
  languages TEXT DEFAULT 'en,ar,hi,ur', open_hour INTEGER DEFAULT 8, close_hour INTEGER DEFAULT 20,
  human_phone TEXT, owner_phone TEXT, wa_phone_number_id TEXT, avg_job_value_aed REAL DEFAULT 250,
  amc_pitch TEXT DEFAULT '', oncall_phone TEXT, rules TEXT DEFAULT '{}',
  vertical TEXT DEFAULT 'ac_booking', settings TEXT DEFAULT '{}'
);
CREATE TABLE IF NOT EXISTS services(
  id INTEGER PRIMARY KEY, company_id INTEGER, code TEXT, name_en TEXT, name_ar TEXT,
  price_aed REAL, price_type TEXT DEFAULT 'from', duration_min INTEGER DEFAULT 60, keywords TEXT DEFAULT '',
  UNIQUE(company_id, code)
);
CREATE TABLE IF NOT EXISTS technicians(
  id INTEGER PRIMARY KEY, company_id INTEGER, name TEXT, phone TEXT, areas TEXT DEFAULT '', active INTEGER DEFAULT 1
);
CREATE TABLE IF NOT EXISTS jobs(
  id INTEGER PRIMARY KEY, company_id INTEGER, customer_name TEXT, customer_phone TEXT, area TEXT, address TEXT,
  service_code TEXT, issue TEXT, slot_start TEXT, slot_end TEXT, technician_id INTEGER, status TEXT DEFAULT 'booked',
  source TEXT, quote_aed REAL, conversation_id INTEGER, created_at TEXT, fee_aed REAL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS amc_leads(
  id INTEGER PRIMARY KEY, company_id INTEGER, name TEXT, phone TEXT, property_type TEXT, notes TEXT,
  conversation_id INTEGER, created_at TEXT
);
CREATE TABLE IF NOT EXISTS conversations(
  id INTEGER PRIMARY KEY, company_id INTEGER, channel TEXT, customer_phone TEXT, external_id TEXT,
  started_at TEXT, last_at TEXT, after_hours INTEGER DEFAULT 0, outcome TEXT DEFAULT 'open', lang TEXT
);
CREATE TABLE IF NOT EXISTS messages(
  id INTEGER PRIMARY KEY, conversation_id INTEGER, role TEXT, content TEXT, ts TEXT
);
CREATE TABLE IF NOT EXISTS handoffs(
  id INTEGER PRIMARY KEY, company_id INTEGER, conversation_id INTEGER, reason TEXT, urgency TEXT, created_at TEXT,
  resolved INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS outbox(
  id INTEGER PRIMARY KEY, company_id INTEGER, to_phone TEXT, kind TEXT, body TEXT, sent INTEGER DEFAULT 0, created_at TEXT,
  attempts INTEGER DEFAULT 0, error TEXT
);
CREATE TABLE IF NOT EXISTS leads(
  id INTEGER PRIMARY KEY, company_id INTEGER, conversation_id INTEGER, name TEXT, phone TEXT, intent TEXT,
  details TEXT DEFAULT '{}', score TEXT, complete INTEGER DEFAULT 1, created_at TEXT, updated_at TEXT
);
CREATE TABLE IF NOT EXISTS consents(
  id INTEGER PRIMARY KEY, company_id INTEGER, phone TEXT, purpose TEXT, granted INTEGER, source TEXT, created_at TEXT
);
CREATE TABLE IF NOT EXISTS dncr(phone TEXT PRIMARY KEY, added_at TEXT);
CREATE TABLE IF NOT EXISTS marketing_log(
  id INTEGER PRIMARY KEY, company_id INTEGER, phone TEXT, channel TEXT, outcome TEXT, created_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_jobs_slot ON jobs(company_id, slot_start);
CREATE INDEX IF NOT EXISTS idx_conv_ext ON conversations(company_id, channel, external_id);
"""


def _open(path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(path, check_same_thread=False, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    if path != ":memory:":
        conn.execute("PRAGMA journal_mode=WAL")  # readers don't block the writer
    return conn


def connect(path: str | None = None) -> sqlite3.Connection:
    """A single connection: for scripts, the CLI and tests that stay on one thread."""
    conn = _open(path or config.db_path())
    conn.executescript(SCHEMA)
    _migrate(conn)
    return conn


class ThreadLocalConnection:
    """One sqlite3 connection per thread, to the same file.

    FastAPI runs sync endpoints and background tasks on a thread pool. Sharing one connection across those
    threads fails at random ("bad parameter or other API misuse") when two requests overlap, e.g. the
    dashboard loading jobs and technicians at once. A global lock would also serialise slow LLM calls,
    so concurrent phone calls would wait on each other. Behaves like a connection: execute, commit, rollback.
    """

    def __init__(self, path: str):
        if path == ":memory:":
            raise ValueError("ThreadLocalConnection needs a file path; each thread would get its own empty :memory: database")
        self.path = path
        self._local = threading.local()
        connect(path).close()  # create schema and run migrations once

    def _conn(self) -> sqlite3.Connection:
        c = getattr(self._local, "conn", None)
        if c is None:
            c = self._local.conn = _open(self.path)
        return c

    def __getattr__(self, name):
        return getattr(self._conn(), name)


# Columns added after the first release; ALTER them into databases created before.
_ADDED_COLUMNS = [
    ("companies", "oncall_phone", "TEXT"),
    ("companies", "rules", "TEXT DEFAULT '{}'"),
    ("jobs", "fee_aed", "REAL DEFAULT 0"),
    ("companies", "vertical", "TEXT DEFAULT 'ac_booking'"),
    ("companies", "settings", "TEXT DEFAULT '{}'"),
    ("outbox", "attempts", "INTEGER DEFAULT 0"),
    ("outbox", "error", "TEXT"),
]


def _migrate(conn):
    for table, col, decl in _ADDED_COLUMNS:
        cols = {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}
        if col not in cols:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {decl}")
    conn.commit()


@contextmanager
def tx(conn: sqlite3.Connection):
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def rows(conn, sql, args=()):
    return [dict(r) for r in conn.execute(sql, args).fetchall()]


def one(conn, sql, args=()):
    r = conn.execute(sql, args).fetchone()
    return dict(r) if r else None


def dumps(o) -> str:
    return json.dumps(o, ensure_ascii=False)
