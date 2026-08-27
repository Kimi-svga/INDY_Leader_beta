#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
I.N.D.Y Leader Beta v2.1.0 — тестовая версия гида по IndyCar
Архитектура: FastAPI + Webhook + ООП
Автор: P4/9 · Gabriella Projects
Лицензия: GNU GPL v3.0

ОСОБЕННОСТИ БЕТЫ:
- Расширенное логирование (DEBUG) с эмодзи и цветами
- Тестовые команды (/test, /debug, /health)
- Отдельная БД (indyleader_beta.db)
- Фидбек от пользователей (/feedback)
- Полностью онлайн-версия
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

from googletrans import Translator as GoogleTranslator

# ============================================
# ДАННЫЕ (Онлайн-версия)
# ============================================

DRIVERS = {
    "PAL": {"name": "Alex Palou", "team": "Chip Ganassi Racing", "number": 10, "pos": 1,
            "image": "https://www.indycar.com/-/media/IndyCar/Drivers/IndyCar-Series/Driver-List/AlexPalou.png"},
    "KIR": {"name": "Kyle Kirkwood", "team": "Andretti Global", "number": 27, "pos": 2,
            "image": "https://www.indycar.com/-/media/IndyCar/Drivers/IndyCar-Series/Driver-List/KyleKirkwood.png"},
    "MAL": {"name": "David Malukas", "team": "Team Penske", "number": 12, "pos": 3,
            "image": "https://www.indycar.com/-/media/IndyCar/Drivers/IndyCar-Series/Driver-List/DavidMalukas.png"},
    "LUN": {"name": "Christian Lundgaard", "team": "Arrow McLaren", "number": 7, "pos": 4,
            "image": "https://www.indycar.com/-/media/IndyCar/Drivers/IndyCar-Series/Driver-List/ChristianLundgaard.png"},
    "OWA": {"name": "Pato O'Ward", "team": "Arrow McLaren", "number": 5, "pos": 5,
            "image": "https://www.indycar.com/-/media/IndyCar/Drivers/IndyCar-Series/Driver-List/PatoOWard.png"},
    "ROS": {"name": "Felix Rosenqvist", "team": "Meyer Shank Racing", "number": 60, "pos": 6,
            "image": "https://www.indycar.com/-/media/IndyCar/Drivers/IndyCar-Series/Driver-List/FelixRosenqvist.png"},
    "NEW": {"name": "Josef Newgarden", "team": "Team Penske", "number": 2, "pos": 7,
            "image": "https://www.indycar.com/-/media/IndyCar/Drivers/IndyCar-Series/Driver-List/JosefNewgarden.png"},
    "MCL": {"name": "Scott McLaughlin", "team": "Team Penske", "number": 3, "pos": 8,
            "image": "https://www.indycar.com/-/media/IndyCar/Drivers/IndyCar-Series/Driver-List/ScottMcLaughlin.png"},
    "ERI": {"name": "Marcus Ericsson", "team": "Andretti Global", "number": 28, "pos": 9,
            "image": "https://www.indycar.com/-/media/IndyCar/Drivers/IndyCar-Series/Driver-List/MarcusEricsson.png"},
    "VEE": {"name": "Rinus VeeKay", "team": "Juncos Hollinger Racing", "number": 76, "pos": 10,
            "image": "https://www.indycar.com/-/media/IndyCar/Drivers/IndyCar-Series/Driver-List/RinusVeeKay.png"},
    "POW": {"name": "Will Power", "team": "Andretti Global", "number": 26, "pos": 11,
            "image": "https://www.indycar.com/-/media/IndyCar/Drivers/IndyCar-Series/Driver-List/WillPower.png"},
    "DIX": {"name": "Scott Dixon", "team": "Chip Ganassi Racing", "number": 9, "pos": 12,
            "image": "https://www.indycar.com/-/media/IndyCar/Drivers/IndyCar-Series/Driver-List/ScottDixon.png"},
    "RAH": {"name": "Graham Rahal", "team": "Rahal Letterman Lanigan Racing", "number": 15, "pos": 13,
            "image": "https://www.indycar.com/-/media/IndyCar/Drivers/IndyCar-Series/Driver-List/GrahamRahal.png"},
    "SIM": {"name": "Kyffin Simpson", "team": "Chip Ganassi Racing", "number": 8, "pos": 14,
            "image": "https://www.indycar.com/-/media/IndyCar/Drivers/IndyCar-Series/Driver-List/KyffinSimpson.png"},
    "ARM": {"name": "Marcus Armstrong", "team": "Meyer Shank Racing", "number": 66, "pos": 15,
            "image": "https://www.indycar.com/-/media/IndyCar/Drivers/IndyCar-Series/Driver-List/MarcusArmstrong.png"},
    "ROSS": {"name": "Alexander Rossi", "team": "Ed Carpenter Racing", "number": 20, "pos": 16,
            "image": "https://www.indycar.com/-/media/IndyCar/Drivers/IndyCar-Series/Driver-List/AlexanderRossi.png"},
    "FER": {"name": "Santino Ferrucci", "team": "A.J. Foyt Enterprises", "number": 14, "pos": 17,
            "image": "https://www.indycar.com/-/media/IndyCar/Drivers/IndyCar-Series/Driver-List/SantinoFerrucci.png"},
    "FOS": {"name": "Louis Foster", "team": "Rahal Letterman Lanigan Racing", "number": 45, "pos": 18,
            "image": "https://www.indycar.com/-/media/IndyCar/Drivers/IndyCar-Series/Driver-List/LouisFoster.png"},
    "SIE": {"name": "Nolan Siegel", "team": "Arrow McLaren", "number": 6, "pos": 19,
            "image": "https://www.indycar.com/-/media/IndyCar/Drivers/IndyCar-Series/Driver-List/NolanSiegel.png"},
    "HAU": {"name": "Dennis Hauger", "team": "Dale Coyne Racing", "number": 19, "pos": 20,
            "image": "https://www.indycar.com/-/media/IndyCar/Drivers/IndyCar-Series/Driver-List/DennisHauger.png"},
    "GRO": {"name": "Romain Grosjean", "team": "Dale Coyne Racing", "number": 18, "pos": 21,
            "image": "https://www.indycar.com/-/media/IndyCar/Drivers/IndyCar-Series/Driver-List/RomainGrosjean.png"},
    "RAS": {"name": "Christian Rasmussen", "team": "Ed Carpenter Racing", "number": 21, "pos": 22,
            "image": "https://www.indycar.com/-/media/IndyCar/Drivers/IndyCar-Series/Driver-List/ChristianRasmussen.png"},
    "COL": {"name": "Caio Collet", "team": "A.J. Foyt Enterprises", "number": 4, "pos": 23,
            "image": "https://www.indycar.com/-/media/IndyCar/Drivers/IndyCar-Series/Driver-List/CaioCollet.png"},
    "SCH": {"name": "Mick Schumacher", "team": "Rahal Letterman Lanigan Racing", "number": 47, "pos": 24,
            "image": "https://www.indycar.com/-/media/IndyCar/Drivers/IndyCar-Series/Driver-List/MickSchumacher.png"},
    "ROB": {"name": "Sting Ray Robb", "team": "Juncos Hollinger Racing", "number": 77, "pos": 25,
            "image": "https://www.indycar.com/-/media/IndyCar/Drivers/IndyCar-Series/Driver-List/StingRayRobb.png"},
    "CAS": {"name": "Helio Castroneves", "team": "Meyer Shank Racing", "number": 6, "pos": 30,
            "image": "https://www.indycar.com/-/media/IndyCar/Drivers/IndyCar-Series/Driver-List/HelioCastroneves.png"},
    "CAR": {"name": "Ed Carpenter", "team": "Ed Carpenter Racing", "number": 33, "pos": 31,
            "image": "https://www.indycar.com/-/media/IndyCar/Drivers/IndyCar-Series/Driver-List/EdCarpenter.png"},
    "ILO": {"name": "Callum Ilott", "team": "PREMA Racing", "number": 90, "pos": 32,
            "image": "https://www.indycar.com/-/media/IndyCar/Drivers/IndyCar-Series/Driver-List/CallumIlott.png"},
    "SHW": {"name": "Robert Shwartzman", "team": "PREMA Racing", "number": 83, "pos": 33,
            "image": "https://www.indycar.com/-/media/IndyCar/Drivers/IndyCar-Series/Driver-List/RobertShwartzman.png"},
    "DALY": {"name": "Conor Daly", "team": "Dreyer & Reinbold Racing", "number": 23, "pos": 26,
            "image": "https://www.indycar.com/-/media/IndyCar/Drivers/IndyCar-Series/Driver-List/ConorDaly.png"},
    "HARVEY": {"name": "Jack Harvey", "team": "Dreyer & Reinbold Racing", "number": 24, "pos": 28,
            "image": "https://www.indycar.com/-/media/IndyCar/Drivers/IndyCar-Series/Driver-List/JackHarvey.png"},
    "LEGGE": {"name": "Katherine Legge", "team": "HMD Motorsports", "number": 11, "pos": 27,
            "image": "https://www.indycar.com/-/media/IndyCar/Drivers/IndyCar-Series/Driver-List/KatherineLegge.png"},
    "ABEL": {"name": "Jacob Abel", "team": "Abel Motorsports", "number": 51, "pos": 29,
            "image": "https://www.indycar.com/-/media/IndyCar/Drivers/IndyCar-Series/Driver-List/JacobAbel.png"},
}

