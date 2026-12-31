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

ADMIN_IDS = [
    int(x.strip())
    for x in os.getenv("ADMIN_IDS", "").split(",")
    if x.strip()
]

if not TOKEN:
    log.critical("❌ BOT_TOKEN не задан")
    sys.exit(1)

if not WEBHOOK_URL:
    log.warning("⚠️ WEBHOOK_URL не задан — webhook не будет установлен")

if not WEBHOOK_SECRET:
    log.warning("⚠️ WEBHOOK_SECRET не задан — webhook не защищён")

if not ADMIN_IDS:
    log.warning("⚠️ ADMIN_IDS не задан — админка недоступна")

log.success("🚀 INDY Leader Beta v3.0.0 запускается...")
log.info(f"✅ Админы: {ADMIN_IDS}")
