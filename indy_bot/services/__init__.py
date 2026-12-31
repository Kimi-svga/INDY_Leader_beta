"""Services: Translator, NicoAI, NewsParser, StandingsFetcher, schedule."""

import asyncio
import time
from datetime import datetime, timezone

import aiohttp
import feedparser
import requests
from googletrans import Translator as GoogleTranslator

from ..logger import log
from ..config import GROQ_API_KEY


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
