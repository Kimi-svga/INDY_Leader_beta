"""SQLite database layer."""

import sqlite3
from datetime import datetime, timedelta
from typing import Dict, Optional

from .logger import log


class Database:
    def __init__(self, path: str = "indyleader_beta.db"):
        self.path = path
        log.debug(f"📂 Инициализация БД: {path}")
        self._init()

    def _init(self):
        conn = sqlite3.connect(self.path, check_same_thread=False)
        c = conn.cursor()

        c.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                last_name TEXT,
                first_seen TEXT,
                last_seen TEXT,
                total_commands INTEGER DEFAULT 0,
                level TEXT DEFAULT 'novice'
            )
        """)

        c.execute("""
            CREATE TABLE IF NOT EXISTS stats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                command TEXT,
                user_id INTEGER,
                timestamp TEXT,
                duration INTEGER DEFAULT 0,
                error TEXT
            )
        """)

        c.execute("""
            CREATE TABLE IF NOT EXISTS user_states (
                user_id INTEGER PRIMARY KEY,
                state TEXT,
                data TEXT,
                updated_at TEXT
            )
        """)

        c.execute("""
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                issue TEXT,
                contact TEXT,
                status TEXT DEFAULT 'open',
                created_at TEXT
            )
        """)

        c.execute("""
            CREATE TABLE IF NOT EXISTS beta_feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                message TEXT,
                timestamp TEXT,
                resolved INTEGER DEFAULT 0
            )
        """)

        c.execute("PRAGMA journal_mode=WAL")
        conn.commit()
        conn.close()
        log.success("✅ БД инициализирована")

    def _connect(self):
        return sqlite3.connect(self.path)

    def add_user(self, uid: int, username: str, first_name: str):
        conn = self._connect()
        c = conn.cursor()
        now = datetime.now().isoformat()

        c.execute("SELECT user_id FROM users WHERE user_id = ?", (uid,))
        if c.fetchone():
            c.execute(
                """
                UPDATE users SET username=?, first_name=?, last_seen=?, total_commands=total_commands+1
                WHERE user_id=?
            """,
                (username, first_name, now, uid),
            )
        else:
            c.execute(
                """
                INSERT INTO users (user_id, username, first_name, first_seen, last_seen, total_commands)
                VALUES (?, ?, ?, ?, ?, 1)
            """,
                (uid, username, first_name, now, now),
            )

        conn.commit()
        conn.close()
        log.debug(f"👤 Пользователь {uid} добавлен/обновлён")

    def log_command(self, uid: int, cmd: str, duration: int = 0, error: Optional[str] = None):
        conn = self._connect()
        c = conn.cursor()
        c.execute(
            """
            INSERT INTO stats (command, user_id, timestamp, duration, error)
            VALUES (?, ?, ?, ?, ?)
        """,
            (cmd, uid, datetime.now().isoformat(), duration, error),
        )
        conn.commit()
        conn.close()
        log.debug(f"📝 Команда {cmd} от {uid} за {duration}мс")

    def get_user_level(self, uid: int) -> str:
        conn = self._connect()
        c = conn.cursor()
        c.execute("SELECT level FROM users WHERE user_id = ?", (uid,))
        row = c.fetchone()
        conn.close()
        return row[0] if row else "novice"

    def set_user_level(self, uid: int, level: str):
        conn = self._connect()
        c = conn.cursor()
        c.execute("UPDATE users SET level = ? WHERE user_id = ?", (level, uid))
        conn.commit()
        conn.close()
        log.event(f"🔄 Уровень {uid} → {level}")

    def get_all_users(self) -> list:
        conn = self._connect()
        c = conn.cursor()
        c.execute("SELECT user_id FROM users")
        result = [row[0] for row in c.fetchall()]
        conn.close()
        return result

    def get_active_users(self, days: int = 7) -> list:
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()
        conn = self._connect()
        c = conn.cursor()
        c.execute(
            """
            SELECT DISTINCT user_id FROM stats
            WHERE timestamp > ?
            GROUP BY user_id
            HAVING COUNT(*) > 1
        """,
            (cutoff,),
        )
        result = [row[0] for row in c.fetchall()]
        conn.close()
        return result

    def get_stats(self) -> Dict:
        conn = self._connect()
        c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM users")
        users = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM stats")
        commands = c.fetchone()[0]
        c.execute("SELECT AVG(duration) FROM stats WHERE duration > 0")
        avg = c.fetchone()[0] or 0
        conn.close()
        return {"users": users, "commands": commands, "avg_duration": round(avg, 2)}

    def get_command_stats(self) -> list:
        conn = self._connect()
        c = conn.cursor()
        c.execute("SELECT command, COUNT(*) FROM stats GROUP BY command ORDER BY COUNT(*) DESC")
        result = c.fetchall()
        conn.close()
        return result

    def set_state(self, uid: int, state: str, data: Optional[str] = None):
        conn = self._connect()
        c = conn.cursor()
        c.execute(
            """
            INSERT OR REPLACE INTO user_states (user_id, state, data, updated_at)
            VALUES (?, ?, ?, ?)
        """,
            (uid, state, data, datetime.now().isoformat()),
        )
        conn.commit()
        conn.close()
        log.debug(f"📌 Состояние {uid} → {state}")

    def get_state(self, uid: int) -> tuple:
        conn = self._connect()
        c = conn.cursor()
        c.execute("SELECT state, data FROM user_states WHERE user_id = ?", (uid,))
        row = c.fetchone()
        conn.close()
        return row if row else (None, None)

    def clear_state(self, uid: int):
        conn = self._connect()
        c = conn.cursor()
        c.execute("DELETE FROM user_states WHERE user_id = ?", (uid,))
        conn.commit()
        conn.close()

    def get_users_list(self) -> list:
        conn = self._connect()
        c = conn.cursor()
        c.execute(
            "SELECT user_id, username, first_name, level, total_commands, last_seen FROM users ORDER BY last_seen DESC"
        )
        result = c.fetchall()
        conn.close()
        return result

    def create_ticket(self, uid: int, issue: str, contact: str) -> int:
        conn = self._connect()
        c = conn.cursor()
        c.execute(
            """
            INSERT INTO tickets (user_id, issue, contact, created_at)
            VALUES (?, ?, ?, ?)
        """,
            (uid, issue, contact, datetime.now().isoformat()),
        )
        conn.commit()
        ticket_id = c.lastrowid
        conn.close()
        log.event(f"🎫 Заявка #{ticket_id} от {uid}")
        return ticket_id

    def get_open_tickets(self) -> list:
        conn = self._connect()
        c = conn.cursor()
        c.execute("""
            SELECT id, user_id, issue, contact, created_at
            FROM tickets WHERE status = 'open'
            ORDER BY created_at DESC
        """)
        result = c.fetchall()
        conn.close()
        return result

    def close_ticket(self, ticket_id: int):
        conn = self._connect()
        c = conn.cursor()
        c.execute("UPDATE tickets SET status = 'closed' WHERE id = ?", (ticket_id,))
        conn.commit()
        conn.close()
        log.event(f"🎫 Заявка #{ticket_id} закрыта")

    def add_feedback(self, uid: int, message: str):
        conn = self._connect()
        c = conn.cursor()
        c.execute(
            """
            INSERT INTO beta_feedback (user_id, message, timestamp)
            VALUES (?, ?, ?)
        """,
            (uid, message, datetime.now().isoformat()),
        )
        conn.commit()
        conn.close()
        log.event(f"📝 Фидбек от {uid}")

    def get_feedback(self, limit: int = 50) -> list:
        conn = self._connect()
        c = conn.cursor()
        c.execute(
            """
            SELECT id, user_id, message, timestamp, resolved
            FROM beta_feedback ORDER BY timestamp DESC LIMIT ?
        """,
            (limit,),
        )
        result = c.fetchall()
        conn.close()
        return result
