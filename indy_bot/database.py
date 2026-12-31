"""SQLite database layer."""

import sqlite3
from datetime import datetime, timedelta
from typing import Dict

from .logger import log


class Database:
    def __init__(self, path: str = 'indyleader_beta.db'):
        self.path = path
        log.debug(f"📂 Инициализация БД: {path}")
        self._init()

    def _init(self):
        conn = sqlite3.connect(self.path, check_same_thread=False)
        c = conn.cursor()

        c.execute('''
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
        ''')

        c.execute('''
            CREATE TABLE IF NOT EXISTS stats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                command TEXT,
                user_id INTEGER,
                timestamp TEXT,
                duration INTEGER DEFAULT 0,
                error TEXT
            )
        ''')

        c.execute('''
            CREATE TABLE IF NOT EXISTS user_states (
                user_id INTEGER PRIMARY KEY,
                state TEXT,
                data TEXT,
                updated_at TEXT
            )
        ''')

        c.execute('''
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                issue TEXT,
                contact TEXT,
                status TEXT DEFAULT 'open',
                created_at TEXT
            )
        ''')

        c.execute('''
            CREATE TABLE IF NOT EXISTS beta_feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                message TEXT,
                timestamp TEXT,
                resolved INTEGER DEFAULT 0
            )
        ''')

        c.execute('PRAGMA journal_mode=WAL')
        conn.commit()
        conn.close()
        log.success("✅ БД инициализирована")

    def _connect(self):
        return sqlite3.connect(self.path)
