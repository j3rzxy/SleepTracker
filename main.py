
import asyncio
import json
import os

from pathlib import Path
from datetime import datetime

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import (
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton
)


# Настройки
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()

if not BOT_TOKEN:
    raise ValueError("Не задан BOT_TOKEN")

DATA_FILE = Path(os.getenv("DATA_FILE", "data.json"))

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


# Тексты кнопок
BTN_SLEEP = "😴 Начать сон"
BTN_WAKE = "☀️ Проснулся"
BTN_STATUS = "📊 Статус сна"
BTN_NORMS = "📚 Нормы сна"
BTN_RISKS = "⚠️ Последствия недосыпа"


# Клавиатура
keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text=BTN_SLEEP),
            KeyboardButton(text=BTN_WAKE)
        ],
        [
            KeyboardButton(text=BTN_STATUS),
            KeyboardButton(text=BTN_NORMS)
        ],
        [
            KeyboardButton(text=BTN_RISKS)
        ]
    ],
    resize_keyboard=True,
    is_persistent=True,
    input_field_placeholder="Выберите действие..."
)


# Загрузка данных
def load_data():
    if not DATA_FILE.exists():
        return {}

    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

        return data if isinstance(data, dict) else {}

    except (json.JSONDecodeError, OSError):
        raise RuntimeError("Не удалось прочитать data.json")


# Сохранение данных
def save_data(data):
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)

    temp_file = DATA_FILE.with_suffix(".tmp")

    with open(temp_file, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)

    os.replace(temp_file, DATA_FILE)


# Текст с нормами сна

def get_sleep_norms():
    return (
        "📚 <b>Рекомендуемые нормы сна</b>\n\n"

        "👶 Новорождённые (0–3 месяца): 14–17 часов\n"
        "🍼 Младенцы (4–12 месяцев): 12–16 часов\n"
        "🧒 Дети (1–2 года): 11–14 часов\n"
        "🎨 Дошкольники (3–5 лет): 10–13 часов\n"
        "🎒 Школьники (6–12 лет): 9–12 часов\n"
        "🧑‍🎓 Подростки (13–17 лет): 8–10 часов\n"
        "🧑 Взрослые (18–60 лет): 7 и более часов\n"
        "👨‍🦳 Взрослые (61–64 года): 7–9 часов\n"
        "👵 Пожилые (65+ лет): 7–8 часов\n\n"

        "💡 Для детей нормы учитывают дневной сон "
        "там, где он предусмотрен рекомендациями.\n\n"

        "🌙 <b>Советы для улучшения сна</b>\n\n"

        "1️⃣ <b>Соблюдай режим</b>\n"
        "Ложись спать и просыпайся примерно в одно "
        "и то же время каждый день, даже в выходные.\n\n"

        "2️⃣ <b>Подготовь спальню</b>\n"
        "Сделай комнату тихой, тёмной, прохладной "
        "и комфортной для сна.\n\n"

        "3️⃣ <b>Ограничь использование гаджетов</b>\n"
        "Отложи телефон, компьютер и другие устройства "
        "минимум за 30 минут до сна.\n\n"

        "4️⃣ <b>Следи за питанием</b>\n"
        "Избегай кофеина во второй половине дня, "
        "обильной еды и алкоголя перед сном.\n\n"

        "5️⃣ <b>Будь физически активен</b>\n"
        "Регулярно занимайся физической активностью "
        "и проводи время на свежем воздухе.\n\n"

        "6️⃣ <b>Создай вечерний ритуал</b>\n"
        "Перед сном попробуй почитать книгу, принять "
        "тёплый душ или выполнить дыхательные упражнения.\n\n"

        "7️⃣ <b>Избегай переутомления</b>\n"
        "Выделяй достаточно времени для отдыха и не "
        "жертвуй сном ради работы или развлечений.\n\n"

        "❤️ <b>Помни:</b>\n"
        "Качественный сон зависит не только от его "
        "продолжительности, но и от регулярности "
        "и условий отдыха.\n\n"

        "Если проблемы со сном сохраняются, "
        "обратись к врачу."
    )



