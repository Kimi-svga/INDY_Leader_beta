"""Main Telegram bot class."""

import random
import re
import sys
import time
from collections import Counter
from datetime import datetime
from typing import Optional, Dict

import telebot
from telebot.types import (
    Message, CallbackQuery,
    InlineKeyboardMarkup as IKM,
    InlineKeyboardButton as IKB
)

from .config import TOKEN, GROQ_API_KEY, ADMIN_IDS
from .database import Database
from .data import DRIVERS, WINNERS
from .logger import log
from .services import NicoAI, NewsParser, StandingsFetcher, get_schedule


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
        self.bot.message_handler(commands=['start'])(self.cmd_start)
        self.bot.message_handler(commands=['help'])(self.cmd_help)
        self.bot.message_handler(commands=['switch'])(self.cmd_switch)
        self.bot.message_handler(commands=['admin'])(self.cmd_admin)
        self.bot.message_handler(commands=['ticket'])(self.cmd_ticket)

        self.bot.message_handler(commands=['test'])(self.cmd_test)
        self.bot.message_handler(commands=['debug'])(self.cmd_debug)
        self.bot.message_handler(commands=['health'])(self.cmd_health)
        self.bot.message_handler(commands=['feedback'])(self.cmd_feedback)

        self.bot.callback_query_handler(func=lambda c: True)(self._handle_callback)
        self.bot.message_handler(func=lambda m: True)(self._handle_text)

    # ============ КОМАНДЫ ============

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
