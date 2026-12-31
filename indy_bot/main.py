"""FastAPI application and webhook handling."""

import asyncio
import os
import time
from datetime import datetime

import telebot
from fastapi import FastAPI, Request, Response, Header
from fastapi.responses import JSONResponse

from .config import TOKEN, WEBHOOK_URL, WEBHOOK_PATH, WEBHOOK_SECRET, PORT, ADMIN_IDS
from .bot import IndyBot
from .logger import log


log.success("🏗️ Создание экземпляра бота...")
bot_instance = IndyBot(TOKEN)
bot = bot_instance.bot

app = FastAPI(title="INDY Leader Beta", version="3.0.0")


@app.post(WEBHOOK_PATH)
async def webhook(request: Request, x_telegram_bot_api_secret_token: str = Header(default=None)):
    # Verify secret token if configured
    if WEBHOOK_SECRET and x_telegram_bot_api_secret_token != WEBHOOK_SECRET:
        log.warning("⚠️ Webhook: неверный secret token")
        return Response(content="Forbidden", status_code=403)

    start = time.time()
    try:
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
        bot.process_new_updates([update])
    except Exception as e:
        log.error(f"Update error: {e}")