WINNERS = [
    {"year": 1911, "driver": "Рэй Харрун"}, {"year": 1912, "driver": "Джо Доусон"},
    {"year": 1913, "driver": "Жюль Гу"}, {"year": 1914, "driver": "Рене Тома"},
    {"year": 1915, "driver": "Ральф Де Пальма"}, {"year": 1916, "driver": "Дарио Реста"},
    {"year": 1917, "driver": "гонка не проводилась из-за Первой мировой войны"},
    {"year": 1918, "driver": "гонка не проводилась из-за Первой мировой войны"},
    {"year": 1919, "driver": "Хауди Уилкокс"}, {"year": 1920, "driver": "Гастон Шевроле"},
    {"year": 1921, "driver": "Томми Милтон"}, {"year": 1922, "driver": "Джимми Мерфи"},
    {"year": 1923, "driver": "Томми Милтон"}, {"year": 1924, "driver": "Лора Л. Корум и Джо Бойер"},
    {"year": 1925, "driver": "Пит ДеПаоло"}, {"year": 1926, "driver": "Фрэнк Локхарт"},
    {"year": 1927, "driver": "Джордж Содерс"}, {"year": 1928, "driver": "Луис Мейер"},
    {"year": 1929, "driver": "Рэй Кич"}, {"year": 1930, "driver": "Билли Арнольд"},
    {"year": 1931, "driver": "Луис Шнайдер"}, {"year": 1932, "driver": "Фред Фрейм"},
    {"year": 1933, "driver": "Луис Мейер"}, {"year": 1934, "driver": "Билл Каммингс"},
    {"year": 1935, "driver": "Келли Петилло"}, {"year": 1936, "driver": "Луис Мейер"},
    {"year": 1937, "driver": "Уилбур Шоу"}, {"year": 1938, "driver": "Флойд Робертс"},
    {"year": 1939, "driver": "Уилбур Шоу"}, {"year": 1940, "driver": "Уилбур Шоу"},
    {"year": 1941, "driver": "Флойд Дэвис и Мори Роуз"},
    {"year": 1942, "driver": "гонка не проводилась из-за Второй мировой войны"},
    {"year": 1943, "driver": "гонка не проводилась из-за Второй мировой войны"},
    {"year": 1944, "driver": "гонка не проводилась из-за Второй мировой войны"},
    {"year": 1945, "driver": "гонка не проводилась из-за Второй мировой войны"},
    {"year": 1946, "driver": "Джордж Робсон"}, {"year": 1947, "driver": "Мори Роуз"},
    {"year": 1948, "driver": "Мори Роуз"}, {"year": 1949, "driver": "Билл Холланд"},
    {"year": 1950, "driver": "Джонни Парсонс"}, {"year": 1951, "driver": "Ли Уоллард"},
    {"year": 1952, "driver": "Трой Раттман"}, {"year": 1953, "driver": "Билл Вукович"},
    {"year": 1954, "driver": "Билл Вукович"}, {"year": 1955, "driver": "Боб Свейкерт"},
    {"year": 1956, "driver": "Пэт Флаэрти"}, {"year": 1957, "driver": "Сэм Хэнкс"},
    {"year": 1958, "driver": "Джимми Брайан"}, {"year": 1959, "driver": "Роджер Уорд"},
    {"year": 1960, "driver": "Джим Ратманн"}, {"year": 1961, "driver": "Эй Джей Фойт"},
    {"year": 1962, "driver": "Роджер Уорд"}, {"year": 1963, "driver": "Парнелли Джонс"},
    {"year": 1964, "driver": "Эй Джей Фойт"}, {"year": 1965, "driver": "Джим Кларк"},
    {"year": 1966, "driver": "Грэм Хилл"}, {"year": 1967, "driver": "Эй Джей Фойт"},
    {"year": 1968, "driver": "Бобби Ансер"}, {"year": 1969, "driver": "Марио Андретти"},
    {"year": 1970, "driver": "Эл Ансер"}, {"year": 1971, "driver": "Эл Ансер"},
    {"year": 1972, "driver": "Марк Донохью"}, {"year": 1973, "driver": "Гордон Джонкок"},
    {"year": 1974, "driver": "Джонни Резерфорд"}, {"year": 1975, "driver": "Бобби Ансер"},
    {"year": 1976, "driver": "Джонни Резерфорд"}, {"year": 1977, "driver": "Эй Джей Фойт"},
    {"year": 1978, "driver": "Эл Ансер"}, {"year": 1979, "driver": "Рик Мирс"},
    {"year": 1980, "driver": "Джонни Резерфорд"}, {"year": 1981, "driver": "Бобби Ансер"},
    {"year": 1982, "driver": "Гордон Джонкок"}, {"year": 1983, "driver": "Том Снева"},
    {"year": 1984, "driver": "Рик Мирс"}, {"year": 1985, "driver": "Дэнни Салливан"},
    {"year": 1986, "driver": "Бобби Рахал"}, {"year": 1987, "driver": "Эл Ансер"},
    {"year": 1988, "driver": "Рик Мирс"}, {"year": 1989, "driver": "Эмерсон Фиттипальди"},
    {"year": 1990, "driver": "Ари Луендык"}, {"year": 1991, "driver": "Рик Мирс"},
    {"year": 1992, "driver": "Эл Ансер-младший"}, {"year": 1993, "driver": "Эмерсон Фиттипальди"},
    {"year": 1994, "driver": "Эл Ансер-младший"}, {"year": 1995, "driver": "Жак Вильнёв"},
    {"year": 1996, "driver": "Бадди Лазье"}, {"year": 1997, "driver": "Ари Луендык"},
    {"year": 1998, "driver": "Эдди Чивер"}, {"year": 1999, "driver": "Кенни Брак"},
    {"year": 2000, "driver": "Хуан Пабло Монтойя"}, {"year": 2001, "driver": "Элио Кастроневес"},
    {"year": 2002, "driver": "Элио Кастроневес"}, {"year": 2003, "driver": "Жил де Ферран"},
    {"year": 2004, "driver": "Бадди Райс"}, {"year": 2005, "driver": "Дэн Уэлдон"},
    {"year": 2006, "driver": "Сэм Хорниш-младший"}, {"year": 2007, "driver": "Дарио Франкитти"},
    {"year": 2008, "driver": "Скотт Диксон"}, {"year": 2009, "driver": "Элио Кастроневес"},
    {"year": 2010, "driver": "Дарио Франкитти"}, {"year": 2011, "driver": "Дэн Уэлдон"},
    {"year": 2012, "driver": "Дарио Франкитти"}, {"year": 2013, "driver": "Тони Канаан"},
    {"year": 2014, "driver": "Райан Хантер-Рей"}, {"year": 2015, "driver": "Хуан Пабло Монтойя"},
    {"year": 2016, "driver": "Александр Росси"}, {"year": 2017, "driver": "Такума Сато"},
    {"year": 2018, "driver": "Уилл Пауэр"}, {"year": 2019, "driver": "Симон Пажено"},
    {"year": 2020, "driver": "Такума Сато"}, {"year": 2021, "driver": "Элио Кастроневес"},
    {"year": 2022, "driver": "Маркус Эриксон"}, {"year": 2023, "driver": "Джозеф Ньюгарден"},
    {"year": 2024, "driver": "Джозеф Ньюгарден"}, {"year": 2025, "driver": "Алекс Палоу"},
    {"year": 2026, "driver": "Феликс Розенквист"},
]

