"""Custom logger with colors and emojis."""

import logging
import os
from datetime import datetime


class BetaLogger:
    """Custom logger with emojis, colors and structure."""

    COLORS = {
        'DEBUG': '\033[90m',
        'INFO': '\033[96m',
        'WARNING': '\033[93m',
        'ERROR': '\033[91m',
        'CRITICAL': '\033[41m\033[97m',
        'SUCCESS': '\033[92m',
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

        console = logging.StreamHandler()
        console.setLevel(logging.DEBUG)
        console.setFormatter(self._formatter())
        self.logger.addHandler(console)

        os.makedirs("logs", exist_ok=True)
        date_str = datetime.now().strftime("%Y%m%d")

        file_handler = logging.FileHandler(
            f'logs/beta_{date_str}.log', encoding='utf-8'
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(levelname)s - %(name)s - %(funcName)s:%(lineno)d - %(message)s'
        ))
        self.logger.addHandler(file_handler)

        err_handler = logging.FileHandler(
            f'logs/beta_errors_{date_str}.log', encoding='utf-8'
        )
        err_handler.setLevel(logging.ERROR)
        err_handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(levelname)s - %(name)s - %(funcName)s:%(lineno)d - %(message)s'
        ))
        self.logger.addHandler(err_handler)

        event_handler = logging.FileHandler(
            f'logs/beta_events_{date_str}.log', encoding='utf-8'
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
        self.logger.info(f"✅ {msg}", *args, **kwargs)

    def event(self, msg, *args, **kwargs):
        self.logger.info(f"📌 {msg}", *args, **kwargs)

    def exception(self, msg, *args, **kwargs):
        self.logger.exception(msg, *args, **kwargs)


log = BetaLogger("indy_beta")
