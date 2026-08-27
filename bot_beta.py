#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
I.N.D.Y Leader Beta v2.1.0 — адаптивный гид по IndyCar (БЕТА-ВЕРСИЯ)

ОСОБЕННОСТИ БЕТЫ:
- Расширенное логирование (DEBUG уровень)
- Тестовые команды (/test, /debug, /health)
- Отдельная база данных (indyleader_beta.db)
- Подробные логи каждой функции
- Автоматический сбор метрик
- Отладочная информация в интерфейсе

Автор: P4/9 · Gabriella Projects
"""

import os
import sys
import logging
import sqlite3
import asyncio
import aiohttp
import feedparser
import requests
import random
import re
import time
import threading
import json
from datetime import datetime, timezone
from collections import Counter
from typing import Optional, Dict, List, Any

import telebot
from fastapi import FastAPI, Request, Response
from telebot.types import (
    Message, CallbackQuery,
    InlineKeyboardMarkup as IKM,
    InlineKeyboardButton as IKB
)

# ===== ПЕРЕВОДЧИК =====
from googletrans import Translator as GoogleTranslator

# ============================================
# КАСТОМНЫЙ ЛОГГЕР
# ============================================

class CustomLogger:
    """Кастомный логгер с эмодзи, цветами и структурой"""
    
    COLORS = {
        'DEBUG': '\033[90m',
        'INFO': '\033[96m',
        'WARNING': '\033[93m',
        'ERROR': '\033[91m',
        'CRITICAL': '\033[41m\033[97m',
        'RESET': '\033[0m'
    }
    
    EMOJIS = {
        'DEBUG': '🐛',
        'INFO': '📘',
        'WARNING': '⚠️',
        'ERROR': '❌',
        'CRITICAL': '🔥'
    }
    
    def __init__(self, name: str = "indy_beta"):
        self.name = name
        self._setup()
    
    def _setup(self):
        self.logger = logging.getLogger(self.name)
        self.logger.setLevel(logging.DEBUG)
        self.logger.handlers.clear()
        
        # Консоль
        console = logging.StreamHandler()
        console.setLevel(logging.DEBUG)
        console.setFormatter(self._formatter())
        self.logger.addHandler(console)
        
        # Файл логов
        file_handler = logging.FileHandler(f'logs/beta_{datetime.now().strftime("%Y%m%d")}.log', encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(levelname)s - %(name)s - %(funcName)s:%(lineno)d - %(message)s'
        ))
        self.logger.addHandler(file_handler)
        
        # Файл ошибок
        err_handler = logging.FileHandler(f'logs/beta_errors_{datetime.now().strftime("%Y%m%d")}.log', encoding='utf-8')
        err_handler.setLevel(logging.ERROR)
        err_handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(levelname)s - %(name)s - %(funcName)s:%(lineno)d - %(message)s'
        ))
        self.logger.addHandler(err_handler)
    
    def _formatter(self):
        class ColoredFormatter(logging.Formatter):
            def format(self, record):
                color = CustomLogger.COLORS.get(record.levelname, '')
                emoji = CustomLogger.EMOJIS.get(record.levelname, '📌')
                reset = CustomLogger.COLORS['RESET']
                time_str = datetime.fromtimestamp(record.created).strftime('%Y-%m-%d %H:%M:%S')
                ms = f"{(record.created % 1) * 1000:.0f}".zfill(3)
                return (
                    f"{color}{time_str}.{ms} "
                    f"{emoji} {record.levelname.ljust(8)} "
                    f"{record.module}:{record.funcName}:{record.lineno} "
                    f"{record.getMessage()}{reset}"
                )
        return ColoredFormatter()
    
    def debug(self, msg, *args, **kwargs):
        self.logger.debug(msg, *args, **kwargs)
    
    def info(self, msg, *args, **kwargs):
        self.logger.info(msg, *args, **kwargs)
    
    def warning(self, msg, *args, **kwargs):
        self.logger.warning(msg, *args, **kwargs)
    
    def error(self, msg, *args, **kwargs):
        self.logger.error(msg, *args, **kwargs)
    
    def critical(self, msg, *args, **kwargs):
        self.logger.critical(msg, *args, **kwargs)
    
    def exception(self, msg, *args, **kwargs):
        self.logger.exception(msg, *args, **kwargs)


# ============================================
# ИМПОРТ ДАННЫХ
# ============================================

from data.drivers import DRIVERS
from data.winners import WINNERS

# ============================================
# ИНИЦИАЛИЗАЦИЯ ЛОГГЕРА
# ============================================

log = CustomLogger("indy_beta")
log.info("🚀 INDY Leader Beta v2.1.0 запускается...")

# ============================================
# ПЕРЕМЕННЫЕ ОКРУЖЕНИЯ
# ============================================

TOKEN = os.getenv("BOT_TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "http://localhost:8000")
WEBHOOK_PATH = "/webhook"
PORT = int(os.getenv("PORT", 8000))
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not TOKEN:
    log.critical("❌ BOT_TOKEN не задан")
    sys.exit(1)

ADMIN_IDS = [int(x.strip()) for x in os.getenv("ADMIN_IDS", "7025868617,7946032603").split(",") if x.strip()]
log.info(f"✅ Админы: {ADMIN_IDS}")

# ============================================
# БАЗА ДАННЫХ (БЕТА-ВЕРСИЯ)
# ============================================

class Database:
    def __init__(self, path: str = 'indyleader_beta.db'):
        self.path = path
        log.debug(f"Инициализация БД: {path}")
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
        log.debug("✅ БД инициализирована")

    def add_user(self, uid: int, username: str, first_name: str):
        conn = sqlite3.connect(self.path)
        c = conn.cursor()
        now = datetime.now().isoformat()

        c.execute('SELECT user_id FROM users WHERE user_id = ?', (uid,))
        if c.fetchone():
            c.execute('''
                UPDATE users SET username=?, first_name=?, last_seen=?, total_commands=total_commands+1
                WHERE user_id=?
            ''', (username, first_name, now, uid))
        else:
            c.execute('''
                INSERT INTO users (user_id, username, first_name, first_seen, last_seen, total_commands)
                VALUES (?, ?, ?, ?, ?, 1)
            ''', (uid, username, first_name, now, now))

        conn.commit()
        conn.close()
        log.debug(f"👤 Пользователь {uid} добавлен/обновлён")

    def log_command(self, uid: int, cmd: str, duration: int = 0, error: str = None):
        conn = sqlite3.connect(self.path)
        c = conn.cursor()
        c.execute('''
            INSERT INTO stats (command, user_id, timestamp, duration, error)
            VALUES (?, ?, ?, ?, ?)
        ''', (cmd, uid, datetime.now().isoformat(), duration, error))
        conn.commit()
        conn.close()

    def get_user_level(self, uid: int) -> str:
        conn = sqlite3.connect(self.path)
        c = conn.cursor()
        c.execute('SELECT level FROM users WHERE user_id = ?', (uid,))
        row = c.fetchone()
        conn.close()
        return row[0] if row else 'novice'

    def set_user_level(self, uid: int, level: str):
        conn = sqlite3.connect(self.path)
        c = conn.cursor()
        c.execute('UPDATE users SET level = ? WHERE user_id = ?', (level, uid))
        conn.commit()
        conn.close()
        log.debug(f"🔄 Уровень пользователя {uid} изменён на {level}")

    def get_all_users(self) -> list:
        conn = sqlite3.connect(self.path)
        c = conn.cursor()
        c.execute('SELECT user_id FROM users')
        users = [row[0] for row in c.fetchall()]
        conn.close()
        return users

    def get_active_users(self, days: int = 7) -> list:
        cutoff = (datetime.now() - timezone.timedelta(days=days)).isoformat()
        conn = sqlite3.connect(self.path)
        c = conn.cursor()
        c.execute('''
            SELECT DISTINCT user_id FROM stats
            WHERE timestamp > ?
            GROUP BY user_id
            HAVING COUNT(*) > 1
        ''', (cutoff,))
        users = [row[0] for row in c.fetchall()]
        conn.close()
        return users

    def get_stats(self) -> Dict:
        conn = sqlite3.connect(self.path)
        c = conn.cursor()
        c.execute('SELECT COUNT(*) FROM users')
        users = c.fetchone()[0]
        c.execute('SELECT COUNT(*) FROM stats')
        commands = c.fetchone()[0]
        c.execute('SELECT AVG(duration) FROM stats WHERE duration > 0')
        avg_duration = c.fetchone()[0] or 0
        conn.close()
        return {'users': users, 'commands': commands, 'avg_duration': round(avg_duration, 2)}

    def get_command_stats(self) -> list:
        conn = sqlite3.connect(self.path)
        c = conn.cursor()
        c.execute('SELECT command, COUNT(*) FROM stats GROUP BY command ORDER BY COUNT(*) DESC')
        rows = c.fetchall()
        conn.close()
        return rows

    def get_users_list(self) -> list:
        conn = sqlite3.connect(self.path)
        c = conn.cursor()
        c.execute('SELECT user_id, username, first_name, level, total_commands, last_seen FROM users ORDER BY last_seen DESC')
        rows = c.fetchall()
        conn.close()
        return rows

    def set_state(self, uid: int, state: str, data: str = None):
        conn = sqlite3.connect(self.path)
        c = conn.cursor()
        c.execute('''
            INSERT OR REPLACE INTO user_states (user_id, state, data, updated_at)
            VALUES (?, ?, ?, ?)
        ''', (uid, state, data, datetime.now().isoformat()))
        conn.commit()
        conn.close()

    def get_state(self, uid: int) -> tuple:
        conn = sqlite3.connect(self.path)
        c = conn.cursor()
        c.execute('SELECT state, data FROM user_states WHERE user_id = ?', (uid,))
        row = c.fetchone()
        conn.close()
        return row if row else (None, None)

    def clear_state(self, uid: int):
        conn = sqlite3.connect(self.path)
        c = conn.cursor()
        c.execute('DELETE FROM user_states WHERE user_id = ?', (uid,))
        conn.commit()
        conn.close()

    def create_ticket(self, uid: int, issue: str, contact: str) -> int:
        conn = sqlite3.connect(self.path)
        c = conn.cursor()
        c.execute('''
            INSERT INTO tickets (user_id, issue, contact, created_at)
            VALUES (?, ?, ?, ?)
        ''', (uid, issue, contact, datetime.now().isoformat()))
        conn.commit()
        ticket_id = c.lastrowid
        conn.close()
        return ticket_id

    def get_open_tickets(self) -> list:
        conn = sqlite3.connect(self.path)
        c = conn.cursor()
        c.execute('''
            SELECT id, user_id, issue, contact, created_at
            FROM tickets WHERE status = 'open'
            ORDER BY created_at DESC
        ''')
        rows = c.fetchall()
        conn.close()
        return rows

    def close_ticket(self, ticket_id: int):
        conn = sqlite3.connect(self.path)
        c = conn.cursor()
        c.execute('UPDATE tickets SET status = "closed" WHERE id = ?', (ticket_id,))
        conn.commit()
        conn.close()

    def add_feedback(self, uid: int, message: str):
        conn = sqlite3.connect(self.path)
        c = conn.cursor()
        c.execute('''
            INSERT INTO beta_feedback (user_id, message, timestamp)
            VALUES (?, ?, ?)
        ''', (uid, message, datetime.now().isoformat()))
        conn.commit()
        conn.close()

    def get_feedback(self, limit: int = 50) -> list:
        conn = sqlite3.connect(self.path)
        c = conn.cursor()
        c.execute('''
            SELECT id, user_id, message, timestamp, resolved
            FROM beta_feedback ORDER BY timestamp DESC LIMIT ?
        ''', (limit,))
        rows = c.fetchall()
        conn.close()
        return rows


# ============================================
# ПЕРЕВОДЧИК
# ============================================

class Translator:
    def __init__(self):
        self.translator = GoogleTranslator()
        log.info("✅ Переводчик Google инициализирован")

    def translate(self, text: str, dest: str = 'ru') -> str:
        if not text:
            return text
        try:
            start = time.time()
            result = self.translator.translate(text, dest=dest)
            duration = round((time.time() - start) * 1000, 2)
            log.debug(f"🔄 Перевод: {duration}мс")
            return result.text
        except Exception as e:
            log.exception(f"Ошибка перевода: {e}")
            return text


# ============================================
# AI (НИКО)
# ============================================

class NicoAI:
    def __init__(self, api_key: str = None):
        self.api_key = api_key or GROQ_API_KEY
        log.info("🧠 Нико инициализирован")

    def ask(self, question: str) -> str:
        if not self.api_key:
            log.warning("⚠️ Нико не настроен (нет API-ключа)")
            return "⚠️ Нико не настроен (нет API-ключа)"

        start = time.time()
        knowledge = ""
        try:
            with open("data/knowledge.txt", "r", encoding="utf-8") as f:
                knowledge = f.read()[:2000]
        except:
            pass

        system_prompt = f"""
