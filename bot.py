import os
import asyncio
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler,
    MessageHandler, ContextTypes, filters
)

users = {}
waiting = []
pairs = {}
blocked = set()

MENU = ReplyKeyboardMarkup(
    [["🔎 Найти друга"], ["⏹ Завершить", "🚫 Пожаловаться"]],
    resize_keyboard=True
)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    users.setdefault(uid, {"age": None, "registered": False})
    await update.message.reply_text(
        "Добро пожаловать в AnonLink!\n"
        "Укажи свой возраст (13–17 лет).",
    )

async def message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    text = update.message.text

    if uid not in users:
        await start(update, context)
        return

    if not users[uid]["registered"]:
        if not text.isdigit() or not 13 <= int(text) <= 17:
            await update.message.reply_text("Введи число от 13 до 17.")
            return
        users[uid]["age"] = int(text)
        users[uid]["registered"] = True
        await update.message.reply_text("Регистрация завершена!", reply_markup=MENU)
        return

    if text == "🔎 Найти друга":
        if uid in pairs or uid in waiting:
            await update.message.reply_text("Ты уже ищешь или общаешься.")
            return
        for other in waiting[:]:
            if abs(users[uid]["age"] - users[other]["age"]) <= 2:
                waiting.remove(other)
                pairs[uid] = other
                pairs[other] = uid
                await context.bot.send_message(uid, "Собеседник найден!", reply_markup=MENU)
                await context.bot.send_message(other, "Собеседник найден!", reply_markup=MENU)
                return
        waiting.append(uid)
        await update.message.reply_text("Ищем друга...", reply_markup=MENU)
        return

    if text == "⏹ Завершить":
        await stop(update, context)
        return

    if text == "🚫 Пожаловаться":
        await update.message.reply_text("Жалоба принята. Для проверки обратись к модератору.")
        return

    if uid in pairs:
        other = pairs[uid]
        if (other, uid) not in blocked:
            await context.bot.send_message(other, text)

async def stop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    other = pairs.pop(uid, None)
    if other:
        pairs.pop(other, None)
        await context.bot.send_message(other, "Разговор завершён.")
    if uid in waiting:
        waiting.remove(uid)
    await update.message.reply_text("Поиск или разговор завершён.", reply_markup=MENU)

async def main():
    token = os.environ["BOT_TOKEN"]
    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("stop", stop))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, message))
    await app.initialize()
    await app.start()
    await app.updater.start_polling()
    await asyncio.Event().wait()

if __name__ == "__main__":
    asyncio.run(main())
