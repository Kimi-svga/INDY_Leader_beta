"""Services: Translator, NicoAI, NewsParser, StandingsFetcher, schedule."""

import asyncio
import time
from datetime import datetime, timezone
from typing import Optional, Dict, Any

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

    def translate(self, text: str, dest: str = "ru") -> str:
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
    def __init__(self, api_key: Optional[str] = None):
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
                headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                json={
                    "model": "llama-3.3-70b-versatile",
                    "messages": [
                        {
                            "role": "system",
                            "content": "Ты — Нико, эксперт по IndyCar. Отвечай на русском, дерзко и по делу.",
                        },
                        {"role": "user", "content": question},
                    ],
                    "temperature": 0.7,
                    "max_tokens": 500,
                },
                timeout=30,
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


class NewsParser:
    SOURCES = {
        "espn": "https://site.api.espn.com/apis/site/v2/sports/racing/irl/news",
        "therace": "https://www.the-race.com/category/indycar/rss",
        "motorsport": "https://www.motorsport.com/indycar/rss/",
    }

    def __init__(self):
        self.translator = Translator()
        log.debug("📰 Парсер новостей инициализирован")

    async def fetch_all(self) -> list:
        start = time.time()
        all_news = []
        for name, url in self.SOURCES.items():
            if name == "espn":
                continue
            try:
                feed = feedparser.parse(url)
                for entry in feed.entries[:3]:
                    all_news.append(
                        {
                            "title": entry.get("title", ""),
                            "summary": entry.get("summary", "")[:300],
                            "link": entry.get("link", "#"),
                            "source": name,
                        }
                    )
            except Exception as e:
                log.warning(f"RSS ошибка {name}: {e}")

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(self.SOURCES["espn"], timeout=10) as resp:
                    data = await resp.json()
                    for article in data.get("articles", [])[:3]:
                        all_news.append(
                            {
                                "title": article.get("headline", ""),
                                "summary": article.get("description", "")[:300],
                                "link": article.get("links", {}).get("web", {}).get("href", "#"),
                                "source": "espn",
                            }
                        )
        except Exception as e:
            log.warning(f"ESPN ошибка: {e}")

        duration = round((time.time() - start) * 1000, 2)
        log.debug(f"📰 Новости собраны за {duration}мс, {len(all_news)} статей")
        return all_news

    def fetch_sync(self) -> list:
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        return loop.run_until_complete(self.fetch_all())

    def translate_news(self, articles: list) -> list:
        translated = []
        for article in articles:
            try:
                translated.append(
                    {
                        "title": self.translator.translate(article["title"]),
                        "summary": self.translator.translate(article["summary"]),
                        "link": article["link"],
                        "source": article["source"],
                    }
                )
            except Exception as e:
                log.warning(f"Ошибка перевода: {e}")
                translated.append(article)
        return translated


class StandingsFetcher:
    @staticmethod
    def fetch() -> list:
        try:
            start = time.time()
            url = "https://site.api.espn.com/apis/site/v2/sports/racing/irl/standings"
            resp = requests.get(url, timeout=10)
            data = resp.json()
            top5 = []
            for entry in data.get("standings", [{}])[0].get("entries", [])[:5]:
                top5.append(
                    {
                        "name": entry.get("athlete", {}).get("displayName", "Неизвестно"),
                        "points": entry.get("points", 0),
                    }
                )
            duration = round((time.time() - start) * 1000, 2)
            log.debug(f"🏆 Топ-5 загружен за {duration}мс")
            return top5
        except Exception as e:
            log.warning(f"Ошибка загрузки топ-5: {e}")
            return []


SCHEDULE_CACHE: Dict[str, Any] = {"data": None, "timestamp": None}

FALLBACK_SCHEDULE = [
    {"date": "08.03", "label": "Grand Prix of St. Petersburg"},
    {"date": "22.03", "label": "Grand Prix of The Philippines"},
    {"date": "05.04", "label": "Grand Prix of Long Beach"},
    {"date": "19.04", "label": "Grand Prix of Barber Motorsports Park"},
    {"date": "03.05", "label": "Grand Prix of Indianapolis (Road Course)"},
    {"date": "24.05", "label": "Indianapolis 500"},
    {"date": "07.06", "label": "Grand Prix of Detroit"},
    {"date": "21.06", "label": "Grand Prix of Road America"},
    {"date": "05.07", "label": "Grand Prix of Mid-Ohio"},
    {"date": "19.07", "label": "Grand Prix of Iowa"},
]


def get_schedule() -> list:
    if SCHEDULE_CACHE["data"] and SCHEDULE_CACHE["timestamp"]:
        age = (datetime.now() - SCHEDULE_CACHE["timestamp"]).seconds
        if age < 3600:
            log.debug(f"📅 Расписание из кеша ({age//60}мин)")
            return SCHEDULE_CACHE["data"]

    try:
        start = time.time()
        url = "https://site.api.espn.com/apis/site/v2/sports/racing/irl/scoreboard?seasontype=2&level=3"
        resp = requests.get(url, timeout=10)
        data = resp.json()
        calendar = data.get("leagues", [{}])[0].get("calendar", [])
        now = datetime.now(timezone.utc)
        future = []
        for event in calendar:
            start_date = event.get("startDate", "")
            if not start_date:
                continue
            try:
                date = datetime.fromisoformat(start_date.replace("Z", "+00:00"))
                if date > now:
                    future.append({"label": event.get("label", "Неизвестная гонка"), "date": date.strftime("%d.%m.%Y")})
            except (ValueError, TypeError):
                continue
        if future:
            SCHEDULE_CACHE["data"] = future[:10]
            SCHEDULE_CACHE["timestamp"] = datetime.now()
            duration = round((time.time() - start) * 1000, 2)
            log.debug(f"📅 Расписание обновлено за {duration}мс, {len(future)} гонок")
            return future[:10]
    except Exception as e:
        log.warning(f"Ошибка загрузки расписания: {e}")

    log.warning("⚠️ Использую статическое расписание")
    return FALLBACK_SCHEDULE
