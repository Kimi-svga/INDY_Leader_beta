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
