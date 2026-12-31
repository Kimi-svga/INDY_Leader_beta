"""FastAPI application and webhook handling."""

import asyncio
import os
import time
from datetime import datetime

import telebot
from fastapi import FastAPI, Request, Response, Header
from fastapi.responses import JSONResponse

from .config import (
    TOKEN, WEBHOOK_URL, WEBHOOK_PATH, WEBHOOK_SECRET, PORT, ADMIN_IDS,
    validate_config, log_startup
)
from .bot import IndyBot
from .logger import log


# Create bot instance only if token is available
bot_instance = None
bot = None
app = FastAPI(title="INDY Leader Beta", version="3.0.0")


def init_bot():
    """Initialize the bot instance. Must be called before using bot endpoints."""
    global bot_instance, bot
    if bot_instance is None:
        if not TOKEN:
            raise RuntimeError("BOT_TOKEN is not set")
        log.success("🏗️ Создание экземпляра бота...")
        bot_instance = IndyBot(TOKEN)
        bot = bot_instance.bot
    return bot_instance


@app.post(WEBHOOK_PATH)
async def webhook(request: Request, x_telegram_bot_api_secret_token: str = Header(default=None)):
    # Verify secret token if configured
    if WEBHOOK_SECRET and x_telegram_bot_api_secret_token != WEBHOOK_SECRET:
        log.warning("⚠️ Webhook: неверный secret token")
        return Response(content="Forbidden", status_code=403)

    start = time.time()
    try:
        init_bot()
        data = await request.json()
        update = telebot.types.Update.de_json(data)
        asyncio.create_task(_process_update(update))
        duration = round((time.time() - start) * 1000, 2)
        log.debug(f"📨 Webhook обработан за {duration}мс")
        return Response(content="OK", status_code=200)
    except Exception as e:
        log.error(f"Webhook error: {e}")
        return Response(content="OK", status_code=200)


async def _process_update(update):
    try:
        if bot is None:
            init_bot()
        bot.process_new_updates([update])
    except Exception as e:
        log.error(f"Update error: {e}")


@app.get("/health")
async def health_check():
    try:
        init_bot()
        info = bot.get_webhook_info()
        return {
            "status": "ok",
            "bot": bot.get_me().username,
            "webhook": info.url,
            "pending": info.pending_update_count,
            "version": "3.0.0"
        }
    except Exception as e:
        log.error(f"Health check error: {e}")
        return JSONResponse({"status": "error", "message": str(e)}, status_code=503)


@app.get("/")
async def root():
    return {
        "status": "INDY Leader Beta is running",
        "version": "3.0.0",
        "webhook_url": WEBHOOK_URL + WEBHOOK_PATH if WEBHOOK_URL else None
    }


@app.get("/logs")
async def get_logs(x_admin_id: int = Header(default=0)):
    """Получить последние логи (только для админов)."""
    if x_admin_id not in ADMIN_IDS:
        return JSONResponse({"error": "Forbidden"}, status_code=403)
    try:
        log_file = f'logs/beta_{datetime.now().strftime("%Y%m%d")}.log'
        with open(log_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()[-50:]
        return {"logs": lines}
    except FileNotFoundError:
        return {"logs": []}


def set_webhook():
    if not WEBHOOK_URL:
        log.warning("⚠️ WEBHOOK_URL не задан, пропускаем установку webhook")
        return
    try:
        init_bot()
        bot.remove_webhook()
        time.sleep(0.5)
        bot.set_webhook(
            url=WEBHOOK_URL + WEBHOOK_PATH,
            max_connections=40,
            drop_pending_updates=True,
            secret_token=WEBHOOK_SECRET if WEBHOOK_SECRET else None
        )
        log.success(f"✅ Webhook: {WEBHOOK_URL + WEBHOOK_PATH}")
    except Exception as e:
        log.critical(f"❌ Webhook error: {e}")


def main():
    if not validate_config():
        import sys
        sys.exit(1)
    log_startup()
    os.makedirs("logs", exist_ok=True)
    set_webhook()
    log.success("🚀 INDY Leader Beta v3.0.0 запущен!")
    log.info(f"📡 Сервер запущен на порту {PORT}")
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=PORT)


if __name__ == "__main__":
    main()
