import sqlite3, json, datetime as dt
from contextlib import contextmanager
from . import config
from .security import hash_password

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
 id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
 password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('radiologist','admin')),
 active INTEGER NOT NULL DEFAULT 1, preferences TEXT NOT NULL DEFAULT '{}', created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS scans(
 id TEXT PRIMARY KEY, user_id INTEGER NOT NULL, patient_ref TEXT, modality TEXT NOT NULL,
 model_id TEXT NOT NULL, filename TEXT, image_path TEXT NOT NULL, quality_json TEXT, result_json TEXT NOT NULL,
 latency_ms REAL, created_at TEXT NOT NULL, FOREIGN KEY(user_id) REFERENCES users(id));
CREATE TABLE IF NOT EXISTS reports(
 id TEXT PRIMARY KEY, scan_id TEXT NOT NULL, user_id INTEGER NOT NULL, content_json TEXT NOT NULL,
 review_status TEXT NOT NULL DEFAULT 'pending_review', reviewed_by INTEGER, reviewed_at TEXT,
 review_comment TEXT, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS notifications(
 id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, message TEXT NOT NULL,
 read INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS audit_logs(
 id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, action TEXT NOT NULL, detail TEXT, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS errors(
 id INTEGER PRIMARY KEY AUTOINCREMENT, source TEXT, message TEXT, created_at TEXT NOT NULL);
"""


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


@contextmanager
def get_db():
    con = sqlite3.connect(config.DB_PATH, timeout=10)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def init_db():
    with get_db() as db:
        db.executescript(SCHEMA)
        if config.SEED_DEMO_USERS and db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
            for email, name, pw, role in [
                ("radiologist@radiasense.local", "Demo Radiologist", "Demo@1234", "radiologist"),
                ("admin@radiasense.local", "Demo Admin", "Admin@1234", "admin"),
            ]:
                db.execute("INSERT INTO users(email,name,password_hash,role,created_at) VALUES(?,?,?,?,?)",
                           (email, name, hash_password(pw), role, now()))


def audit(db, user_id, action, detail=""):
    db.execute("INSERT INTO audit_logs(user_id,action,detail,created_at) VALUES(?,?,?,?)", (user_id, action, detail, now()))


def log_error(source, message):
    try:
        with get_db() as db:
            db.execute("INSERT INTO errors(source,message,created_at) VALUES(?,?,?)", (source, str(message)[:500], now()))
    except Exception:
        pass