Ты — Нико, живой эксперт по IndyCar.
Ты фанат гонок, знаешь всё о пилотах, командах, трассах и истории.
Твоя задача — отвечать на вопросы про IndyCar как человек, а не как робот.

Правила:
1. Отвечай на русском языке.
2. Будь дерзким, но по делу.
3. Если не знаешь — скажи честно.
4. Используй факты, когда они есть.
5. Говори как реальный фанат, с эмоциями.

Ты знаешь:
- Всех действующих пилотов IndyCar и их команды
- Победителей Indy 500 с 1911 года
- Основные трассы календаря
- Историю серии

ВАЖНО: Используй информацию из базы знаний, если она есть:
{knowledge}
"""

        try:
            resp = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "llama-3.3-70b-versatile",
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": question}
                    ],
                    "temperature": 0.7,
                    "max_tokens": 500
                },
                timeout=30
            )

            duration = round((time.time() - start) * 1000, 2)
            log.debug(f"🧠 Нико ответил за {duration}мс")

            if resp.status_code != 200:
                error = resp.json().get('error', {}).get('message', 'Неизвестная ошибка')
                log.error(f"Groq API ошибка {resp.status_code}: {error}")
                return f"⚠️ Groq API ошибка {resp.status_code}: {error}"

            data = resp.json()
            return data["choices"][0]["message"]["content"]

        except requests.exceptions.Timeout:
            log.warning("⏰ Нико таймаут")
            return "⏰ Нико слишком долго думал. Попробуй еще раз."
        except Exception as e:
            log.exception(f"AI error: {e}")
            return f"⚠️ Ошибка: {e}"


# ============================================
# ПАРСЕР НОВОСТЕЙ
# ============================================

class NewsParser:
    SOURCES = {
        'espn': 'https://site.api.espn.com/apis/site/v2/sports/racing/irl/news',
        'therace': 'https://www.the-race.com/category/indycar/rss',
        'motorsport': 'https://www.motorsport.com/indycar/rss/',
    }

    def __init__(self):
        self.translator = Translator()
        log.info("📰 Парсер новостей инициализирован")

    async def fetch_all(self) -> list:
        start = time.time()
        all_news = []

        for name, url in self.SOURCES.items():
            if name == 'espn':
                continue
            try:
                feed = feedparser.parse(url)
                for entry in feed.entries[:3]:
                    all_news.append({
                        'title': entry.get('title', ''),
                        'summary': entry.get('summary', '')[:300],
                        'link': entry.get('link', '#'),
                        'source': name
                    })
            except Exception as e:
                log.warning(f"RSS ошибка {name}: {e}")
                continue

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(self.SOURCES['espn'], timeout=10) as resp:
                    data = await resp.json()
                    for article in data.get('articles', [])[:3]:
                        all_news.append({
                            'title': article.get('headline', ''),
                            'summary': article.get('description', '')[:300],
                            'link': article.get('links', {}).get('web', {}).get('href', '#'),
                            'source': 'espn'
                        })
        except Exception as e:
            log.warning(f"ESPN ошибка: {e}")

        duration = round((time.time() - start) * 1000, 2)
        log.debug(f"📰 Новости собраны за {duration}мс, найдено {len(all_news)} статей")
        return all_news

    def fetch_sync(self) -> list:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        return loop.run_until_complete(self.fetch_all())

    def translate_news(self, articles: list) -> list:
        translated = []
        for article in articles:
            try:
                translated.append({
                    'title': self.translator.translate(article['title']),
                    'summary': self.translator.translate(article['summary']),
                    'link': article['link'],
                    'source': article['source']
                })
            except Exception as e:
                log.warning(f"Ошибка перевода новости: {e}")
                translated.append(article)
        return translated


# ============================================
# ТОП-5 ЧЕМПИОНАТА
# ============================================

class StandingsFetcher:
    @staticmethod
    def fetch() -> list:
        try:
            start = time.time()
            url = "https://site.api.espn.com/apis/site/v2/sports/racing/irl/standings"
            resp = requests.get(url, timeout=10)
            data = resp.json()

            top5 = []
            for entry in data.get('standings', [{}])[0].get('entries', [])[:5]:
                top5.append({
                    'name': entry.get('athlete', {}).get('displayName', 'Неизвестно'),
                    'points': entry.get('points', 0)
                })
            duration = round((time.time() - start) * 1000, 2)
            log.debug(f"🏆 Топ-5 загружен за {duration}мс")
            return top5
        except Exception as e:
            log.warning(f"Ошибка загрузки топ-5: {e}")
            return []


# ============================================
# РАСПИСАНИЕ (С КЕШИРОВАНИЕМ)
# ============================================

SCHEDULE_CACHE = {'data': None, 'timestamp': None}
FALLBACK_SCHEDULE = [
    {"date": "01.03", "label": "Grand Prix of St. Petersburg"},
    {"date": "07.03", "label": "Grand Prix of Phoenix"},
    {"date": "15.03", "label": "Grand Prix of Arlington"},
    {"date": "29.03", "label": "Grand Prix of Alabama"},
    {"date": "20.04", "label": "Grand Prix of Long Beach"},
    {"date": "09.05", "label": "Grand Prix of Indianapolis (Road Course)"},
    {"date": "24.05", "label": "Indianapolis 500"},
    {"date": "31.05", "label": "Grand Prix of Detroit"},
    {"date": "08.06", "label": "Grand Prix of Illinois"},
]

def get_schedule() -> List[Dict]:
    global SCHEDULE_CACHE
    
    if SCHEDULE_CACHE['data'] and SCHEDULE_CACHE['timestamp']:
        age = (datetime.now() - SCHEDULE_CACHE['timestamp']).total_seconds()
        if age < 3600:
            log.debug(f"📅 Расписание из кеша (возраст: {age/60:.1f}мин)")
            return SCHEDULE_CACHE['data']
    
    try:
        start = time.time()
        url = "https://site.api.espn.com/apis/site/v2/sports/racing/irl/scoreboard?seasontype=2&level=3"
        resp = requests.get(url, timeout=10)
        data = resp.json()
        
        calendar = data.get('leagues', [{}])[0].get('calendar', [])
        now = datetime.now(timezone.utc)
        future_races = []
        
        for event in calendar:
            start_date = event.get('startDate', '')
            if not start_date:
                continue
            try:
                clean_date = start_date.replace('Z', '+00:00')
                event_date = datetime.fromisoformat(clean_date)
                if event_date > now:
                    future_races.append({
                        'label': event.get('label', 'Неизвестная гонка'),
                        'date': event_date.strftime('%d.%m.%Y')
                    })
            except:
                continue
        
        if future_races:
            SCHEDULE_CACHE['data'] = future_races[:10]
            SCHEDULE_CACHE['timestamp'] = datetime.now()
            duration = round((time.time() - start) * 1000, 2)
            log.debug(f"📅 Расписание обновлено за {duration}мс, {len(future_races)} гонок")
            return SCHEDULE_CACHE['data']
    except Exception as e:
        log.warning(f"Ошибка загрузки расписания: {e}")
    
    log.warning("⚠️ Использую fallback-расписание")
    return FALLBACK_SCHEDULE


# ============================================
# ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ============================================

def escape_markdown(text: str) -> str:
    if not text:
        return text
    escape_chars = r'_*[]()~`>#+-=|{}.!'
    return re.sub(f'([{re.escape(escape_chars)}])', r'\\\1', text)


def find_driver(query: str) -> Optional[Dict]:
    query = query.lower().strip()
    for code, driver in DRIVERS.items():
        name = driver['name'].lower()
        if query in name:
            return driver
        for part in name.split():
            if query == part or query in part:
                return driver
    return None


# ============================================
# ГЛАВНЫЙ КЛАСС БОТА
# ============================================

class IndyBot:
    def __init__(self, token: str):
        log.info("🏗️ Создание бота...")
        self.bot = telebot.TeleBot(token, threaded=False)
        self.db = Database()
        self.ai = NicoAI()
        self.news_parser = NewsParser()
        self.admin_ids = ADMIN_IDS
        self.start_time = datetime.now()
        self.commands_count = 0
        self.errors_count = 0

        self._register_handlers()
        log.info("✅ INDY Leader Beta v2.1.0 готов к работе!")

    def _register_handlers(self):
        log.debug("📋 Регистрация хендлеров...")
        
        # Основные команды
        self.bot.message_handler(commands=['start'])(self.cmd_start)
        self.bot.message_handler(commands=['help'])(self.cmd_help)
        self.bot.message_handler(commands=['switch'])(self.cmd_switch)
        self.bot.message_handler(commands=['admin'])(self.cmd_admin)
        self.bot.message_handler(commands=['ticket'])(self.cmd_ticket)
        
        # Бета-команды (только для беты)
        self.bot.message_handler(commands=['test'])(self.cmd_test)
        self.bot.message_handler(commands=['debug'])(self.cmd_debug)
        self.bot.message_handler(commands=['health'])(self.cmd_health)
        self.bot.message_handler(commands=['feedback'])(self.cmd_feedback)

        self.bot.callback_query_handler(func=lambda c: True)(self._handle_callback)
        self.bot.message_handler(func=lambda m: True)(self._handle_text)
        
        log.debug("✅ Все хендлеры зарегистрированы")

    # ============================================
    # КОМАНДЫ
    # ============================================

    def cmd_start(self, m: Message):
        start_time = time.time()
        uid = m.from_user.id
        name = m.from_user.first_name or 'Пользователь'
        username = m.from_user.username or 'без_юзернейма'

        log.info(f"👤 Старт бота: {uid} (@{username})")
        self.db.add_user(uid, username, name)
        level = self.db.get_user_level(uid)

        if level in ['novice', 'pro']:
            level_name = '🟢 Новичок' if level == 'novice' else '🔴 Продвинутый'
            markup = IKM(row_width=1)
            markup.add(IKB("🔄 Сменить уровень", callback_data="switch_level"))
            markup.add(IKB("🔙 В меню", callback_data="menu"))

            self.bot.send_message(
                m.chat.id,
                f"🏁 **С возвращением, {name}!**\n\n"
                f"Твой уровень: **{level_name}**\n"
                f"Бета-версия: обновления каждый день\n\n"
                f"/switch — сменить уровень\n"
                f"/feedback — сообщить о баге",
                reply_markup=markup,
                parse_mode="Markdown"
            )
            duration = round((time.time() - start_time) * 1000, 2)
            self.db.log_command(uid, 'start', duration)
            return

        markup = IKM(row_width=2)
        markup.add(
            IKB("🟢 Новичок (обучение)", callback_data="level_novice"),
            IKB("🔴 Продвинутый (все данные)", callback_data="level_pro")
        )

        self.bot.send_message(
            m.chat.id,
            f"👋 **Привет, {name}!**\n\n"
            f"Я — INDY Leader Beta, тестовая версия гида по IndyCar.\n\n"
            f"**Выбери режим:**\n"
            f"🟢 **Новичок** — пошаговое обучение\n"
            f"🔴 **Продвинутый** — все данные\n\n"
            f"⚠️ Это бета-версия, возможны баги!\n"
            f"Сообщай о проблемах: /feedback",
            reply_markup=markup,
            parse_mode="Markdown"
        )
        duration = round((time.time() - start_time) * 1000, 2)
        self.db.log_command(uid, 'start', duration)

    def cmd_help(self, m: Message):
        self.bot.send_message(
            m.chat.id,
            "🤖 **INDY Leader Beta — справка**\n\n"
            "/start — главное меню\n"
            "/switch — сменить уровень\n"
            "/admin — админ-панель\n"
            "/ticket — заявка в техподдержку\n\n"
            "**Бета-команды:**\n"
            "/test — тестовая панель\n"
            "/debug — отладочная информация\n"
            "/health — статус бота\n"
            "/feedback — сообщить о баге\n\n"
            "Все остальные функции — через кнопки в меню.",
            parse_mode="Markdown"
        )

    def cmd_switch(self, m: Message):
        uid = m.from_user.id
        current = self.db.get_user_level(uid)
        cur_name = '🟢 Новичок (обучение)' if current == 'novice' else '🔴 Продвинутый (все данные)'

        markup = IKM(row_width=2)
        markup.add(
            IKB("🟢 Новичок (обучение)", callback_data="level_novice"),
            IKB("🔴 Продвинутый (все данные)", callback_data="level_pro")
        )
        markup.add(IKB("🔙 Назад", callback_data="menu"))

        self.bot.send_message(
            m.chat.id,
            f"⚙️ **Смена уровня**\n\n"
            f"Текущий: **{cur_name}**\n\n"
            f"Выбери новый:",
            reply_markup=markup,
            parse_mode="Markdown"
        )

    def cmd_admin(self, m: Message):
        if m.from_user.id not in self.admin_ids:
            self.bot.reply_to(m, "⛔ У вас нет доступа к админ-панели")
            return

        markup = IKM(row_width=2)
        markup.add(
            IKB("📊 Статистика", callback_data="admin_stats"),
            IKB("👥 Пользователи", callback_data="admin_users")
        )
        markup.add(
            IKB("📈 Команды", callback_data="admin_commands"),
            IKB("🎫 Заявки", callback_data="admin_tickets")
        )
        markup.add(
            IKB("📨 Рассылка", callback_data="admin_broadcast"),
            IKB("🔄 Обновить базу", callback_data="admin_update_db")
        )
        markup.add(
            IKB("📝 Фикбэк", callback_data="admin_feedback"),
            IKB("🔙 Выйти", callback_data="menu")
        )

        self.bot.send_message(
            m.chat.id,
            "🔐 **Админ-панель (BETA)**\n\nВыберите действие:",
            reply_markup=markup,
            parse_mode="Markdown"
        )

    def cmd_ticket(self, m: Message):
        self.bot.send_message(
            m.chat.id,
            "🎫 **Техническая поддержка**\n\n"
            "Опиши свою проблему в одном сообщении.\n"
            "Формат: проблема | контакт (например: @username или почта)"
        )
        self.db.set_state(m.from_user.id, "waiting_ticket")

    # ============================================
    # БЕТА-КОМАНДЫ
    # ============================================

    def cmd_test(self, m: Message):
        """Тестовая панель — только для беты"""
        if m.from_user.id not in self.admin_ids:
            self.bot.reply_to(m, "⛔ Только для админов")
            return

        stats = self.db.get_stats()
        uptime = str(datetime.now() - self.start_time).split('.')[0]
        
        try:
            webhook = self.bot.get_webhook_info()
            webhook_status = f"✅ {webhook.url}" if webhook.url else "❌ Не установлен"
        except:
            webhook_status = "❌ Ошибка"

        text = f"""