# Текст о последствиях недосыпа
def get_sleep_risks():
    return (
        "⚠️ <b>Последствия регулярного недосыпа</b>\n\n"

        "🧠 <b>Мозговая деятельность</b>\n"
        "Ухудшение памяти, концентрации и способности "
        "принимать решения.\n\n"

        "😟 <b>Эмоциональное состояние</b>\n"
        "Раздражительность, перепады настроения, "
        "повышенный риск депрессивных состояний.\n\n"

        "❤️ <b>Сердечно-сосудистая система</b>\n"
        "Повышение риска гипертонии и заболеваний сердца.\n\n"

        "⚖️ <b>Обмен веществ</b>\n"
        "Повышение риска ожирения и сахарного диабета.\n\n"

        "🛡 <b>Иммунитет</b>\n"
        "Ухудшение способности организма противостоять инфекциям.\n\n"

        "🚗 <b>Безопасность</b>\n"
        "Замедление реакции, ошибки и повышенный риск несчастных случаев.\n\n"

        "💡 Недостаток сна на регулярной основе может "
        "негативно влиять на физическое и психическое здоровье.\n\n"

        "Не стоит путать одну короткую ночь с хроническим недосыпом."
    )


# /start
@dp.message(Command("start"))
async def start(message: Message):
    await message.answer(
        "🌙 <b>Добро пожаловать в SleepTracker!</b>\n\n"
        "Я помогу тебе отслеживать продолжительность сна "
        "и узнавать больше о его влиянии на здоровье.\n\n"
        "Выбери нужное действие в меню ниже.",
        parse_mode="HTML",
        reply_markup=keyboard
    )


# Начало сна
@dp.message(F.text == BTN_SLEEP)
async def sleep(message: Message):
    data = load_data()
    user_id = str(message.from_user.id)

    user = data.get(user_id, {})

    if user.get("sleep_time"):
        await message.answer(
            "😴 Запись сна уже начата!\n"
            "Используй кнопку «☀️ Проснулся»."
        )
        return

    data[user_id] = {
        "sleep_time": datetime.now().astimezone().isoformat()
    }

    save_data(data)

    await message.answer(
        "😴 <b>Спокойной ночи!</b>\n\n"
        "Я запомнил время начала сна.\n"
        "Когда проснёшься, нажми кнопку «☀️ Проснулся».",
        parse_mode="HTML"
    )


# Завершение сна
@dp.message(F.text == BTN_WAKE)
async def wake(message: Message):
    data = load_data()
    user_id = str(message.from_user.id)

    user = data.get(user_id)

    if not user or not user.get("sleep_time"):
        await message.answer(
            "🤔 Активная запись сна не найдена.\n\n"
            "Сначала нажми «😴 Начать сон»."
        )
        return

    start = datetime.fromisoformat(user["sleep_time"])
    end = datetime.now().astimezone()

    if start.tzinfo is None:
        start = start.astimezone()

    total_seconds = int((end - start).total_seconds())

    if total_seconds < 0:
        await message.answer(
            "⚠️ Некорректное время начала сна. "
            "Проверь системные часы."
        )
        return

    hours, remainder = divmod(total_seconds, 3600)
    minutes = remainder // 60

    # Завершаем запись
    data[user_id]["sleep_time"] = None
    save_data(data)

    await message.answer(
        "☀️ <b>Доброе утро!</b>\n\n"
        f"😴 <b>Продолжительность сна:</b> "
        f"{hours} ч. {minutes} мин.\n\n"
        "📚 <b>Сравни результат с возрастными нормами:</b>\n\n"
        + get_sleep_norms()
        + "\n\n"
        "💪 Старайся соблюдать режим сна!",
        parse_mode="HTML",
        reply_markup=keyboard
    )


# Проверка статуса
@dp.message(F.text == BTN_STATUS)
async def status(message: Message):
    data = load_data()
    user_id = str(message.from_user.id)

    user = data.get(user_id)

    if not user or not user.get("sleep_time"):
        await message.answer(
            "📊 Сейчас нет активной записи сна.\n\n"
            "Нажми «😴 Начать сон», чтобы начать отслеживание."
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


# Нормы сна
@dp.message(F.text == BTN_NORMS)
async def norms(message: Message):
    await message.answer(
        get_sleep_norms(),
        parse_mode="HTML"
    )


# Последствия недосыпа
@dp.message(F.text == BTN_RISKS)
async def risks(message: Message):
    await message.answer(
        get_sleep_risks(),
        parse_mode="HTML"
    )


# Обработка неизвестных сообщений
@dp.message(F.text)
async def unknown_message(message: Message):
    await message.answer(
        "Выбери действие с помощью кнопок меню 👇",
        reply_markup=keyboard
    )


# Запуск бота
async def main():
    async with bot:
        await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
