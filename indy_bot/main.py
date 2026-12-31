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