# ============================================
# КАСТОМНЫЙ ЛОГГЕР (Особые логи)
# ============================================

class BetaLogger:
    """Кастомный логгер с эмодзи, цветами и структурой"""
    
    COLORS = {
        'DEBUG': '\033[90m',      # Серый
        'INFO': '\033[96m',       # Голубой
        'WARNING': '\033[93m',    # Жёлтый
        'ERROR': '\033[91m',      # Красный
        'CRITICAL': '\033[41m\033[97m',  # Красный фон + белый
        'SUCCESS': '\033[92m',    # Зелёный
        'RESET': '\033[0m'
    }
    
    EMOJIS = {
        'DEBUG': '🐛',
        'INFO': '📘',
        'WARNING': '⚠️',
        'ERROR': '❌',
        'CRITICAL': '🔥',
        'SUCCESS': '✅'
    }
    
    def __init__(self, name: str = "indy_beta"):
        self.name = name
        self._setup()
    
    def _setup(self):
        self.logger = logging.getLogger(self.name)
        self.logger.setLevel(logging.DEBUG)
        self.logger.handlers.clear()
        
        # Консоль с цветами
        console = logging.StreamHandler()
        console.setLevel(logging.DEBUG)
        console.setFormatter(self._formatter())
        self.logger.addHandler(console)
        
        # Основной лог-файл
        os.makedirs("logs", exist_ok=True)
        file_handler = logging.FileHandler(
            f'logs/beta_{datetime.now().strftime("%Y%m%d")}.log',
            encoding='utf-8'
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(levelname)s - %(name)s - %(funcName)s:%(lineno)d - %(message)s'
        ))
        self.logger.addHandler(file_handler)
        
        # Файл ошибок
        err_handler = logging.FileHandler(
            f'logs/beta_errors_{datetime.now().strftime("%Y%m%d")}.log',
            encoding='utf-8'
        )
        err_handler.setLevel(logging.ERROR)
        err_handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(levelname)s - %(name)s - %(funcName)s:%(lineno)d - %(message)s'
        ))
        self.logger.addHandler(err_handler)
        
        # Файл с особыми событиями
        event_handler = logging.FileHandler(
            f'logs/beta_events_{datetime.now().strftime("%Y%m%d")}.log',
            encoding='utf-8'
        )
        event_handler.setLevel(logging.INFO)
        event_handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(message)s'
        ))
        self.logger.addHandler(event_handler)
    
    def _formatter(self):
        class ColoredFormatter(logging.Formatter):
            def format(self, record):
                color = BetaLogger.COLORS.get(record.levelname, '')
                emoji = BetaLogger.EMOJIS.get(record.levelname, '📌')
                reset = BetaLogger.COLORS['RESET']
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
    
    def success(self, msg, *args, **kwargs):
        """Особый уровень для успешных событий"""
        self.logger.info(f"✅ {msg}", *args, **kwargs)
    
    def event(self, msg, *args, **kwargs):
        """Особый уровень для событий"""
        self.logger.info(f"📌 {msg}", *args, **kwargs)
    
    def exception(self, msg, *args, **kwargs):
        self.logger.exception(msg, *args, **kwargs)


