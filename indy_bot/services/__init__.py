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
