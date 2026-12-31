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