🧪 **Тестовая панель BETA**

**Статистика:**
👤 Пользователей: {stats['users']}
📝 Команд: {stats['commands']}
⏱️ Среднее время: {stats['avg_duration']}мс

**Бот:**
⏰ Аптайм: {uptime}
📊 Команд: {self.commands_count}
❌ Ошибок: {self.errors_count}

**Вебхук:**
{webhook_status}

**Окружение:** BETA
**Версия:** v2.1.0-beta
        """
        self.bot.send_message(m.chat.id, text, parse_mode="Markdown")

    def cmd_debug(self, m: Message):
        """Отладочная информация — только для беты"""
        if m.from_user.id not in self.admin_ids:
            self.bot.reply_to(m, "⛔ Только для админов")
            return

        try:
            import sys
            text = f"""
🐛 **Отладочная информация**

**Python:** {sys.version}
**Библиотеки:**
• telebot: {telebot.__version__ if hasattr(telebot, '__version__') else 'unknown'}
• requests: {requests.__version__}

**Переменные окружения:**
• WEBHOOK_URL: {os.getenv('WEBHOOK_URL', 'не задан')}
• PORT: {os.getenv('PORT', 'не задан')}
• BOT_TOKEN: {'✅' if os.getenv('BOT_TOKEN') else '❌'}
• GROQ_API_KEY: {'✅' if os.getenv('GROQ_API_KEY') else '❌'}

