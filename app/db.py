import json
import sqlite3
from contextlib import contextmanager

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS companies(
  id INTEGER PRIMARY KEY, slug TEXT UNIQUE, name TEXT, api_key TEXT UNIQUE,
  languages TEXT DEFAULT 'en,ar,hi,ur', open_hour INTEGER DEFAULT 8, close_hour INTEGER DEFAULT 20,
  human_phone TEXT, owner_phone TEXT, wa_phone_number_id TEXT, avg_job_value_aed REAL DEFAULT 250,
  amc_pitch TEXT DEFAULT ''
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
  source TEXT, quote_aed REAL, conversation_id INTEGER, created_at TEXT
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
  id INTEGER PRIMARY KEY, company_id INTEGER, to_phone TEXT, kind TEXT, body TEXT, sent INTEGER DEFAULT 0, created_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_jobs_slot ON jobs(company_id, slot_start);
CREATE INDEX IF NOT EXISTS idx_conv_ext ON conversations(company_id, channel, external_id);
"""


def connect(path: str | None = None) -> sqlite3.Connection:
    conn = sqlite3.connect(path or config.db_path(), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    conn.executescript(SCHEMA)
    return conn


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
