import os
import asyncio
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    ContextTypes, filters
)

users = {}
waiting = []
pairs = {}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    users.setdefault(uid, {"gender": None, "age": None, "registered": False})

    keyboard = [["👦 Мужской", "👧 Женский"]]
    await update.message.reply_text(
        "🎭 Добро пожаловать в AnonLink!\n\nВыбери свой пол:",
        reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    )

async def message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    text = update.message.text

    if uid not in users:
        await start(update, context)
        return

    if not users[uid]["gender"]:
        if text not in ["👦 Мужской", "👧 Женский"]:
            await update.message.reply_text("Выбери вариант кнопкой.")
            return
        users[uid]["gender"] = text
        await update.message.reply_text("Сколько тебе лет? Введи число.")
        return

    if not users[uid]["age"]:
        if not text.isdigit() or not 13 <= int(text) <= 17:
            await update.message.reply_text("Укажи возраст от 13 до 17 лет.")
            return
        users[uid]["age"] = int(text)
        users[uid]["registered"] = True
        keyboard = [["🔎 Найти собеседника"]]
        await update.message.reply_text(
            "Регистрация завершена! 🎉",
            reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
        )
        return

    if text == "🔎 Найти собеседника":
        if uid in pairs:
            await update.message.reply_text("Ты уже общаешься.")
            return
        if uid in waiting:
            await update.message.reply_text("Ищем собеседника...")
            return

        for other in waiting:
            if abs(users[uid]["age"] - users[other]["age"]) <= 2:
                waiting.remove(other)
                pairs[uid] = other
                pairs[other] = uid
                await context.bot.send_message(uid, "🎉 Собеседник найден!")
                await context.bot.send_message(other, "🎉 Собеседник найден!")
                return

        waiting.append(uid)
        await update.message.reply_text("🔎 Ищем собеседника...")

    elif text == "⏹ Завершить":
        await stop(update, context)

    elif uid in pairs:
        other = pairs[uid]
        await context.bot.send_message(other, text)

async def stop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    other = pairs.pop(uid, None)
    if other:
        pairs.pop(other, None)
        await context.bot.send_message(other, "Собеседник завершил разговор.")
    if uid in waiting:
        waiting.remove(uid)
    await update.message.reply_text("Разговор завершён.")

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
