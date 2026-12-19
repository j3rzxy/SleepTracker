
import asyncio
import json
import os

from pathlib import Path
from datetime import datetime

from aiogram import Bot, Dispatcher
from aiogram.filters import Command
from aiogram.types import Message


# Настройки
BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise ValueError("Не задан BOT_TOKEN")

DATA_FILE = Path(os.getenv("DATA_FILE", "data.json"))

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


# Работа с данными
def load_data():
    if not DATA_FILE.exists():
        return {}

    with open(DATA_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def save_data(data):
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)

    temp_file = DATA_FILE.with_suffix(".tmp")

    with open(temp_file, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)

    os.replace(temp_file, DATA_FILE)


# /start
@dp.message(Command("start"))
async def start(message: Message):
    await message.answer(
        "🌙 <b>SleepTracker — трекер сна</b>\n\n"
        "Я помогу отслеживать продолжительность твоего сна.\n\n"
        "😴 /sleep — ложусь спать\n"
        "☀️ /wake — проснулся\n"
        "📊 /status — текущая запись",
        parse_mode="HTML"
    )


# /sleep
@dp.message(Command("sleep"))
async def sleep(message: Message):
    data = load_data()
    user_id = str(message.from_user.id)

    user = data.get(user_id, {})

    if user.get("sleep_time"):
        await message.answer(
            "😴 Запись сна уже начата!\n"
            "Используй /wake для завершения."
        )
        return

    data[user_id] = {
        "sleep_time": datetime.now().astimezone().isoformat()
    }

    save_data(data)

    await message.answer(
        "😴 Спокойной ночи!\n\n"
        "Я запомнил время начала сна.\n"
        "Когда проснёшься, отправь /wake."
    )


# /wake
@dp.message(Command("wake"))
async def wake(message: Message):
    data = load_data()
    user_id = str(message.from_user.id)

    user = data.get(user_id)

    if not user or not user.get("sleep_time"):
        await message.answer(
            "🤔 Активная запись сна не найдена.\n"
            "Сначала используй /sleep."
        )
        return

    start = datetime.fromisoformat(user["sleep_time"])
    end = datetime.now().astimezone()

    if start.tzinfo is None:
        start = start.astimezone()

    total_seconds = int((end - start).total_seconds())

    if total_seconds < 0:
        await message.answer("⚠️ Некорректное время начала сна.")
        return

    hours, remainder = divmod(total_seconds, 3600)
    minutes = remainder // 60

    data[user_id]["sleep_time"] = None
    save_data(data)

    await message.answer(
        "☀️ <b>Доброе утро!</b>\n\n"
        f"😴 Ты спал: <b>{hours} ч. {minutes} мин.</b>\n\n"
        "💪 Хороший сон — залог энергии!",
        parse_mode="HTML"
    )


# /status
@dp.message(Command("status"))
async def status(message: Message):
    data = load_data()
    user_id = str(message.from_user.id)

    user = data.get(user_id)

    if not user or not user.get("sleep_time"):
        await message.answer(
            "📊 Сейчас нет активной записи сна.\n\n"
            "Используй /sleep для начала отслеживания."
        )
        return

    start = datetime.fromisoformat(user["sleep_time"])

    if start.tzinfo is None:
        start = start.astimezone()

    duration = datetime.now().astimezone() - start
    total_seconds = max(0, int(duration.total_seconds()))

    hours, remainder = divmod(total_seconds, 3600)
    minutes = remainder // 60

    await message.answer(
        "📊 <b>Текущая запись сна</b>\n\n"
        f"🕒 Начало: {start.strftime('%H:%M %d.%m.%Y')}\n"
        f"😴 Прошло: {hours} ч. {minutes} мин.",
        parse_mode="HTML"
    )


# Запуск бота
async def main():
    async with bot:
        await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
