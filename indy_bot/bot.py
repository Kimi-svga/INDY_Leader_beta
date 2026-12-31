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
