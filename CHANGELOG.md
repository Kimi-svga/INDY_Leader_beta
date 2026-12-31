# Changelog

Все значимые изменения в проекте dokumentируются в этом файле.

Формат основан на [Keep a Changelog](https://keepachangelog.com/ru/1.0.0/),
и проект следует [Semantic Versioning](https://semver.org/lang/ru/).

## [3.0.0] - 2026-12-31

### Добавлено
- Модульная архитектура вместо монолита `bot_beta.py`
- Пакет `indy_bot/` с разделением на config, logger, data, database, bot, main, services
- Unit тесты для всех модулей (data, database, logger, services)
- GitHub Actions CI pipeline (тесты, линтинг, docker build)
- Release workflow для публикации Docker образов
- Pre-commit хуки (black, flake8, mypy)
- `pyproject.toml` для управления проектом
- `pytest.ini` для конфигурации тестов
- `.env.example` с примером переменных окружения
- `.gitignore` для Python проекта
- Защита webhook через `secret_token`
- Защита endpoint `/logs` через admin ID header

### Исправлено
- `timezone.timedelta` AttributeError в `get_active_users`
- SQL инъекция через двойные кавычки в `close_ticket`
- Голые `except:` блоки заменены на конкретные исключения
- Дублированный `import sys` в `cmd_debug`
- Позиции пилотов приведены к последовательным (1-33)
- Fallback расписание обновлено на сезон 2026
- Убран хардкод admin ID и webhook URL

### Изменено
- Версия bumped с 2.1.0 до 3.0.0
- Dockerfile обновлён для новой точки входа `bot.py`
- README переписан с badges и детальной документацией

### Безопасность
- Webhook теперь проверяет `secret_token` от Telegram
- Endpoint `/logs` защищён проверкой admin ID
- Убраны хардкодленные credentials из кода

## [2.1.0] - Предыдущая версия

Монолитная версия `bot_beta.py` (1457 строк).
