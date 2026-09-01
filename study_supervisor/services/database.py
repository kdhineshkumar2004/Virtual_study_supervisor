import sqlite3
import os
from typing import List, Dict, Optional, Any
from datetime import datetime, date
from study_supervisor.utils.config import get_db_path, DEFAULT_SETTINGS
from study_supervisor.utils.logger import logger
from study_supervisor.models.session import StudySession, DailySummary

class DatabaseService:
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or get_db_path()
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                # Sessions table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS sessions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        task_name TEXT NOT NULL,
                        planned_seconds INTEGER NOT NULL,
                        actual_seconds INTEGER NOT NULL,
                        started_at TEXT NOT NULL,
                        ended_at TEXT,
                        status TEXT NOT NULL,
                        notes TEXT DEFAULT ''
                    );
                """)
                # Settings table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS settings (
                        key TEXT PRIMARY KEY,
                        value TEXT NOT NULL
                    );
                """)
                conn.commit()
                logger.info(f"Database initialized at: {self.db_path}")

            # Populate default settings if missing
            for key, val in DEFAULT_SETTINGS.items():
                if self.get_setting(key) is None:
                    self.set_setting(key, val)
        except Exception as e:
            logger.error(f"Error initializing SQLite database: {e}")
            raise

    # ---------------- SETTINGS OPS ----------------

    def get_setting(self, key: str, default: Optional[str] = None) -> Optional[str]:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT value FROM settings WHERE key = ?", (key,))
                row = cursor.fetchone()
                return row["value"] if row else default
        except Exception as e:
            logger.error(f"Error getting setting {key}: {e}")
            return default

    def set_setting(self, key: str, value: str):
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = ?",
                    (key, str(value), str(value))
                )
                conn.commit()
        except Exception as e:
            logger.error(f"Error setting {key}={value}: {e}")

    def get_all_settings(self) -> Dict[str, str]:
        settings = dict(DEFAULT_SETTINGS)
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT key, value FROM settings")
                rows = cursor.fetchall()
                for row in rows:
                    settings[row["key"]] = row["value"]
        except Exception as e:
            logger.error(f"Error getting all settings: {e}")
        return settings

    # ---------------- SESSIONS OPS ----------------

    def save_session(self, session: StudySession) -> int:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                if session.id:
                    cursor.execute("""
                        UPDATE sessions
                        SET task_name = ?, planned_seconds = ?, actual_seconds = ?,
                            started_at = ?, ended_at = ?, status = ?, notes = ?
                        WHERE id = ?
                    """, (
                        session.task_name, session.planned_seconds, session.actual_seconds,
                        session.started_at, session.ended_at, session.status, session.notes,
                        session.id
                    ))
                    conn.commit()
                    return session.id
                else:
                    cursor.execute("""
                        INSERT INTO sessions (task_name, planned_seconds, actual_seconds, started_at, ended_at, status, notes)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        session.task_name, session.planned_seconds, session.actual_seconds,
                        session.started_at, session.ended_at, session.status, session.notes
                    ))
                    conn.commit()
                    return cursor.lastrowid or -1
        except Exception as e:
            logger.error(f"Error saving session: {e}")
            return -1

    def get_sessions_for_date(self, target_date: date) -> List[StudySession]:
        date_str = target_date.strftime("%Y-%m-%d")
        results = []
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT * FROM sessions WHERE started_at LIKE ? ORDER BY started_at DESC",
                    (f"{date_str}%",)
                )
                rows = cursor.fetchall()
                for r in rows:
                    results.append(StudySession(
                        id=r["id"],
                        task_name=r["task_name"],
                        planned_seconds=r["planned_seconds"],
                        actual_seconds=r["actual_seconds"],
                        started_at=r["started_at"],
                        ended_at=r["ended_at"],
                        status=r["status"],
                        notes=r["notes"]
                    ))
        except Exception as e:
            logger.error(f"Error fetching sessions for date {date_str}: {e}")
        return results

    def get_today_sessions(self) -> List[StudySession]:
        return self.get_sessions_for_date(date.today())

    def get_today_summary(self) -> DailySummary:
        today_date = date.today()
        date_str = today_date.strftime("%Y-%m-%d")
        sessions = self.get_today_sessions()
        
        total_seconds = sum(s.actual_seconds for s in sessions)
        total_count = len(sessions)
        completed_count = sum(1 for s in sessions if s.status == "COMPLETED")

        return DailySummary(
            date_str=date_str,
            total_seconds=total_seconds,
            total_sessions=total_count,
            completed_sessions=completed_count,
            sessions=sessions
        )

    def get_history(self, limit_days: int = 30) -> List[DailySummary]:
        """Group past sessions by day."""
        history = []
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT DISTINCT substr(started_at, 1, 10) as date_str
                    FROM sessions
                    ORDER BY date_str DESC
                    LIMIT ?
                """, (limit_days,))
                dates = [r["date_str"] for r in cursor.fetchall()]
                
                for d_str in dates:
                    try:
                        d_obj = datetime.strptime(d_str, "%Y-%m-%d").date()
                        sessions = self.get_sessions_for_date(d_obj)
                        total_seconds = sum(s.actual_seconds for s in sessions)
                        completed_count = sum(1 for s in sessions if s.status == "COMPLETED")
                        history.append(DailySummary(
                            date_str=d_str,
                            total_seconds=total_seconds,
                            total_sessions=len(sessions),
                            completed_sessions=completed_count,
                            sessions=sessions
                        ))
                    except ValueError:
                        continue
        except Exception as e:
            logger.error(f"Error fetching study history: {e}")
        return history