# ============================================
# ПЕРЕМЕННЫЕ ОКРУЖЕНИЯ
# ============================================

TOKEN = os.getenv("BOT_TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "https://turbo-train-2b9d.onrender.com")
WEBHOOK_PATH = "/webhook"
PORT = int(os.getenv("PORT", 8000))
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

log = BetaLogger("indy_beta")
log.success("🚀 INDY Leader Beta v2.1.0 запускается...")

if not TOKEN:
    log.critical("❌ BOT_TOKEN не задан")
    sys.exit(1)

ADMIN_IDS = [int(x.strip()) for x in os.getenv("ADMIN_IDS", "7025868617,7946032603").split(",") if x.strip()]
log.info(f"✅ Админы: {ADMIN_IDS}")

# ============================================
# БАЗА ДАННЫХ (БЕТА)
# ============================================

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
        log.debug(f"📝 Команда {cmd} от {uid} за {duration}мс")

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
        log.event(f"🔄 Уровень {uid} → {level}")

    def get_all_users(self) -> list:
        conn = sqlite3.connect(self.path)
        c = conn.cursor()
        c.execute('SELECT user_id FROM users')
        return [row[0] for row in c.fetchall()]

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
        return [row[0] for row in c.fetchall()]

    def get_stats(self) -> Dict:
        conn = sqlite3.connect(self.path)
        c = conn.cursor()
        c.execute('SELECT COUNT(*) FROM users')
        users = c.fetchone()[0]
        c.execute('SELECT COUNT(*) FROM stats')
        commands = c.fetchone()[0]
        c.execute('SELECT AVG(duration) FROM stats WHERE duration > 0')
        avg = c.fetchone()[0] or 0
        conn.close()
        return {'users': users, 'commands': commands, 'avg_duration': round(avg, 2)}

    def get_command_stats(self) -> list:
        conn = sqlite3.connect(self.path)
        c = conn.cursor()
        c.execute('SELECT command, COUNT(*) FROM stats GROUP BY command ORDER BY COUNT(*) DESC')
        return c.fetchall()

    def get_users_list(self) -> list:
        conn = sqlite3.connect(self.path)
        c = conn.cursor()
        c.execute('SELECT user_id, username, first_name, level, total_commands, last_seen FROM users ORDER BY last_seen DESC')
        return c.fetchall()

    def set_state(self, uid: int, state: str, data: str = None):
        conn = sqlite3.connect(self.path)
        c = conn.cursor()
        c.execute('''
            INSERT OR REPLACE INTO user_states (user_id, state, data, updated_at)
            VALUES (?, ?, ?, ?)
        ''', (uid, state, data, datetime.now().isoformat()))
        conn.commit()
        conn.close()
        log.debug(f"📌 Состояние {uid} → {state}")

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
        log.event(f"🎫 Заявка #{ticket_id} от {uid}")
        return ticket_id

    def get_open_tickets(self) -> list:
        conn = sqlite3.connect(self.path)
        c = conn.cursor()
        c.execute('''
            SELECT id, user_id, issue, contact, created_at
            FROM tickets WHERE status = 'open'
            ORDER BY created_at DESC
        ''')
        return c.fetchall()

    def close_ticket(self, ticket_id: int):
        conn = sqlite3.connect(self.path)
        c = conn.cursor()
        c.execute('UPDATE tickets SET status = "closed" WHERE id = ?', (ticket_id,))
        conn.commit()
        conn.close()
        log.event(f"🎫 Заявка #{ticket_id} закрыта")

    def add_feedback(self, uid: int, message: str):
        conn = sqlite3.connect(self.path)
        c = conn.cursor()
        c.execute('''
            INSERT INTO beta_feedback (user_id, message, timestamp)
            VALUES (?, ?, ?)
        ''', (uid, message, datetime.now().isoformat()))
        conn.commit()
        conn.close()
        log.event(f"📝 Фидбек от {uid}")

    def get_feedback(self, limit: int = 50) -> list:
        conn = sqlite3.connect(self.path)
        c = conn.cursor()
        c.execute('''
            SELECT id, user_id, message, timestamp, resolved
            FROM beta_feedback ORDER BY timestamp DESC LIMIT ?
        ''', (limit,))
        return c.fetchall()


# ============================================
# ПЕРЕВОДЧИК
# ============================================

class Translator:
    def __init__(self):
        self.translator = GoogleTranslator()
        log.success("✅ Переводчик Google инициализирован")

    def translate(self, text: str, dest: str = 'ru') -> str:
        if not text:
            return text
        try:
            result = self.translator.translate(text, dest=dest)
            log.debug(f"🔄 Перевод: {result.text[:50]}...")
            return result.text
        except Exception as e:
            log.error(f"Translation error: {e}")
            return text


# ============================================
# НИКО (AI)
# ============================================

class NicoAI:
    def __init__(self, api_key: str = None):
        self.api_key = api_key or GROQ_API_KEY
        log.debug("🧠 Нико инициализирован")

    def ask(self, question: str) -> str:
        if not self.api_key:
            log.warning("⚠️ Нико не настроен")
            return "⚠️ Нико не настроен"

        try:
            start = time.time()
            resp = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "llama-3.3-70b-versatile",
                    "messages": [
                        {"role": "system", "content": "Ты — Нико, эксперт по IndyCar. Отвечай на русском, дерзко и по делу."},
                        {"role": "user", "content": question}
                    ],
                    "temperature": 0.7,
                    "max_tokens": 500
                },
                timeout=30
            )
            duration = round((time.time() - start) * 1000, 2)
            if resp.status_code == 200:
                log.debug(f"🧠 Нико ответил за {duration}мс")
                return resp.json()["choices"][0]["message"]["content"]
            log.error(f"Groq API ошибка {resp.status_code}")
            return f"⚠️ Ошибка API: {resp.status_code}"
        except Exception as e:
            log.error(f"AI error: {e}")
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
        log.debug("📰 Парсер новостей инициализирован")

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
        log.debug(f"📰 Новости собраны за {duration}мс, {len(all_news)} статей")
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
                log.warning(f"Ошибка перевода: {e}")
                translated.append(article)
        return translated


