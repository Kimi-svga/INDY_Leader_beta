# INDY Leader Beta

[![CI](https://github.com/Kimi-svga/INDY_Leader_beta/actions/workflows/ci.yml/badge.svg)](https://github.com/Kimi-svga/INDY_Leader_beta/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-GPL--3.0-blue.svg)](LICENSE)
[![Version](https://img.shields.io/badge/version-3.0.0-green.svg)](https://github.com/Kimi-svga/INDY_Leader_beta/releases)

Telegram-бот для фанатов IndyCar. FastAPI + Webhook + модульная архитектура.

## Возможности

- 🏎️ **База пилотов** — 33 пилота с фото и информацией о командах
- 🏆 **История Indy 500** — победители с 1911 по 2026 год
- 📅 **Календарь гонок** — ближайшие гонки и топ-5 чемпионата
- 📰 **Новости** — аггрегатор из ESPN, The Race, Motorsport
- 🧠 **Нико (AI)** — умный ассистент по IndyCar на Groq API
- 🎫 **Техподдержка** — система заявок от пользователей
- 📝 **Обратная связь** — сбор фидбека с уведомлением админов
- 🔐 **Админ-панель** — статистика, пользователи, заявки

## Структура проекта

```
indy_bot/
├── __init__.py          # Инициализация пакета
├── config.py            # Конфигурация из environment variables
├── logger.py            # Кастомный логгер с цветами и эмодзи
├── data.py              # Данные: пилоты, победители Indy 500
├── database.py          # SQLite слой (users, stats, tickets, feedback)
├── bot.py               # Основной класс Telegram бота
├── main.py              # FastAPI приложение и webhook
└── services/
    └── __init__.py      # Translator, NicoAI, NewsParser, StandingsFetcher

tests/                   # Unit тесты
├── conftest.py          # Pytest конфигурация
├── test_data.py         # Тесты данных
├── test_database.py     # Тесты БД
├── test_logger.py       # Тесты логгера
└── test_services.py     # Тесты сервисов

.github/workflows/
├── ci.yml               # CI.pipeline (тесты, линтинг, docker)
└── release.yml          # Release pipeline

bot.py                   # Точка входа
Dockerfile               # Docker образ
pyproject.toml           # Конфигурация проекта
.pypre-commit-config.yaml # Pre-commit хуки
```

## Быстрый старт

### Локальная установка

```bash
# Клонировать репозиторий
git clone https://github.com/Kimi-svga/INDY_Leader_beta.git
cd INDY_Leader_beta

# Установить зависимости
pip install -r requirements.txt

# Настроить environment variables
cp .env.example .env
# Отредактируйте .env и заполните значения

# Запустить бота
python bot.py
```

### Docker

```bash
# Собрать образ
docker build -t indy-leader .

# Запустить контейнер
docker run -d \
  -e BOT_TOKEN=your_token \
  -e WEBHOOK_URL=https://your-app.onrender.com \
  -e WEBHOOK_SECRET=your_secret \
  -e ADMIN_IDS=123456789 \
  -p 8000:8000 \
  indy-leader
```

## Переменные окружения

| Переменная | Обязательна | Описание |
|-----------|-------------|----------|
| `BOT_TOKEN` | Да | Токен Telegram бота от BotFather |
| `WEBHOOK_URL` | Да | Публичный URL вашего сервера |
| `WEBHOOK_SECRET` | Рекомендуется | Секретный токен для защиты webhook |
| `ADMIN_IDS` | Да | ID админов через запятую |
| `GROQ_API_KEY` | Нет | API ключ Groq для Nico AI |
| `PORT` | Нет | Порт сервера (по умолчанию 8000) |

См. `.env.example` для полного списка.

## Разработка

### Установка dev зависимостей

```bash
pip install -r requirements.txt
pre-commit install
```

### Запуск тестов

```bash
pytest tests/ -v
```

### Линтинг

```bash
black indy_bot/ tests/
flake8 indy_bot/ tests/
mypy indy_bot/
```

### Pre-commit хуки

```bash
pre-commit install
pre-commit run --all-files
```

## CI/CD

Projekt использует GitHub Actions:

- **CI** — запускается при каждом push/PR:
  - Тесты на Python 3.11 и 3.12
  - Линтинг (black, flake8, mypy)
  - Сборка Docker образа
- **Release** — при push tag `v*`:
  - Сборка и публикация Docker образа
  - Создание GitHub Release

## Лицензия

GNU General Public License v3.0 — см. [LICENSE](LICENSE).

## Автор

P4/9 · Gabriella Projects
