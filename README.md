# INDY Leader Beta v3.0.0

Telegram-бот для фанатов IndyCar. FastAPI + Webhook + модульная архитектура.

## Возможности

- 🏎️ База пилотов с фото
- 🏆 История побед Indy 500 (1911–2026)
- 📅 Календарь гонок и топ-5
- 📰 Новости из ESPN, The Race, Motorsport
- 🧠 Нико — AI-ассистент по IndyCar (Groq API)
- 🎫 Система заявок в техподдержку
- 📝 Обратная связь от пользователей
- 🔐 Админ-панель со статистикой

## Структура проекта

```
indy_bot/
├── __init__.py
├── config.py          # Конфигурация из env
├── logger.py          # Кастомный логгер
├── data.py            # Данные: пилоты, победители
├── database.py        # SQLite слой
├── bot.py             # Основной класс бота
├── main.py            # FastAPI + webhook
└── services/
    └── __init__.py    # Translator, NicoAI, NewsParser, StandingsFetcher
bot.py                 # Точка входа
```

## Установка

```bash
pip install -r requirements.txt
cp .env.example .env  # заполните значения
python bot.py
```

## Переменные окружения

См. `.env.example`.

## Docker

```bash
docker build -t indy-leader .
docker run -e BOT_TOKEN=... -e WEBHOOK_URL=... indy-leader
```