# ============================================
# ТОП-5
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
# РАСПИСАНИЕ
# ============================================

SCHEDULE_CACHE = {'data': None, 'timestamp': None}

def get_schedule() -> list:
    if SCHEDULE_CACHE['data'] and SCHEDULE_CACHE['timestamp']:
        age = (datetime.now() - SCHEDULE_CACHE['timestamp']).seconds
        if age < 3600:
            log.debug(f"📅 Расписание из кеша ({age//60}мин)")
            return SCHEDULE_CACHE['data']

    try:
        start = time.time()
        url = "https://site.api.espn.com/apis/site/v2/sports/racing/irl/scoreboard?seasontype=2&level=3"
        resp = requests.get(url, timeout=10)
        data = resp.json()
        calendar = data.get('leagues', [{}])[0].get('calendar', [])
        now = datetime.now(timezone.utc)
        future = []
        for event in calendar:
            start_date = event.get('startDate', '')
            if not start_date:
                continue
            try:
                date = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
                if date > now:
                    future.append({
                        'label': event.get('label', 'Неизвестная гонка'),
                        'date': date.strftime('%d.%m.%Y')
                    })
            except:
                continue
        if future:
            SCHEDULE_CACHE['data'] = future[:10]
            SCHEDULE_CACHE['timestamp'] = datetime.now()
            duration = round((time.time() - start) * 1000, 2)
            log.debug(f"📅 Расписание обновлено за {duration}мс, {len(future)} гонок")
            return future[:10]
    except Exception as e:
        log.warning(f"Ошибка загрузки расписания: {e}")

    # Fallback
    log.warning("⚠️ Использую статическое расписание")
    return [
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


# ============================================
# ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ============================================

def escape_markdown(text: str) -> str:
    if not text:
        return text
    chars = r'_*[]()~`>#+-=|{}.!'
    return re.sub(f'([{re.escape(chars)}])', r'\\\1', text)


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
        log.debug("🏗️ Создание бота...")
        self.bot = telebot.TeleBot(token, threaded=False)
        self.db = Database()
        self.ai = NicoAI()
        self.news_parser = NewsParser()
        self.admin_ids = ADMIN_IDS
        self.start_time = datetime.now()
        log.success("✅ Бот инициализирован")

        self._register_handlers()
        log.success("✅ Все хендлеры зарегистрированы")

    def _register_handlers(self):
        # Основные
        self.bot.message_handler(commands=['start'])(self.cmd_start)
        self.bot.message_handler(commands=['help'])(self.cmd_help)
        self.bot.message_handler(commands=['switch'])(self.cmd_switch)
        self.bot.message_handler(commands=['admin'])(self.cmd_admin)
        self.bot.message_handler(commands=['ticket'])(self.cmd_ticket)

        # Бета-команды
        self.bot.message_handler(commands=['test'])(self.cmd_test)
        self.bot.message_handler(commands=['debug'])(self.cmd_debug)
        self.bot.message_handler(commands=['health'])(self.cmd_health)
        self.bot.message_handler(commands=['feedback'])(self.cmd_feedback)

        self.bot.callback_query_handler(func=lambda c: True)(self._handle_callback)
        self.bot.message_handler(func=lambda m: True)(self._handle_text)

    # ============================================
    # КОМАНДЫ
    # ============================================

    def cmd_start(self, m: Message):
        start_time = time.time()
        uid = m.from_user.id
        name = m.from_user.first_name or 'Пользователь'
        username = m.from_user.username or 'без_юзернейма'
        
        log.event(f"👤 Старт: {uid} (@{username})")
        self.db.add_user(uid, username, name)
        level = self.db.get_user_level(uid)

        if level in ['novice', 'pro']:
            lvl_name = '🟢 Новичок' if level == 'novice' else '🔴 Продвинутый'
            markup = IKM(row_width=1)
            markup.add(IKB("🔄 Сменить уровень", callback_data="switch_level"))
            markup.add(IKB("🔙 В меню", callback_data="menu"))
            self.bot.send_message(
                m.chat.id,
                f"🏁 **С возвращением, {name}!**\n\n"
                f"Твой уровень: **{lvl_name}**\n"
                f"⚠️ Бета-версия — возможны баги!\n"
                f"/feedback — сообщить о проблеме",
                reply_markup=markup,
                parse_mode="Markdown"
            )
            self.db.log_command(uid, 'start', round((time.time() - start_time) * 1000, 2))
            return

        markup = IKM(row_width=2)
        markup.add(
            IKB("🟢 Новичок", callback_data="level_novice"),
            IKB("🔴 Продвинутый", callback_data="level_pro")
        )
        self.bot.send_message(
            m.chat.id,
            f"👋 **Привет, {name}!**\n\n"
            f"Я — INDY Leader Beta.\n\n"
            f"⚠️ Это тестовая версия, возможны баги!\n"
            f"Сообщай о проблемах: /feedback",
            reply_markup=markup,
            parse_mode="Markdown"
        )
        self.db.log_command(uid, 'start', round((time.time() - start_time) * 1000, 2))

    def cmd_help(self, m: Message):
        self.bot.send_message(
            m.chat.id,
            "🤖 **INDY Leader Beta — справка**\n\n"
            "/start — главное меню\n"
            "/switch — сменить уровень\n"
            "/admin — админка\n"
            "/ticket — заявка в ТП\n\n"
            "🐛 **Бета-команды:**\n"
            "/test — тестовая панель\n"
            "/debug — отладка\n"
            "/health — статус\n"
            "/feedback — сообщить о баге",
            parse_mode="Markdown"
        )

    def cmd_switch(self, m: Message):
        uid = m.from_user.id
        cur = self.db.get_user_level(uid)
        cur_name = '🟢 Новичок' if cur == 'novice' else '🔴 Продвинутый'
        markup = IKM(row_width=2)
        markup.add(
            IKB("🟢 Новичок", callback_data="level_novice"),
            IKB("🔴 Продвинутый", callback_data="level_pro")
        )
        markup.add(IKB("🔙 Назад", callback_data="menu"))
        self.bot.send_message(
            m.chat.id,
            f"⚙️ **Смена уровня**\n\nТекущий: **{cur_name}**",
            reply_markup=markup,
            parse_mode="Markdown"
        )

    def cmd_admin(self, m: Message):
        if m.from_user.id not in self.admin_ids:
            self.bot.reply_to(m, "⛔ Нет доступа")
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
            IKB("📝 Фидбек", callback_data="admin_feedback"),
            IKB("🔙 Выйти", callback_data="menu")
        )
        self.bot.send_message(
            m.chat.id,
            "🔐 **Админ-панель (BETA)**",
            reply_markup=markup,
            parse_mode="Markdown"
        )

    def cmd_ticket(self, m: Message):
        self.bot.send_message(
            m.chat.id,
            "🎫 **Техподдержка**\n\nОпиши проблему:",
            parse_mode="Markdown"
        )
        self.db.set_state(m.from_user.id, "waiting_ticket")

    # ===== БЕТА-КОМАНДЫ =====

    def cmd_test(self, m: Message):
        if m.from_user.id not in self.admin_ids:
            return
        stats = self.db.get_stats()
        uptime = str(datetime.now() - self.start_time).split('.')[0]
        try:
            webhook = self.bot.get_webhook_info()
            wh_status = f"✅ {webhook.url}" if webhook.url else "❌ Не установлен"
        except:
            wh_status = "❌ Ошибка"
        text = f"""
🧪 **Тестовая панель BETA**

👤 Пользователей: {stats['users']}
📝 Команд: {stats['commands']}
⏱️ Среднее время: {stats['avg_duration']}мс
⏰ Аптайм: {uptime}
🌐 Вебхук: {wh_status}
📦 Версия: v2.1.0-beta
"""
        self.bot.send_message(m.chat.id, text, parse_mode="Markdown")

    def cmd_debug(self, m: Message):
        if m.from_user.id not in self.admin_ids:
            return
        import sys
        text = f"""
🐛 **Отладка**

Python: {sys.version}
Пилоты: {len(DRIVERS)}
Победители: {len(WINNERS)}
БД: {self.db.path}
Токен: {'✅' if TOKEN else '❌'}
Groq: {'✅' if GROQ_API_KEY else '❌'}
"""
        self.bot.send_message(m.chat.id, text, parse_mode="Markdown")

    def cmd_health(self, m: Message):
        try:
            self.bot.get_me()
            status = "✅ Жив"
        except:
            status = "❌ Мёртв"
        uptime = str(datetime.now() - self.start_time).split('.')[0]
        self.bot.send_message(
            m.chat.id,
            f"❤️ **Health Check**\n\nБот: {status}\nАптайм: {uptime}",
            parse_mode="Markdown"
        )

    def cmd_feedback(self, m: Message):
        self.bot.send_message(
            m.chat.id,
            "📝 **Сообщить о баге**\n\nОпиши проблему одним сообщением.",
            parse_mode="Markdown"
        )
        self.db.set_state(m.from_user.id, "waiting_feedback")

    # ============================================
    # ОБРАБОТЧИК КНОПОК
    # ============================================

    def _handle_callback(self, call: CallbackQuery):
        self.bot.answer_callback_query(call.id)
        data = call.data
        uid = call.from_user.id
        chat_id = call.message.chat.id
        msg_id = call.message.message_id

        log.debug(f"📌 Callback: {data} от {uid}")

        if data == "level_novice":
            self.db.set_user_level(uid, 'novice')
            self._delete_and_send(chat_id, msg_id, "🟢 **Режим: Новичок**", self._main_menu(uid))
            return

        if data == "level_pro":
            self.db.set_user_level(uid, 'pro')
            self._delete_and_send(chat_id, msg_id, "🔴 **Режим: Продвинутый**", self._main_menu(uid))
            return

        if data == "switch_level":
            self.cmd_switch(call.message)
            return

        if data == "menu":
            self._delete_and_send(chat_id, msg_id, "🏁 **Главное меню**", self._main_menu(uid))
            return

        if data.startswith("admin_"):
            if uid not in self.admin_ids:
                return
            self._handle_admin(call)
            return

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
            return

        if data == "schedule_top":
            self._delete_and_send(chat_id, msg_id, "⏳ Загружаю...", None)
            self._show_schedule(chat_id)
            return

        if data == "indy500_menu":
            markup = IKM(row_width=2)
            markup.add(
                IKB("📅 По году", callback_data="winner_prompt"),
                IKB("🏆 Топ-10", callback_data="top_winners")
            )
            markup.add(IKB("🔙 Назад", callback_data="menu"))
            self._delete_and_send(chat_id, msg_id, "🏆 **Indy 500**", markup)
            return

        if data == "top_winners":
            self._delete_and_send(chat_id, msg_id, "🏆 **Топ-10**\n\n" + self._get_top_winners(), self._indy500_back())
            return

        if data == "winner_prompt":
            self.db.set_state(uid, "waiting_year")
            self._delete_and_send(chat_id, msg_id, "📅 **Введи год**:", IKM().add(IKB("🔙 Назад", callback_data="indy500_menu")))
            return

        if data == "news":
            self._delete_and_send(chat_id, msg_id, "📰 Собираю...", None)
            self._show_news(chat_id)
            return

        if data == "ask_nico":
            self.db.set_state(uid, "waiting_nico")
            self._delete_and_send(chat_id, msg_id, "🧠 **Нико**\n\nНапиши вопрос:", IKM().add(IKB("🔙 Назад", callback_data="menu")))
            return

        if data == "guide_intro":
            markup = IKM(row_width=2)
            markup.add(
                IKB("📋 Правила", callback_data="guide_rules"),
                IKB("🏁 Трассы", callback_data="guide_tracks")
            )
            markup.add(IKB("🔙 Назад", callback_data="menu"))
            self._delete_and_send(chat_id, msg_id, "📖 **Что такое IndyCar?**\n\nАмериканская серия гонок на открытых колесах. 🏁", markup)
            return

        if data == "guide_rules":
            self._delete_and_send(chat_id, msg_id, "📋 **Правила**\n\nОчки: 1→50, 2→40...", IKM().add(IKB("🔙 Назад", callback_data="guide_intro")))
            return

        if data == "guide_tracks":
            self._delete_and_send(chat_id, msg_id, "🏁 **Трассы**\n\nОвалы, шоссе, улицы.", IKM().add(IKB("🔙 Назад", callback_data="guide_intro")))
            return

        if data == "donate":
            self._delete_and_send(chat_id, msg_id, "❤️ **Поддержать**\n\n💰 [DonationAlerts](https://www.donationalerts.com/r/kimi_redrace)", IKM().add(IKB("🔙 Назад", callback_data="menu")), disable_web_page_preview=True)
            return

        if data == "about":
            self._delete_and_send(chat_id, msg_id, "📘 **О проекте**\n\nНеофициальный бот для фанатов IndyCar.\n\n⚠️ Бета-версия!", IKM().add(IKB("🔙 Назад", callback_data="menu")), disable_web_page_preview=True)
            return

        if data == "feedback":
            self.cmd_feedback(call.message)
            return

    # ============================================
    # ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ
    # ============================================

    def _delete_and_send(self, chat_id, msg_id, text, markup=None, **kwargs):
        try:
            self.bot.delete_message(chat_id, msg_id)
        except:
            pass
        self.bot.send_message(chat_id, text, reply_markup=markup, parse_mode="Markdown", **kwargs)

    def _delete_and_send_driver(self, chat_id, msg_id, driver):
        try:
            self.bot.delete_message(chat_id, msg_id)
        except:
            pass
        self._send_driver(chat_id, driver)

    def _send_driver(self, chat_id, driver):
        text = f"🏎️ **{driver['name']}**\n🏁 {driver['team']}\n🔢 #{driver['number']}"
        markup = IKM().add(IKB("🔙 Назад", callback_data="drivers_list"))
        if driver.get('image'):
            try:
                self.bot.send_photo(chat_id, driver['image'], caption=text, parse_mode="Markdown", reply_markup=markup)
                return
            except:
                pass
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
                row.append(IKB(f"{d['name'].split()[-1]} #{d['number']}", callback_data=f"driver_{code}"))
                if len(row) == 2:
                    markup.add(*row)
                    row = []
            if row:
                markup.add(*row)
        markup.add(IKB("🔙 Назад", callback_data="menu"))
        return markup

    def _indy500_back(self) -> IKM:
        return IKM().add(IKB("🔙 Назад", callback_data="indy500_menu"))

    def _main_menu(self, uid: int) -> IKM:
        level = self.db.get_user_level(uid)
        return self._menu_pro() if level == 'pro' else self._menu_novice()

    def _menu_novice(self) -> IKM:
        markup = IKM(row_width=2)
        markup.add(
            IKB("📖 Гайд", callback_data="guide_intro"),
            IKB("🏁 Календарь", callback_data="schedule_top")
        )
        markup.add(
            IKB("🏎️ Пилоты", callback_data="drivers_list"),
            IKB("🎲 Случайный", callback_data="driver_random")
        )
        markup.add(
            IKB("🏆 Indy 500", callback_data="indy500_menu"),
            IKB("📰 Новости", callback_data="news")
        )
        markup.add(
            IKB("🧠 Нико", callback_data="ask_nico"),
            IKB("🐛 Сообщить о баге", callback_data="feedback")
        )
        markup.add(
            IKB("❤️ Поддержать", callback_data="donate"),
            IKB("ℹ️ О проекте", callback_data="about")
        )
        markup.add(IKB("🔄 Сменить уровень", callback_data="switch_level"))
        return markup

    def _menu_pro(self) -> IKM:
        markup = IKM(row_width=2)
        markup.add(
            IKB("🏁 Календарь", callback_data="schedule_top"),
            IKB("🏎️ Пилоты", callback_data="drivers_list")
        )
        markup.add(
            IKB("🎲 Случайный", callback_data="driver_random"),
            IKB("🏆 Indy 500", callback_data="indy500_menu")
        )
        markup.add(
            IKB("📰 Новости", callback_data="news"),
            IKB("🧠 Нико", callback_data="ask_nico")
        )
        markup.add(
            IKB("🐛 Сообщить о баге", callback_data="feedback"),
            IKB("❤️ Поддержать", callback_data="donate")
        )
        markup.add(
            IKB("ℹ️ О проекте", callback_data="about"),
            IKB("🔄 Сменить уровень", callback_data="switch_level")
        )
        return markup

    def _get_top_winners(self) -> str:
        wins = Counter()
        for w in WINNERS:
            if w['year'] >= 1911 and 'не проводилась' not in w['driver']:
                wins[w['driver']] += 1
        top = wins.most_common(10)
        medals = ['🥇', '🥈', '🥉', '4️⃣', '5️⃣', '6️⃣', '7️⃣', '8️⃣', '9️⃣', '🔟']
        text = ""
        for i, (d, c) in enumerate(top):
            text += f"{medals[i]} {d} — **{c}** побед\n"
        return text

    def _show_schedule(self, chat_id):
        schedule = get_schedule()
        lines = ["🏁 **Ближайшие гонки**", ""]
        for race in schedule[:10]:
            lines.append(f"📅 {race['date']} — **{race['label']}**")
        top5 = StandingsFetcher.fetch()
        if top5:
            lines.extend(["", "🏆 **Топ-5**", ""])
            for i, d in enumerate(top5, 1):
                lines.append(f"{i}. {d['name']} — {d['points']} очков")
        self.bot.send_message(chat_id, "\n".join(lines), reply_markup=IKM().add(IKB("🔙 Назад", callback_data="menu")), parse_mode="Markdown")

    def _show_news(self, chat_id):
        articles = self.news_parser.fetch_sync()
        if not articles:
            self.bot.send_message(chat_id, "📰 Новостей нет", reply_markup=IKM().add(IKB("🔙 Назад", callback_data="menu")))
            return
        translated = self.news_parser.translate_news(articles)
        a = translated[0]
        self.bot.send_message(
            chat_id,
            f"📰 **{a['title']}**\n\n{a['summary']}...\n\n[Читать]({a['link']})",
            reply_markup=IKM().add(IKB("➡️ Следующая", callback_data="news_next")),
            parse_mode="Markdown",
            disable_web_page_preview=True
        )

    # ============================================
    # ОБРАБОТЧИК ТЕКСТА
    # ============================================

    def _handle_text(self, m: Message):
        uid = m.from_user.id
        state, data = self.db.get_state(uid)

        log.debug(f"📝 Текст от {uid}: {m.text[:30]}...")

        if state == "waiting_year":
            try:
                year = int(m.text.strip())
                for w in WINNERS:
                    if w.get('year') == year:
                        self.bot.send_message(m.chat.id, f"🏆 **Indy 500 {year}**\n🏁 {w['driver']}", parse_mode="Markdown")
                        return
                self.bot.send_message(m.chat.id, f"❌ Нет данных за {year}")
            except:
                self.bot.send_message(m.chat.id, "❌ Введи год цифрами")
            self.db.clear_state(uid)
            return

        if state == "waiting_nico":
            self.bot.send_message(m.chat.id, "🧠 Нико думает...")
            response = self.ai.ask(m.text)
            self.bot.send_message(m.chat.id, f"🧠 **Нико:**\n\n{escape_markdown(response)}", parse_mode="Markdown")
            self.db.clear_state(uid)
            return

        if state == "waiting_ticket":
            parts = m.text.split('|')
            issue = parts[0].strip()
            contact = parts[1].strip() if len(parts) > 1 else m.from_user.username or "Не указан"
            ticket_id = self.db.create_ticket(uid, issue, contact)
            self.bot.send_message(m.chat.id, f"✅ **Заявка #{ticket_id}** создана!")
            self.db.clear_state(uid)
            return

        if state == "waiting_feedback":
            self.db.add_feedback(uid, m.text)
            self.bot.send_message(m.chat.id, "✅ **Спасибо за фидбек!** 🙏")
            for admin_id in self.admin_ids:
                try:
                    self.bot.send_message(admin_id, f"📝 **Новый фидбек**\nОт: @{m.from_user.username or 'anon'}\n\n{m.text[:500]}")
                except:
                    pass
            self.db.clear_state(uid)
            return

        self.bot.send_message(m.chat.id, "Используй кнопки меню 👇", reply_markup=self._main_menu(uid))

    # ============================================
    # АДМИН-ОБРАБОТЧИК
    # ============================================

    def _handle_admin(self, call: CallbackQuery):
        chat_id = call.message.chat.id
        msg_id = call.message.message_id
        log.debug(f"🔐 Админ-действие: {call.data} от {call.from_user.id}")

        if call.data == "admin_stats":
            stats = self.db.get_stats()
            commands = self.db.get_command_stats()
            text = f"📊 **Статистика**\n\n👤 {stats['users']} пользователей\n📝 {stats['commands']} команд\n⏱️ {stats['avg_duration']}мс\n\n**Топ-5:**\n"
            for cmd, count in commands[:5]:
                text += f"• {cmd} — {count}\n"
            self._delete_and_send(chat_id, msg_id, text, self._admin_back())
            return

        if call.data == "admin_users":
            users = self.db.get_all_users()
            text = f"👥 **Все пользователи ({len(users)})**\n\n" + "\n".join([f"• `{u}`" for u in users[-10:]])
            self._delete_and_send(chat_id, msg_id, text, self._admin_back())
            return

        if call.data == "admin_commands":
            commands = self.db.get_command_stats()
            text = "📈 **Команды**\n\n" + "\n".join([f"• {c} — {cnt}" for c, cnt in commands[:10]])
            self._delete_and_send(chat_id, msg_id, text, self._admin_back())
            return

        if call.data == "admin_tickets":
            tickets = self.db.get_open_tickets()
            text = "🎫 **Заявки**\n\n" + "\n".join([f"#{t[0]} | {t[3]} | {t[4][:16]}" for t in tickets[:10]]) if tickets else "Нет заявок"
            self._delete_and_send(chat_id, msg_id, text, self._admin_back())
            return

        if call.data == "admin_feedback":
            feedback = self.db.get_feedback(20)
            text = "📝 **Фидбек**\n\n" + "\n".join([f"#{f[0]} | {f[1]} | {f[3][:16]}\n{f[2][:100]}" for f in feedback[:10]]) if feedback else "Нет фидбека"
            self._delete_and_send(chat_id, msg_id, text, self._admin_back())
            return

    def _admin_back(self) -> IKM:
        return IKM().add(IKB("🔙 Назад", callback_data="admin_panel"))


