"""Configuration from environment variables."""

import os
import sys

from .logger import log


TOKEN = os.getenv("BOT_TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "")
WEBHOOK_PATH = "/webhook"
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "")
PORT = int(os.getenv("PORT", 8000))
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
