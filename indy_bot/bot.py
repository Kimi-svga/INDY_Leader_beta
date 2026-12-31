"""Main Telegram bot class."""

import random
import re
import sys
import time
from collections import Counter
from datetime import datetime
from typing import Optional, Dict

import telebot
from telebot.types import Message, CallbackQuery, InlineKeyboardMarkup as IKM, InlineKeyboardButton as IKB

from .config import TOKEN, GROQ_API_KEY, ADMIN_IDS
from .database import Database
from .data import DRIVERS, WINNERS
from .logger import log
from .services import NicoAI, NewsParser, StandingsFetcher, get_schedule


def escape_markdown(text: str) -> str:
    if not text:
        return text
    chars = r"_*[]()~`>#+-=|{}.!"
    return re.sub(f"([{re.escape(chars)}])", r"\\\1", text)


def find_driver(query: str) -> Optional[Dict]:
    query = query.lower().strip()
    for code, driver in DRIVERS.items():
        name = driver["name"].lower()
        if query in name:
            return driver
        for part in name.split():
            if query == part or query in part:
                return driver
    return None


class IndyBot:
    def __init__(self, token: str):
        log.debug("🏗️ Создание бота...")
        self.bot = telebot.TeleBot(token, threaded=False)
        self.db = Database()
        self.ai = NicoAI()
        self.news_parser = NewsParser()
        self.admin_ids = ADMIN_IDS
        self.start_time = datetime.now()
        log.success("✅ Бот инициализирован")

        self._register_handlers()
        log.success("✅ Все хендлеры зарегистрированы")

    def _register_handlers(self):
        self.bot.message_handler(commands=["start"])(self.cmd_start)
        self.bot.message_handler(commands=["help"])(self.cmd_help)
        self.bot.message_handler(commands=["switch"])(self.cmd_switch)
        self.bot.message_handler(commands=["admin"])(self.cmd_admin)
        self.bot.message_handler(commands=["ticket"])(self.cmd_ticket)

        self.bot.message_handler(commands=["test"])(self.cmd_test)
        self.bot.message_handler(commands=["debug"])(self.cmd_debug)
        self.bot.message_handler(commands=["health"])(self.cmd_health)
        self.bot.message_handler(commands=["feedback"])(self.cmd_feedback)

        self.bot.callback_query_handler(func=lambda c: True)(self._handle_callback)
        self.bot.message_handler(func=lambda m: True)(self._handle_text)

    # ============ КОМАНДЫ ============

    def cmd_start(self, m: Message):
        start_time = time.time()
        uid = m.from_user.id
        name = m.from_user.first_name or "Пользователь"
        username = m.from_user.username or "без_юзернейма"

        log.event(f"👤 Старт: {uid} (@{username})")
        self.db.add_user(uid, username, name)
        level = self.db.get_user_level(uid)

        if level in ["novice", "pro"]:
            lvl_name = "🟢 Новичок" if level == "novice" else "🔴 Продвинутый"
            markup = IKM(row_width=1)
            markup.add(IKB("🔄 Сменить уровень", callback_data="switch_level"))
            markup.add(IKB("🔙 В меню", callback_data="menu"))
            self.bot.send_message(
                m.chat.id,
                f"🏁 **С возвращением, {name}!**\n\n"
                f"Твой уровень: **{lvl_name}**\n"
                f"⚠️ Бета-версия — возможны баги!\n"
                f"/feedback — сообщить о проблеме",
                reply_markup=markup,
                parse_mode="Markdown",
            )
            self.db.log_command(uid, "start", round((time.time() - start_time) * 1000, 2))
            return

        markup = IKM(row_width=2)
        markup.add(IKB("🟢 Новичок", callback_data="level_novice"), IKB("🔴 Продвинутый", callback_data="level_pro"))
        self.bot.send_message(
            m.chat.id,
            f"👋 **Привет, {name}!**\n\n"
            f"Я — INDY Leader Beta.\n\n"
            f"⚠️ Это тестовая версия, возможны баги!\n"
            f"Сообщай о проблемах: /feedback",
            reply_markup=markup,
            parse_mode="Markdown",
        )
        self.db.log_command(uid, "start", round((time.time() - start_time) * 1000, 2))

    def cmd_help(self, m: Message):
        self.bot.send_message(
            m.chat.id,
            "🤖 **INDY Leader Beta — справка**\n\n"
            "/start — главное меню\n"
            "/switch — сменить уровень\n"
            "/admin — админка\n"
            "/ticket — заявка в ТП\n\n"
            "🐛 **Бета-команды:**\n"
            "/test — тестовая панель\n"
            "/debug — отладка\n"
            "/health — статус\n"
            "/feedback — сообщить о баге",
            parse_mode="Markdown",
        )

    def cmd_switch(self, m: Message):
        uid = m.from_user.id
        cur = self.db.get_user_level(uid)
        cur_name = "🟢 Новичок" if cur == "novice" else "🔴 Продвинутый"
        markup = IKM(row_width=2)
        markup.add(IKB("🟢 Новичок", callback_data="level_novice"), IKB("🔴 Продвинутый", callback_data="level_pro"))
        markup.add(IKB("🔙 Назад", callback_data="menu"))
        self.bot.send_message(
            m.chat.id, f"⚙️ **Смена уровня**\n\nТекущий: **{cur_name}**", reply_markup=markup, parse_mode="Markdown"
        )

    def cmd_admin(self, m: Message):
        if m.from_user.id not in self.admin_ids:
            self.bot.reply_to(m, "⛔ Нет доступа")
            return
        markup = IKM(row_width=2)
        markup.add(
            IKB("📊 Статистика", callback_data="admin_stats"), IKB("👥 Пользователи", callback_data="admin_users")
        )
        markup.add(IKB("📈 Команды", callback_data="admin_commands"), IKB("🎫 Заявки", callback_data="admin_tickets"))
        markup.add(IKB("📝 Фидбек", callback_data="admin_feedback"), IKB("🔙 Выйти", callback_data="menu"))
        self.bot.send_message(m.chat.id, "🔐 **Админ-панель (BETA)**", reply_markup=markup, parse_mode="Markdown")

    def cmd_ticket(self, m: Message):
        self.bot.send_message(m.chat.id, "🎫 **Техподдержка**\n\nОпиши проблему:", parse_mode="Markdown")
        self.db.set_state(m.from_user.id, "waiting_ticket")

    # ===== БЕТА-КОМАНДЫ =====

    def cmd_test(self, m: Message):
        if m.from_user.id not in self.admin_ids:
            return
        stats = self.db.get_stats()
        uptime = str(datetime.now() - self.start_time).split(".")[0]
        try:
            webhook = self.bot.get_webhook_info()
            wh_status = f"✅ {webhook.url}" if webhook.url else "❌ Не установлен"
        except Exception:
            wh_status = "❌ Ошибка"
        text = f"""
🧪 **Тестовая панель BETA**

👤 Пользователей: {stats['users']}
📝 Команд: {stats['commands']}
⏱️ Среднее время: {stats['avg_duration']}мс
⏰ Аптайм: {uptime}
🌐 Вебхук: {wh_status}
📦 Версия: v3.0.0
"""
        self.bot.send_message(m.chat.id, text, parse_mode="Markdown")

    def cmd_debug(self, m: Message):
        if m.from_user.id not in self.admin_ids:
            return
        text = f"""
🐛 **Отладка**

Python: {sys.version}
Пилоты: {len(DRIVERS)}
Победители: {len(WINNERS)}
БД: {self.db.path}
Токен: {'✅' if TOKEN else '❌'}
Groq: {'✅' if GROQ_API_KEY else '❌'}
"""
        self.bot.send_message(m.chat.id, text, parse_mode="Markdown")

    def cmd_health(self, m: Message):
        try:
            self.bot.get_me()
            status = "✅ Жив"
        except Exception:
            status = "❌ Мёртв"
        uptime = str(datetime.now() - self.start_time).split(".")[0]
        self.bot.send_message(
            m.chat.id, f"❤️ **Health Check**\n\nБот: {status}\nАптайм: {uptime}", parse_mode="Markdown"
        )

    def cmd_feedback(self, m: Message):
        self.bot.send_message(
            m.chat.id, "📝 **Сообщить о баге**\n\nОпиши проблему одним сообщением.", parse_mode="Markdown"
        )
        self.db.set_state(m.from_user.id, "waiting_feedback")

    # ============ CALLBACKS ============

    def _handle_callback(self, call: CallbackQuery):
        self.bot.answer_callback_query(call.id)
        data = call.data
        uid = call.from_user.id
        chat_id = call.message.chat.id
        msg_id = call.message.message_id

        log.debug(f"📌 Callback: {data} от {uid}")

        if data == "level_novice":
            self.db.set_user_level(uid, "novice")
            self._delete_and_send(chat_id, msg_id, "🟢 **Режим: Новичок**", self._main_menu(uid))
            return

        if data == "level_pro":
            self.db.set_user_level(uid, "pro")
            self._delete_and_send(chat_id, msg_id, "🔴 **Режим: Продвинутый**", self._main_menu(uid))
            return

        if data == "switch_level":
            self.cmd_switch(call.message)
            return

        if data == "menu":
            self._delete_and_send(chat_id, msg_id, "🏁 **Главное меню**", self._main_menu(uid))
            return

        if data.startswith("admin_"):
            if uid not in self.admin_ids:
                return
            self._handle_admin(call)
            return

        if data == "drivers_list":
            self._delete_and_send(chat_id, msg_id, "🏎️ **Выбери пилота**", self._drivers_menu())
            return

        if data == "driver_random":
            code, driver = random.choice(list(DRIVERS.items()))
            self._delete_and_send_driver(chat_id, msg_id, driver)
            return

        if data.startswith("driver_"):
            code = data.replace("driver_", "")
            driver = DRIVERS.get(code)
            if driver:
                self._delete_and_send_driver(chat_id, msg_id, driver)
            return

        if data == "schedule_top":
            self._delete_and_send(chat_id, msg_id, "⏳ Загружаю...", None)
            self._show_schedule(chat_id)
            return

        if data == "indy500_menu":
            markup = IKM(row_width=2)
            markup.add(IKB("📅 По году", callback_data="winner_prompt"), IKB("🏆 Топ-10", callback_data="top_winners"))
            markup.add(IKB("🔙 Назад", callback_data="menu"))
            self._delete_and_send(chat_id, msg_id, "🏆 **Indy 500**", markup)
            return

        if data == "top_winners":
            self._delete_and_send(chat_id, msg_id, "🏆 **Топ-10**\n\n" + self._get_top_winners(), self._indy500_back())
            return

        if data == "winner_prompt":
            self.db.set_state(uid, "waiting_year")
            self._delete_and_send(
                chat_id, msg_id, "📅 **Введи год**:", IKM().add(IKB("🔙 Назад", callback_data="indy500_menu"))
            )
            return

        if data == "news":
            self._delete_and_send(chat_id, msg_id, "📰 Собираю...", None)
            self._show_news(chat_id)
            return

        if data == "ask_nico":
            self.db.set_state(uid, "waiting_nico")
            self._delete_and_send(
                chat_id, msg_id, "🧠 **Нико**\n\nНапиши вопрос:", IKM().add(IKB("🔙 Назад", callback_data="menu"))
            )
            return

        if data == "guide_intro":
            markup = IKM(row_width=2)
            markup.add(IKB("📋 Правила", callback_data="guide_rules"), IKB("🏁 Трассы", callback_data="guide_tracks"))
            markup.add(IKB("🔙 Назад", callback_data="menu"))
            self._delete_and_send(
                chat_id, msg_id, "📖 **Что такое IndyCar?**\n\nАмериканская серия гонок на открытых колесах. 🏁", markup
            )
            return

        if data == "guide_rules":
            self._delete_and_send(
                chat_id,
                msg_id,
                "📋 **Правила**\n\nОчки: 1→50, 2→40...",
                IKM().add(IKB("🔙 Назад", callback_data="guide_intro")),
            )
            return

        if data == "guide_tracks":
            self._delete_and_send(
                chat_id,
                msg_id,
                "🏁 **Трассы**\n\nОвалы, шоссе, улицы.",
                IKM().add(IKB("🔙 Назад", callback_data="guide_intro")),
            )
            return

        if data == "donate":
            self._delete_and_send(
                chat_id,
                msg_id,
                "❤️ **Поддержать**\n\n💰 [DonationAlerts](https://www.donationalerts.com/r/kimi_redrace)",
                IKM().add(IKB("🔙 Назад", callback_data="menu")),
                disable_web_page_preview=True,
            )
            return

        if data == "about":
            self._delete_and_send(
                chat_id,
                msg_id,
                "📘 **О проекте**\n\nНеофициальный бот для фанатов IndyCar.\n\n⚠️ Бета-версия!",
                IKM().add(IKB("🔙 Назад", callback_data="menu")),
                disable_web_page_preview=True,
            )
            return

        if data == "feedback":
            self.cmd_feedback(call.message)
            return

    # ============ ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ ============

    def _delete_and_send(self, chat_id, msg_id, text, markup=None, **kwargs):
        try:
            self.bot.delete_message(chat_id, msg_id)
        except Exception:
            pass
        self.bot.send_message(chat_id, text, reply_markup=markup, parse_mode="Markdown", **kwargs)

    def _delete_and_send_driver(self, chat_id, msg_id, driver):
        try:
            self.bot.delete_message(chat_id, msg_id)
        except Exception:
            pass
        self._send_driver(chat_id, driver)

    def _send_driver(self, chat_id, driver):
        text = f"🏎️ **{driver['name']}**\n🏁 {driver['team']}\n🔢 #{driver['number']}"
        markup = IKM().add(IKB("🔙 Назад", callback_data="drivers_list"))
        if driver.get("image"):
            try:
                self.bot.send_photo(chat_id, driver["image"], caption=text, parse_mode="Markdown", reply_markup=markup)
                return
            except Exception:
                pass
        self.bot.send_message(chat_id, text, parse_mode="Markdown", reply_markup=markup)

    def _drivers_menu(self) -> IKM:
        markup = IKM(row_width=2)
        teams = {}
        for code, d in DRIVERS.items():
            if d["team"] not in teams:
                teams[d["team"]] = []
            teams[d["team"]].append((code, d))
        for team, drivers in sorted(teams.items())[:8]:
            markup.add(IKB(f"━━ {team} ━━", callback_data="noop"))
            row = []
            for code, d in drivers[:4]:
                row.append(IKB(f"{d['name'].split()[-1]} #{d['number']}", callback_data=f"driver_{code}"))
                if len(row) == 2:
                    markup.add(*row)
                    row = []
            if row:
                markup.add(*row)
        markup.add(IKB("🔙 Назад", callback_data="menu"))
        return markup

    def _indy500_back(self) -> IKM:
        return IKM().add(IKB("🔙 Назад", callback_data="indy500_menu"))

    def _main_menu(self, uid: int) -> IKM:
        level = self.db.get_user_level(uid)
        return self._menu_pro() if level == "pro" else self._menu_novice()

    def _menu_novice(self) -> IKM:
        markup = IKM(row_width=2)
        markup.add(IKB("📖 Гайд", callback_data="guide_intro"), IKB("🏁 Календарь", callback_data="schedule_top"))
        markup.add(IKB("🏎️ Пилоты", callback_data="drivers_list"), IKB("🎲 Случайный", callback_data="driver_random"))
        markup.add(IKB("🏆 Indy 500", callback_data="indy500_menu"), IKB("📰 Новости", callback_data="news"))
        markup.add(IKB("🧠 Нико", callback_data="ask_nico"), IKB("🐛 Сообщить о баге", callback_data="feedback"))
        markup.add(IKB("❤️ Поддержать", callback_data="donate"), IKB("ℹ️ О проекте", callback_data="about"))
        markup.add(IKB("🔄 Сменить уровень", callback_data="switch_level"))
        return markup

    def _menu_pro(self) -> IKM:
        markup = IKM(row_width=2)
        markup.add(IKB("🏁 Календарь", callback_data="schedule_top"), IKB("🏎️ Пилоты", callback_data="drivers_list"))
        markup.add(IKB("🎲 Случайный", callback_data="driver_random"), IKB("🏆 Indy 500", callback_data="indy500_menu"))
        markup.add(IKB("📰 Новости", callback_data="news"), IKB("🧠 Нико", callback_data="ask_nico"))
        markup.add(IKB("🐛 Сообщить о баге", callback_data="feedback"), IKB("❤️ Поддержать", callback_data="donate"))
        markup.add(IKB("ℹ️ О проекте", callback_data="about"), IKB("🔄 Сменить уровень", callback_data="switch_level"))
        return markup

    def _get_top_winners(self) -> str:
        wins = Counter()
        for w in WINNERS:
            if w["year"] >= 1911 and "не проводилась" not in w["driver"]:
                wins[w["driver"]] += 1
        top = wins.most_common(10)
        medals = ["🥇", "🥈", "🥉", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]
        text = ""
        for i, (d, c) in enumerate(top):
            text += f"{medals[i]} {d} — **{c}** побед\n"
        return text

    def _show_schedule(self, chat_id):
        schedule = get_schedule()
        lines = ["🏁 **Ближайшие гонки**", ""]
        for race in schedule[:10]:
            lines.append(f"📅 {race['date']} — **{race['label']}**")
        top5 = StandingsFetcher.fetch()
        if top5:
            lines.extend(["", "🏆 **Топ-5**", ""])
            for i, d in enumerate(top5, 1):
                lines.append(f"{i}. {d['name']} — {d['points']} очков")
        self.bot.send_message(
            chat_id,
            "\n".join(lines),
            reply_markup=IKM().add(IKB("🔙 Назад", callback_data="menu")),
            parse_mode="Markdown",
        )

    def _show_news(self, chat_id):
        articles = self.news_parser.fetch_sync()
        if not articles:
            self.bot.send_message(
                chat_id, "📰 Новостей нет", reply_markup=IKM().add(IKB("🔙 Назад", callback_data="menu"))
            )
            return
        translated = self.news_parser.translate_news(articles)
        a = translated[0]
        self.bot.send_message(
            chat_id,
            f"📰 **{a['title']}**\n\n{a['summary']}...\n\n[Читать]({a['link']})",
            reply_markup=IKM().add(IKB("➡️ Следующая", callback_data="news_next")),
            parse_mode="Markdown",
            disable_web_page_preview=True,
        )

    # ============ ОБРАБОТЧИК ТЕКСТА ============

    def _handle_text(self, m: Message):
        uid = m.from_user.id
        state, data = self.db.get_state(uid)

        log.debug(f"📝 Текст от {uid}: {m.text[:30]}...")

        if state == "waiting_year":
            try:
                year = int(m.text.strip())
                for w in WINNERS:
                    if w.get("year") == year:
                        self.bot.send_message(
                            m.chat.id, f"🏆 **Indy 500 {year}**\n🏁 {w['driver']}", parse_mode="Markdown"
                        )
                        self.db.clear_state(uid)
                        return
                self.bot.send_message(m.chat.id, f"❌ Нет данных за {year}")
            except (ValueError, TypeError):
                self.bot.send_message(m.chat.id, "❌ Введи год цифрами")
            self.db.clear_state(uid)
            return

        if state == "waiting_nico":
            self.bot.send_message(m.chat.id, "🧠 Нико думает...")
            response = self.ai.ask(m.text)
            self.bot.send_message(m.chat.id, f"🧠 **Нико:**\n\n{escape_markdown(response)}", parse_mode="Markdown")
            self.db.clear_state(uid)
            return

        if state == "waiting_ticket":
            parts = m.text.split("|")
            issue = parts[0].strip()
            contact = parts[1].strip() if len(parts) > 1 else m.from_user.username or "Не указан"
            ticket_id = self.db.create_ticket(uid, issue, contact)
            self.bot.send_message(m.chat.id, f"✅ **Заявка #{ticket_id}** создана!")
            self.db.clear_state(uid)
            return

        if state == "waiting_feedback":
            self.db.add_feedback(uid, m.text)
            self.bot.send_message(m.chat.id, "✅ **Спасибо за фидбек!** 🙏")
            for admin_id in self.admin_ids:
                try:
                    self.bot.send_message(
                        admin_id, f"📝 **Новый фидбек**\nОт: @{m.from_user.username or 'anon'}\n\n{m.text[:500]}"
                    )
                except Exception:
                    pass
            self.db.clear_state(uid)
            return

        self.bot.send_message(m.chat.id, "Используй кнопки меню 👇", reply_markup=self._main_menu(uid))

    # ============ АДМИН-ОБРАБОТЧИК ============

    def _handle_admin(self, call: CallbackQuery):
        chat_id = call.message.chat.id
        msg_id = call.message.message_id
        log.debug(f"🔐 Админ-действие: {call.data} от {call.from_user.id}")

        if call.data == "admin_stats":
            stats = self.db.get_stats()
            commands = self.db.get_command_stats()
            text = (
                f"📊 **Статистика**\n\n"
                f"👤 {stats['users']} пользователей\n"
                f"📝 {stats['commands']} команд\n"
                f"⏱️ {stats['avg_duration']}мс\n\n"
                f"**Топ-5:**\n"
            )
            for cmd, count in commands[:5]:
                text += f"• {cmd} — {count}\n"
            self._delete_and_send(chat_id, msg_id, text, self._admin_back())
            return

        if call.data == "admin_users":
            users = self.db.get_all_users()
            text = f"👥 **Все пользователи ({len(users)})**\n\n" + "\n".join([f"• `{u}`" for u in users[-10:]])
            self._delete_and_send(chat_id, msg_id, text, self._admin_back())
            return

        if call.data == "admin_commands":
            commands = self.db.get_command_stats()
            text = "📈 **Команды**\n\n" + "\n".join([f"• {c} — {cnt}" for c, cnt in commands[:10]])
            self._delete_and_send(chat_id, msg_id, text, self._admin_back())
            return

        if call.data == "admin_tickets":
            tickets = self.db.get_open_tickets()
            text = (
                "🎫 **Заявки**\n\n" + "\n".join([f"#{t[0]} | {t[3]} | {t[4][:16]}" for t in tickets[:10]])
                if tickets
                else "Нет заявок"
            )
            self._delete_and_send(chat_id, msg_id, text, self._admin_back())
            return

        if call.data == "admin_feedback":
            feedback = self.db.get_feedback(20)
            text = (
                "📝 **Фидбек**\n\n"
                + "\n".join([f"#{f[0]} | {f[1]} | {f[3][:16]}\n{f[2][:100]}" for f in feedback[:10]])
                if feedback
                else "Нет фидбека"
            )
            self._delete_and_send(chat_id, msg_id, text, self._admin_back())
            return

    def _admin_back(self) -> IKM:
        return IKM().add(IKB("🔙 Назад", callback_data="admin_panel"))