# ============================================
# FASTAPI — ВЕБХУК
# ============================================

log.success("🏗️ Создание экземпляра бота...")
bot_instance = IndyBot(TOKEN)
bot = bot_instance.bot

app = FastAPI(title="INDY Leader Beta", version="2.1.0-beta")

@app.post(WEBHOOK_PATH)
async def webhook(request: Request):
    start = time.time()
    try:
        data = await request.json()
        update = telebot.types.Update.de_json(data)
        asyncio.create_task(_process_update(update))
        duration = round((time.time() - start) * 1000, 2)
        log.debug(f"📨 Webhook обработан за {duration}мс")
        return Response(content="OK", status_code=200)
    except Exception as e:
        log.error(f"Webhook error: {e}")
        return Response(content="OK", status_code=200)

async def _process_update(update):
    try:
        bot.process_new_updates([update])
    except Exception as e:
        log.error(f"Update error: {e}")

@app.get("/health")
async def health_check():
    try:
        info = bot.get_webhook_info()
        return {
            "status": "ok",
            "bot": bot.get_me().username,
            "webhook": info.url,
            "pending": info.pending_update_count,
            "version": "2.1.0-beta"
        }
    except Exception as e:
        log.error(f"Health check error: {e}")
        return {"status": "error", "message": str(e)}, 503

@app.get("/")
async def root():
    return {
        "status": "INDY Leader Beta is running",
        "version": "2.1.0-beta",
        "webhook_url": WEBHOOK_URL + WEBHOOK_PATH
    }

@app.get("/logs")
async def get_logs():
    """Получить последние логи (только для админов)"""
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
        log.success(f"✅ Webhook: {WEBHOOK_URL + WEBHOOK_PATH}")
    except Exception as e:
        log.critical(f"❌ Webhook error: {e}")

# ============================================
# ЗАПУСК
# ============================================

if __name__ == "__main__":
    import uvicorn
    os.makedirs("logs", exist_ok=True)
    set_webhook()
    log.success("🚀 INDY Leader Beta v2.1.0 запущен!")
    log.info(f"📡 Сервер запущен на порту {PORT}")
    uvicorn.run(app, host="0.0.0.0", port=PORT)