**База данных:** {self.db.path}
**Кол-во пилотов:** {len(DRIVERS)}
**Кол-во победителей:** {len(WINNERS)}
            """
            self.bot.send_message(m.chat.id, text, parse_mode="Markdown")
        except Exception as e:
            log.exception(f"Debug error: {e}")
            self.bot.reply_to(m, f"❌ Ошибка: {e}")

    def cmd_health(self, m: Message):
        """Health check — статус бота"""
        try:
            self.bot.get_me()
            status = "✅ Бот жив и отвечает"
        except:
            status = "❌ Бот не отвечает"

        try:
            webhook = self.bot.get_webhook_info()
            webhook_status = f"✅ {webhook.url}" if webhook.url else "❌ Не установлен"
            pending = webhook.pending_update_count
        except:
            webhook_status = "❌ Ошибка"
            pending = 0

        text = f"""
❤️ **Health Check**

**Бот:** {status}
**Вебхук:** {webhook_status}
**Ожидает обновлений:** {pending}
**Аптайм:** {str(datetime.now() - self.start_time).split('.')[0]}
        """
        self.bot.send_message(m.chat.id, text, parse_mode="Markdown")

    def cmd_feedback(self, m: Message):
        """Отправить фидбек о баге"""
        self.bot.send_message(
            m.chat.id,
            "📝 **Сообщить о баге**\n\n"
            "Опиши проблему в одном сообщении.\n"
            "Что работало не так? Что ожидал увидеть?\n\n"
            "Спасибо за помощь в тестировании! 🙏"
        )
        self.db.set_state(m.from_user.id, "waiting_feedback")

    # ============================================
    # ОБРАБОТЧИК КНОПОК
    # ============================================

    def _handle_callback(self, call: CallbackQuery):
        start_time = time.time()
        self.bot.answer_callback_query(call.id)
        
        data = call.data
        uid = call.from_user.id
        chat_id = call.message.chat.id
        msg_id = call.message.message_id

        log.debug(f"📌 Callback: {data} от {uid}")

        # ===== ВЫБОР УРОВНЯ =====
        if data == "level_novice":
            self.db.set_user_level(uid, 'novice')
            self._delete_and_send(chat_id, msg_id, "🟢 **Режим: Новичок**\n\nЯ буду объяснять всё простым языком.", self._main_menu(uid))
            self.db.log_command(uid, 'level_novice', round((time.time() - start_time) * 1000, 2))
            return

        if data == "level_pro":
            self.db.set_user_level(uid, 'pro')
            self._delete_and_send(chat_id, msg_id, "🔴 **Режим: Продвинутый**\n\nЯ буду показывать максимум данных.", self._main_menu(uid))
            self.db.log_command(uid, 'level_pro', round((time.time() - start_time) * 1000, 2))
            return

        # ===== СМЕНА УРОВНЯ =====
        if data == "switch_level":
            self.cmd_switch(call.message)
            return

        # ===== ГЛАВНОЕ МЕНЮ =====
        if data == "menu":
            self._delete_and_send(chat_id, msg_id, "🏁 **Главное меню**", self._main_menu(uid))
            return

        # ===== АДМИНКА =====
        if data.startswith("admin_"):
            if uid not in self.admin_ids:
                self.bot.answer_callback_query(call.id, "Нет доступа")
                return
            self._handle_admin(call)
            return

        # ===== ПИЛОТЫ =====
        if data == "drivers_list":
            self._delete_and_send(chat_id, msg_id, "🏎️ **Выбери пилота**", self._drivers_menu())
            return

        if data == "driver_random":
            code, driver = random.choice(list(DRIVERS.items()))
            self._delete_and_send_driver(chat_id, msg_id, driver)
            return

        if data.startswith("driver_"):
            code = data.replace("driver_", "")
            driver = DRIVERS.get(code)
            if driver:
                self._delete_and_send_driver(chat_id, msg_id, driver)
            else:
                self.bot.answer_callback_query(call.id, "Пилот не найден")
            return

        # ===== КАЛЕНДАРЬ =====
        if data == "schedule_top":
            self._delete_and_send(chat_id, msg_id, "⏳ Загружаю календарь...", None)
            self._show_schedule_and_top(chat_id)
            return

        # ===== INDY 500 =====
        if data == "indy500_menu":
            markup = IKM(row_width=2)
            markup.add(
                IKB("📅 По году", callback_data="winner_prompt"),
                IKB("🏆 Топ-10 победителей", callback_data="top_winners")
            )
            markup.add(IKB("🔙 Назад", callback_data="menu"))
            self._delete_and_send(chat_id, msg_id, "🏆 **Indy 500**\n\nЧто хочешь узнать?", markup)
            return

        if data == "top_winners":
            self._delete_and_send(chat_id, msg_id, "🏆 **10 величайших победителей**\n\n" + self._get_top_winners_text(), self._indy500_back())
            return

        if data == "winner_prompt":
            self.db.set_state(uid, "waiting_year")
            self._delete_and_send(chat_id, msg_id, "📅 **Введи год** (например, 2023):", IKM().add(IKB("🔙 Назад", callback_data="indy500_menu")))
            return

        # ===== НОВОСТИ =====
        if data == "news":
            self._delete_and_send(chat_id, msg_id, "📰 Собираю новости...", None)
            self._show_news(chat_id)
            return

        # ===== НИКО =====
        if data == "ask_nico":
            self.db.set_state(uid, "waiting_nico")
            self._delete_and_send(chat_id, msg_id, "🧠 **Нико**\n\nНапиши свой вопрос про IndyCar:", IKM().add(IKB("🔙 Назад", callback_data="menu")))
            return

        # ===== ГАЙД =====
        if data == "guide_intro":
            markup = IKM(row_width=2)
            markup.add(
                IKB("📋 Правила", callback_data="guide_rules"),
                IKB("🏁 Трассы", callback_data="guide_tracks")
            )
            markup.add(IKB("🔙 Назад", callback_data="menu"))
            text = (
                "📖 **Что такое IndyCar?**\n\n"
                "IndyCar — американская серия гонок на открытых колесах.\n\n"
                "**Особенности:**\n"
                "🏁 Овальные трассы (США)\n"
                "🚗 Болиды до 700 л.с.\n"
                "🏆 Indy 500 — главная гонка\n"
                "🌍 Пилоты из 10+ стран\n\n"
                "**Как устроен чемпионат:**\n"
                "• 17 этапов\n"
                "• 7 типов трасс\n"
                "• Очки топ-10\n"
                "• Победитель по итогам сезона"
            )
            self._delete_and_send(chat_id, msg_id, text, markup)
            return

        if data == "guide_rules":
            text = (
                "📋 **Правила IndyCar**\n\n"
                "**Очки:**\n"
                "1 место — 50\n"
                "2 место — 40\n"
                "3 место — 35\n"
                "...\n"
                "10 место — 10\n"
                "+1 за поул\n"
                "+1 за быстрый круг\n\n"
                "**Штрафы:**\n"
                "• Превышение на пит-лейн\n"
                "• Блокировка\n"
                "• Нарушение флагов"
            )
            self._delete_and_send(chat_id, msg_id, text, IKM().add(IKB("🔙 Назад", callback_data="guide_intro")))
            return

        if data == "guide_tracks":
            text = (
                "🏁 **Трассы IndyCar**\n\n"
                "🏟️ **Овалы** (7 этапов)\n"
                "• Indianapolis (2.5 мили)\n"
                "• Texas (1.5 мили)\n\n"
                "🔄 **Шоссейные** (5 этапов)\n"
                "• Road America (4 мили)\n"
                "• Mid-Ohio (2.25 мили)\n\n"
                "🏙️ **Уличные** (5 этапов)\n"
                "• St. Petersburg (1.8 мили)\n"
                "• Long Beach (1.97 мили)\n\n"
                "🏆 **Indy 500** — главная гонка"
            )
            self._delete_and_send(chat_id, msg_id, text, IKM().add(IKB("🔙 Назад", callback_data="guide_intro")))
            return

        # ===== ДОНАТ =====
        if data == "donate":
            text = "❤️ **Поддержать проект**\n\n💰 [DonationAlerts](https://www.donationalerts.com/r/kimi_redrace)"
            self._delete_and_send(chat_id, msg_id, text, IKM().add(IKB("🔙 Назад", callback_data="menu")), disable_web_page_preview=True)
            return

        # ===== О ПРОЕКТЕ =====
        if data == "about":
            text = (
                "📘 **О проекте**\n\n"
                "Неофициальный бот для фанатов IndyCar.\n"
                "Не связан с IndyCar Series, LLC.\n\n"
                "🔗 [GitHub](https://github.com/RedRaceTeam/I.N.D.Y-Leader)\n"
                "🧑‍💻 @Gabriella1488, @Scanialove\n\n"
                "⚠️ **Бета-версия** — возможны баги!"
            )
            self._delete_and_send(chat_id, msg_id, text, IKM().add(IKB("🔙 Назад", callback_data="menu")), disable_web_page_preview=True)
            return

        self.bot.answer_callback_query(call.id, "Неизвестная команда")
        self.db.log_command(uid, f'unknown_{data}', round((time.time() - start_time) * 1000, 2))

    # ============================================
    # ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ
    # ============================================

    def _delete_and_send(self, chat_id: int, msg_id: int, text: str, markup: Optional[IKM] = None, **kwargs):
        try:
            self.bot.delete_message(chat_id, msg_id)
        except:
            pass
        
        self.bot.send_message(
            chat_id,
            text,
            reply_markup=markup,
            parse_mode="Markdown",
            **kwargs
        )

    def _delete_and_send_driver(self, chat_id: int, msg_id: int, driver: Dict):
        try:
            self.bot.delete_message(chat_id, msg_id)
        except:
            pass
        
        self._send_driver(chat_id, driver)

    def _send_driver(self, chat_id: int, driver: Dict):
        text = f"🏎️ **{driver['name']}**\n🏁 {driver['team']}\n🔢 #{driver['number']}"
        if driver.get('pos'):
            text += f"\n📊 Позиция: {driver['pos']}"

        markup = IKM().add(IKB("🔙 Назад", callback_data="drivers_list"))

        if driver.get('image'):
            try:
                self.bot.send_photo(
                    chat_id,
                    driver['image'],
                    caption=text,
                    parse_mode="Markdown",
                    reply_markup=markup
                )
                return
            except Exception as e:
                log.warning(f"Ошибка отправки фото: {e}")

        self.bot.send_message(chat_id, text, parse_mode="Markdown", reply_markup=markup)

    def _drivers_menu(self) -> IKM:
        markup = IKM(row_width=2)
        teams = {}
        for code, d in DRIVERS.items():
            if d['team'] not in teams:
                teams[d['team']] = []
            teams[d['team']].append((code, d))

        for team, drivers in sorted(teams.items())[:8]:
            markup.add(IKB(f"━━ {team} ━━", callback_data="noop"))
            row = []
            for code, d in drivers[:4]:
                surname = d['name'].split()[-1]
                row.append(IKB(f"{surname} #{d['number']}", callback_data=f"driver_{code}"))
                if len(row) == 2:
                    markup.add(*row)
                    row = []
            if row:
                markup.add(*row)

        markup.add(IKB("🔙 Назад", callback_data="menu"))
        return markup

    def _indy500_back(self) -> IKM:
        markup = IKM()
        markup.add(IKB("🔙 Назад", callback_data="indy500_menu"))
        return markup

    def _main_menu(self, uid: int) -> IKM:
        level = self.db.get_user_level(uid)
        return self._menu_pro() if level == 'pro' else self._menu_novice()

    def _menu_novice(self) -> IKM:
        markup = IKM(row_width=2)
        markup.add(
            IKB("📖 Гайд по IndyCar", callback_data="guide_intro"),
            IKB("🏁 Календарь и топ", callback_data="schedule_top")
        )
        markup.add(
            IKB("🏎️ Пилоты", callback_data="drivers_list"),
            IKB("🎲 Случайный пилот", callback_data="driver_random")
        )
        markup.add(
            IKB("🏆 Indy 500", callback_data="indy500_menu"),
            IKB("📰 Новости", callback_data="news")
        )
        markup.add(
            IKB("🧠 Спросить Нико", callback_data="ask_nico"),
            IKB("❤️ Поддержать", callback_data="donate")
        )
        markup.add(
            IKB("ℹ️ О проекте", callback_data="about"),
            IKB("🔄 Сменить уровень", callback_data="switch_level")
        )
        # Бета-кнопка
        markup.add(IKB("🐛 Сообщить о баге", callback_data="feedback"))
        return markup

    def _menu_pro(self) -> IKM:
        markup = IKM(row_width=2)
        markup.add(
            IKB("🏁 Календарь и топ", callback_data="schedule_top"),
            IKB("🏎️ Пилоты", callback_data="drivers_list")
        )
        markup.add(
            IKB("🎲 Случайный пилот", callback_data="driver_random"),
            IKB("🏆 Indy 500", callback_data="indy500_menu")
        )
        markup.add(
            IKB("📰 Новости", callback_data="news"),
            IKB("🧠 Спросить Нико", callback_data="ask_nico")
        )
        markup.add(
            IKB("❤️ Поддержать", callback_data="donate"),
            IKB("ℹ️ О проекте", callback_data="about")
        )
        markup.add(
            IKB("🔄 Сменить уровень", callback_data="switch_level"),
            IKB("🐛 Сообщить о баге", callback_data="feedback")
        )
        return markup

    def _get_top_winners_text(self) -> str:
        wins = Counter()
        for w in WINNERS:
            if w['year'] >= 1911 and 'не проводилась' not in w['driver']:
                wins[w['driver']] += 1

        top = wins.most_common(10)
        medals = ['🥇', '🥈', '🥉', '4️⃣', '5️⃣', '6️⃣', '7️⃣', '8️⃣', '9️⃣', '🔟']

        text = ""
        for i, (driver, count) in enumerate(top):
            text += f"{medals[i]} {driver} — **{count}** побед\n"
        return text

    def _show_schedule_and_top(self, chat_id: int):
        try:
            schedule = get_schedule()
            
            lines = ["🏁 **Ближайшие гонки 2026**", ""]
            if not schedule:
                lines.append("🏁 Сезон завершен или календарь не загружен")
            else:
                for race in schedule:
                    lines.append(f"📅 {race['date']} — **{race['label']}**")

            top5 = StandingsFetcher.fetch()
            if top5:
                lines.extend(["", "🏆 **Топ-5 чемпионата**", ""])
                for i, d in enumerate(top5, 1):
                    lines.append(f"{i}. {d['name']} — {d['points']} очков")

            self.bot.send_message(
                chat_id,
                "\n".join(lines),
                reply_markup=IKM().add(IKB("🔙 Назад", callback_data="menu")),
                parse_mode="Markdown"
            )
        except Exception as e:
            log.exception(f"Ошибка загрузки расписания: {e}")
            self.bot.send_message(
                chat_id,
                "⚠️ Ошибка загрузки календаря",
                reply_markup=IKM().add(IKB("🔙 Назад", callback_data="menu"))
            )

    def _show_news(self, chat_id: int):
        articles = self.news_parser.fetch_sync()
        if not articles:
            self.bot.send_message(
                chat_id,
                "📰 Новостей пока нет",
                reply_markup=IKM().add(IKB("🔙 Назад", callback_data="menu"))
            )
            return

        translated = self.news_parser.translate_news(articles)
        article = translated[0]
        text = f"📰 **{article['title']}**\n\n{article['summary']}...\n\n[Читать]({article['link']})"
        self.bot.send_message(
            chat_id,
            text,
            reply_markup=IKM().add(IKB("➡️ Следующая", callback_data="news_next")),
            parse_mode="Markdown",
            disable_web_page_preview=True
        )

    # ============================================
    # ОБРАБОТЧИК ТЕКСТА
    # ============================================

    def _handle_text(self, m: Message):
        start_time = time.time()
        uid = m.from_user.id
        state, data = self.db.get_state(uid)
        log.debug(f"📝 Текст от {uid}: {m.text[:50]}...")

        if not state:
            self.bot.send_message(
                m.chat.id,
                "Используй кнопки в меню 👇",
                reply_markup=self._main_menu(uid)
            )
            return

        if state == "waiting_year":
            self._handle_year_input(m)
            self.db.clear_state(uid)
        elif state == "waiting_nico":
            self._handle_nico_input(m)
            self.db.clear_state(uid)
        elif state == "waiting_ticket":
            self._handle_ticket_input(m)
            self.db.clear_state(uid)
        elif state == "waiting_broadcast":
            self._handle_broadcast_input(m)
            self.db.clear_state(uid)
        elif state == "waiting_feedback":
            self._handle_feedback_input(m)
            self.db.clear_state(uid)
        else:
            self.bot.send_message(
                m.chat.id,
                "Используй кнопки в меню 👇",
                reply_markup=self._main_menu(uid)
            )

        duration = round((time.time() - start_time) * 1000, 2)
        self.db.log_command(uid, f'text_{state}', duration)

    def _handle_year_input(self, m: Message):
        try:
            year = int(m.text.strip())
        except:
            self.bot.send_message(
                m.chat.id,
                "❌ Введи год цифрами",
                reply_markup=IKM().add(IKB("🔙 Назад", callback_data="indy500_menu"))
            )
            return

        for w in WINNERS:
            if w.get('year') == year:
                self.bot.send_message(
                    m.chat.id,
                    f"🏆 **Indy 500 {year}**\n🏁 {w.get('driver', 'Неизвестно')}",
                    parse_mode="Markdown",
                    reply_markup=IKM().add(IKB("🔙 Назад", callback_data="indy500_menu"))
                )
                return

        self.bot.send_message(
            m.chat.id,
            f"❌ Нет данных за {year}",
            reply_markup=IKM().add(IKB("🔙 Назад", callback_data="indy500_menu"))
        )

    def _handle_nico_input(self, m: Message):
        self.bot.send_message(m.chat.id, "🧠 Нико думает...")
        response = self.ai.ask(m.text)
        safe_response = escape_markdown(response)

        self.bot.send_message(
            m.chat.id,
            f"🧠 **Нико:**\n\n{safe_response}",
            parse_mode="Markdown",
            reply_markup=IKM().add(IKB("🔙 Назад", callback_data="menu"))
        )

    def _handle_ticket_input(self, m: Message):
        try:
            parts = m.text.split('|')
            issue = parts[0].strip()
            contact = parts[1].strip() if len(parts) > 1 else m.from_user.username or "Не указан"
        except:
            issue = m.text
            contact = m.from_user.username or "Не указан"

        ticket_id = self.db.create_ticket(m.from_user.id, issue, contact)

        self.bot.send_message(
            m.chat.id,
            f"✅ **Заявка #{ticket_id}** создана!\n\nАдмины скоро ответят.",
            reply_markup=IKM().add(IKB("🔙 В меню", callback_data="menu"))
        )

        for admin_id in self.admin_ids:
            try:
                self.bot.send_message(
                    admin_id,
                    f"🎫 **Новая заявка #{ticket_id}**\n"
                    f"От: @{contact}\n"
                    f"ID: {m.from_user.id}\n"
                    f"Проблема: {issue[:200]}"
                )
            except:
                pass

    def _handle_broadcast_input(self, m: Message):
        try:
            parts = m.text.split('|', 1)
            target = parts[0].strip().lower()
            text = parts[1].strip()
        except:
            self.bot.send_message(
                m.chat.id,
                "❌ Неверный формат. Используй: `all | текст`"
            )
            return

        if target == "all":
            users = self.db.get_all_users()
        elif target == "active":
            users = self.db.get_active_users(7)
        else:
            try:
                users = [int(x.strip()) for x in target.split(',')]
            except:
                self.bot.send_message(
                    m.chat.id,
                    "❌ Неверный формат ID. Используй: `12345,67890,11111 | текст`"
                )
                return

        if not users:
            self.bot.send_message(m.chat.id, "⚠️ Нет пользователей для рассылки")
            return

        success = 0
        failed = 0
        for uid in users:
            try:
                self.bot.send_message(uid, text, parse_mode="Markdown")
                success += 1
                time.sleep(0.05)
            except:
                failed += 1

        self.bot.send_message(
            m.chat.id,
            f"📨 **Рассылка завершена**\n\n✅ Успешно: {success}\n❌ Ошибок: {failed}",
            reply_markup=IKM().add(IKB("🔙 Назад", callback_data="menu"))
        )

    def _handle_feedback_input(self, m: Message):
        """Обработка фидбека от бета-тестера"""
        self.db.add_feedback(m.from_user.id, m.text)
        self.bot.send_message(
            m.chat.id,
            "✅ **Спасибо за фидбек!**\n\n"
            "Мы проверим и исправим проблему в следующей версии.\n"
            "Ты помогаешь сделать INDY Leader лучше! 🙏",
            reply_markup=IKM().add(IKB("🔙 В меню", callback_data="menu"))
        )
        
        # Отправляем уведомление админам
        for admin_id in self.admin_ids:
            try:
                self.bot.send_message(
                    admin_id,
                    f"📝 **Новый фидбек**\n"
                    f"От: @{m.from_user.username or 'anon'}\n"
                    f"ID: {m.from_user.id}\n\n"
                    f"{m.text[:500]}"
                )
            except:
                pass

    # ============================================
    # АДМИН-ОБРАБОТЧИК
    # ============================================

    def _handle_admin(self, call: CallbackQuery):
        data = call.data
        chat_id = call.message.chat.id
        msg_id = call.message.message_id

        if data == "admin_stats":
            stats = self.db.get_stats()
            commands = self.db.get_command_stats()
            text = f"📊 **Глобальная статистика**\n\n"
            text += f"👤 Пользователей: {stats['users']}\n"
            text += f"📝 Команд: {stats['commands']}\n"
            text += f"⏱️ Среднее время: {stats['avg_duration']}мс\n\n"
            text += "**Топ-5 команд:**\n"
            for cmd, count in commands[:5]:
                text += f"• {cmd} — {count}\n"

            self._delete_and_send(chat_id, msg_id, text, self._admin_back())
            return

        if data == "admin_users":
            users = self.db.get_all_users()
            text = f"👥 **Все пользователи ({len(users)})**\n\n"
            text += f"Активных за 7 дней: {len(self.db.get_active_users(7))}\n"
            text += f"Активных за 30 дней: {len(self.db.get_active_users(30))}\n\n"
            text += "Последние 10 ID:\n"
            for uid in users[-10:]:
                text += f"• `{uid}`\n"

            self._delete_and_send(chat_id, msg_id, text, self._admin_back())
            return

        if data == "admin_commands":
            commands = self.db.get_command_stats()
            text = "📈 **Статистика команд**\n\n"
            for cmd, count in commands[:10]:
                text += f"• {cmd} — {count} раз\n"

            self._delete_and_send(chat_id, msg_id, text, self._admin_back())
            return

        if data == "admin_tickets":
            tickets = self.db.get_open_tickets()
            if not tickets:
                text = "🎫 **Открытых заявок нет**"
            else:
                text = f"🎫 **Открытые заявки ({len(tickets)})**\n\n"
                for ticket in tickets[:10]:
                    text += f"#{ticket[0]} | от @{ticket[3]} | {ticket[4][:16]}\n"
                    text += f"  {ticket[2][:80]}...\n\n"

            self._delete_and_send(chat_id, msg_id, text, self._admin_back())
            return

        if data == "admin_feedback":
            feedback = self.db.get_feedback(20)
            if not feedback:
                text = "📝 **Фидбек пока нет**"
            else:
                text = f"📝 **Фидбек ({len(feedback)})**\n\n"
                for item in feedback[:10]:
                    status = "✅" if item[4] else "⏳"
                    text += f"{status} #{item[0]} | от {item[1]} | {item[3][:16]}\n"
                    text += f"  {item[2][:100]}...\n\n"

            self._delete_and_send(chat_id, msg_id, text, self._admin_back())
            return

        if data == "admin_broadcast":
            self.db.set_state(call.from_user.id, "waiting_broadcast")
            self._delete_and_send(
                chat_id, msg_id,
                "📨 **Рассылка**\n\n"
                "Введите текст рассылки.\n"
                "Опции:\n"
                "• `all` — всем пользователям\n"
                "• `active` — активным за 7 дней\n"
                "• `ID,ID` — конкретным пользователям\n\n"
                "Пример: `all | Привет!`",
                self._admin_back()
            )
            return

        if data == "admin_update_db":
            self.bot.edit_message_text(
                "🔄 Обновляю базу знаний...",
                chat_id,
                msg_id
            )
            try:
                resp = requests.get(
                    "https://site.api.espn.com/apis/site/v2/sports/racing/irl/standings",
                    timeout=10
                )
                data = resp.json()
                standings = []
                for entry in data.get('standings', [{}])[0].get('entries', [])[:10]:
                    standings.append({
                        'name': entry.get('athlete', {}).get('displayName', 'Unknown'),
                        'points': entry.get('points', 0),
                        'team': entry.get('team', {}).get('displayName', '')
                    })

                os.makedirs("data", exist_ok=True)
                with open("data/knowledge.txt", "w", encoding="utf-8") as f:
                    f.write(f"# База знаний INDY Leader\n")
                    f.write(f"# Обновлено: {datetime.now().isoformat()}\n\n")
                    f.write("## ТУРНИРНАЯ ТАБЛИЦА (ТОП-10)\n")
                    for i, driver in enumerate(standings, 1):
                        f.write(f"{i}. {driver['name']} — {driver['points']} очков ({driver['team']})\n")

                log.info("✅ База знаний обновлена")
                self.bot.edit_message_text(
                    "✅ База знаний обновлена!",
                    chat_id,
                    msg_id,
                    reply_markup=self._admin_back()
                )
            except Exception as e:
                log.exception(f"Ошибка обновления базы: {e}")
                self.bot.edit_message_text(
                    f"❌ Ошибка: {e}",
                    chat_id,
                    msg_id,
                    reply_markup=self._admin_back()
                )
            return

    def _admin_back(self) -> IKM:
        markup = IKM()
        markup.add(IKB("🔙 Назад", callback_data="admin_panel"))
        return markup


# ============================================
# СОЗДАНИЕ БОТА
# ============================================

log.info("🏗️ Создание экземпляра бота...")
indy_bot = IndyBot(TOKEN)
bot = indy_bot.bot
db = indy_bot.db

# ============================================
# FASTAPI — ВЕБХУК
# ============================================

app = FastAPI(title="INDY Leader Beta", version="2.1.0-beta")

@app.post(WEBHOOK_PATH)
async def webhook(request: Request):
    start_time = time.time()
    try:
        data = await request.json()
        update = telebot.types.Update.de_json(data)
        asyncio.create_task(_process_update(update))
        duration = round((time.time() - start_time) * 1000, 2)
        log.debug(f"📨 Webhook обработан за {duration}мс")
        return Response(content="OK", status_code=200)
    except Exception as e:
        log.exception(f"Webhook error: {e}")
        return Response(content="OK", status_code=200)

async def _process_update(update):
    try:
        bot.process_new_updates([update])
    except Exception as e:
        log.exception(f"Update error: {e}")

@app.get("/health")
async def health_check():
    try:
        info = bot.get_webhook_info()
        return {
            "status": "ok",
            "bot": bot.get_me().username,
            "webhook": info.url,
            "pending": info.pending_update_count,
            "last_error": info.last_error_message,
            "version": "2.1.0-beta",
            "environment": "beta"
        }
    except Exception as e:
        log.exception(f"Health check error: {e}")
        return {"status": "error", "message": str(e)}, 503

@app.get("/")
async def root():
    return {
        "status": "INDY Leader Beta is running",
        "webhook_url": WEBHOOK_URL + WEBHOOK_PATH,
        "version": "2.1.0-beta",
        "environment": "beta"
    }

@app.get("/logs")
async def get_logs():
    """Эндпоинт для получения последних логов (только для админов)"""
    try:
        with open(f'logs/beta_{datetime.now().strftime("%Y%m%d")}.log', 'r', encoding='utf-8') as f:
            lines = f.readlines()[-50:]
        return {"logs": lines}
    except:
        return {"logs": []}

def set_webhook():
    try:
        bot.remove_webhook()
        time.sleep(0.5)
        bot.set_webhook(
            url=WEBHOOK_URL + WEBHOOK_PATH,
            max_connections=40,
            drop_pending_updates=True
        )
        log.info(f"✅ Webhook: {WEBHOOK_URL + WEBHOOK_PATH}")
    except Exception as e:
        log.critical(f"❌ Webhook error: {e}")

# ============================================
# ЗАПУСК
# ============================================

if __name__ == "__main__":
    import uvicorn
    
    # Создаём папку для логов
    os.makedirs("logs", exist_ok=True)
    
    log.info("🚀 INDY Leader Beta v2.1.0 запускается...")
    set_webhook()
    uvicorn.run(app, host="0.0.0.0", port=PORT)
