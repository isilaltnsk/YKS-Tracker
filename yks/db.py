"""Veritabanı katmanı.

DATABASE_URL verilirse PostgreSQL (ör. Neon, Supabase) kullanılır; verilmezse
yerel bir SQLite dosyası. Streamlit Cloud'da dosya sistemi kalıcı olmadığı için
yayında mutlaka PostgreSQL kullanılmalı.
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import date, datetime

import pandas as pd

from .config import SUBJECT_INFO, net


def clean_database_url(url: str | None) -> str | None:
    """Neon'un "psql 'postgresql://...'" biçiminde kopyalanan adresini de kabul eder."""
    import re

    m = re.search(r"postgres(?:ql)?://[^\s'\"]+", str(url or ""))
    return m.group(0) if m else None


class Database:
    def __init__(self, url: str | None = None, sqlite_path: str = "yks.db"):
        self.url = clean_database_url(url)
        self.sqlite_path = sqlite_path
        self.is_postgres = bool(self.url and self.url.startswith(("postgres://", "postgresql://")))
        self.init_schema()

    # ------------------------------------------------------------------ altyapı
    @contextmanager
    def _conn(self):
        if self.is_postgres:
            try:
                import psycopg  # psycopg 3 (requirements.txt)
            except ImportError:  # eski kurulumlar için
                import psycopg2 as psycopg
            conn = psycopg.connect(self.url, connect_timeout=10)
        else:
            conn = sqlite3.connect(self.sqlite_path)
            conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _sql(self, sql: str) -> str:
        return sql.replace("?", "%s") if self.is_postgres else sql

    def _execute(self, sql: str, params=(), fetch: str | None = None):
        with self._conn() as conn:
            cur = conn.cursor()
            cur.execute(self._sql(sql), params)
            if fetch == "one":
                row = cur.fetchone()
            elif fetch == "all":
                row = cur.fetchall()
            else:
                row = None
            cols = [getattr(d, "name", None) or d[0] for d in cur.description] if cur.description else []
            return row, cols

    def _rows(self, sql, params=()):
        rows, cols = self._execute(sql, params, fetch="all")
        return [dict(zip(cols, r)) for r in rows]

    def _row(self, sql, params=()):
        row, cols = self._execute(sql, params, fetch="one")
        return dict(zip(cols, row)) if row else None

    def init_schema(self):
        pk = "SERIAL PRIMARY KEY" if self.is_postgres else "INTEGER PRIMARY KEY AUTOINCREMENT"
        statements = [
            f"""CREATE TABLE IF NOT EXISTS users (
                id {pk},
                username TEXT UNIQUE NOT NULL,
                full_name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                alan TEXT NOT NULL DEFAULT 'SAY',
                target_tyt REAL,
                target_ayt REAL,
                created_at TEXT NOT NULL
            )""",
            f"""CREATE TABLE IF NOT EXISTS exams (
                id {pk},
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                exam_type TEXT NOT NULL,
                exam_date TEXT NOT NULL,
                publisher TEXT NOT NULL,
                name TEXT,
                created_at TEXT NOT NULL
            )""",
            """CREATE TABLE IF NOT EXISTS scores (
                exam_id INTEGER NOT NULL REFERENCES exams(id) ON DELETE CASCADE,
                subject TEXT NOT NULL,
                correct INTEGER NOT NULL,
                wrong INTEGER NOT NULL,
                PRIMARY KEY (exam_id, subject)
            )""",
            "CREATE INDEX IF NOT EXISTS idx_exams_user ON exams(user_id, exam_type, exam_date)",
        ]
        with self._conn() as conn:
            cur = conn.cursor()
            for s in statements:
                cur.execute(s)

    # ------------------------------------------------------------------ kullanıcılar
    def create_user(self, username, full_name, password_hash, alan) -> int:
        row = self._row(
            "INSERT INTO users (username, full_name, password_hash, alan, created_at) "
            "VALUES (?, ?, ?, ?, ?) RETURNING id",
            (username, full_name, password_hash, alan, datetime.now().isoformat(timespec="seconds")),
        )
        return row["id"]

    def get_user_by_username(self, username):
        return self._row("SELECT * FROM users WHERE username = ?", (username,))

    def get_user(self, user_id):
        return self._row("SELECT * FROM users WHERE id = ?", (user_id,))

    def list_users(self):
        return self._rows("SELECT * FROM users ORDER BY full_name")

    def update_user_profile(self, user_id, full_name, alan, target_tyt, target_ayt):
        self._execute(
            "UPDATE users SET full_name = ?, alan = ?, target_tyt = ?, target_ayt = ? WHERE id = ?",
            (full_name, alan, target_tyt, target_ayt, user_id),
        )

    def update_password(self, user_id, password_hash):
        self._execute("UPDATE users SET password_hash = ? WHERE id = ?", (password_hash, user_id))

    def delete_user(self, user_id):
        with self._conn() as conn:
            cur = conn.cursor()
            cur.execute(self._sql(
                "DELETE FROM scores WHERE exam_id IN (SELECT id FROM exams WHERE user_id = ?)"), (user_id,))
            cur.execute(self._sql("DELETE FROM exams WHERE user_id = ?"), (user_id,))
            cur.execute(self._sql("DELETE FROM users WHERE id = ?"), (user_id,))

    # ------------------------------------------------------------------ denemeler
    def save_exam(self, user_id, exam_type, exam_date: date, publisher, name, scores: dict,
                  exam_id: int | None = None) -> int:
        """scores: {ders_anahtarı: (doğru, yanlış)}. exam_id verilirse günceller."""
        d = exam_date.isoformat() if isinstance(exam_date, date) else str(exam_date)
        with self._conn() as conn:
            cur = conn.cursor()
            if exam_id is None:
                cur.execute(self._sql(
                    "INSERT INTO exams (user_id, exam_type, exam_date, publisher, name, created_at) "
                    "VALUES (?, ?, ?, ?, ?, ?) RETURNING id"),
                    (user_id, exam_type, d, publisher, name, datetime.now().isoformat(timespec="seconds")))
                exam_id = cur.fetchone()[0]
            else:
                cur.execute(self._sql(
                    "UPDATE exams SET exam_type = ?, exam_date = ?, publisher = ?, name = ? "
                    "WHERE id = ? AND user_id = ?"),
                    (exam_type, d, publisher, name, exam_id, user_id))
                cur.execute(self._sql("DELETE FROM scores WHERE exam_id = ?"), (exam_id,))
            for subject, (c, w) in scores.items():
                cur.execute(self._sql(
                    "INSERT INTO scores (exam_id, subject, correct, wrong) VALUES (?, ?, ?, ?)"),
                    (exam_id, subject, int(c), int(w)))
        return exam_id

    def delete_exam(self, user_id, exam_id):
        with self._conn() as conn:
            cur = conn.cursor()
            cur.execute(self._sql(
                "DELETE FROM scores WHERE exam_id IN (SELECT id FROM exams WHERE id = ? AND user_id = ?)"),
                (exam_id, user_id))
            cur.execute(self._sql("DELETE FROM exams WHERE id = ? AND user_id = ?"), (exam_id, user_id))

    def get_exam(self, user_id, exam_id):
        exam = self._row("SELECT * FROM exams WHERE id = ? AND user_id = ?", (exam_id, user_id))
        if not exam:
            return None
        rows = self._rows("SELECT subject, correct, wrong FROM scores WHERE exam_id = ?", (exam_id,))
        exam["scores"] = {r["subject"]: (r["correct"], r["wrong"]) for r in rows}
        return exam

    def publishers(self, user_id=None):
        if user_id is None:
            rows = self._rows("SELECT DISTINCT publisher FROM exams")
        else:
            rows = self._rows("SELECT DISTINCT publisher FROM exams WHERE user_id = ?", (user_id,))
        return sorted({r["publisher"] for r in rows}, key=str.casefold)

    def scores_frame(self, user_id=None) -> pd.DataFrame:
        """Her satır: bir denemedeki bir ders. Net ve boş hesaplanmış olarak döner."""
        sql = (
            "SELECT e.id AS exam_id, e.user_id, e.exam_type, e.exam_date, e.publisher, e.name, "
            "s.subject, s.correct, s.wrong "
            "FROM exams e JOIN scores s ON s.exam_id = e.id"
        )
        params = ()
        if user_id is not None:
            sql += " WHERE e.user_id = ?"
            params = (user_id,)
        rows = self._rows(sql, params)
        return build_scores_frame(rows)


def build_scores_frame(rows) -> pd.DataFrame:
    cols = ["exam_id", "user_id", "exam_type", "exam_date", "publisher", "name", "subject",
            "subject_name", "group", "questions", "correct", "wrong", "blank", "net"]
    if not rows:
        return pd.DataFrame(columns=cols)
    df = pd.DataFrame(rows)
    df["exam_date"] = pd.to_datetime(df["exam_date"])
    df["subject_name"] = df["subject"].map(lambda k: SUBJECT_INFO[k]["name"])
    df["group"] = df["subject"].map(lambda k: SUBJECT_INFO[k]["group"])
    df["questions"] = df["subject"].map(lambda k: SUBJECT_INFO[k]["questions"])
    df["correct"] = df["correct"].astype(int)
    df["wrong"] = df["wrong"].astype(int)
    df["blank"] = df["questions"] - df["correct"] - df["wrong"]
    df["net"] = net(df["correct"], df["wrong"])
    df["name"] = df["name"].fillna("")
    return df[cols].sort_values(["exam_date", "exam_id"]).reset_index(drop=True)
