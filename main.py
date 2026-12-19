
import asyncio
import json
import os
import re

from pathlib import Path
from datetime import datetime

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton


# ==========================================
# НАСТРОЙКИ
# ==========================================

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()

if not BOT_TOKEN:
    raise ValueError("Не задан BOT_TOKEN")

DATA_FILE = Path(os.getenv("DATA_FILE", "data.json"))

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


# ==========================================
# КНОПКИ
# ==========================================

BTN_SLEEP = "😴 Начать сон"
BTN_WAKE = "☀️ Проснулся"
BTN_STATUS = "📊 Статус сна"
BTN_NORMS = "📚 Нормы сна"
BTN_AGE = "🎂 Указать возраст"
BTN_RISKS = "⚠️ Последствия недосыпа"


# ==========================================
# КЛАВИАТУРА
# ==========================================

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
            KeyboardButton(text=BTN_AGE),
            KeyboardButton(text=BTN_RISKS)
        ]
    ],
    resize_keyboard=True,
    is_persistent=True,
    input_field_placeholder="Выберите действие..."
)


# ==========================================
# ВОЗРАСТНЫЕ КАТЕГОРИИ
# ==========================================

SLEEP_GROUPS = [
    {
        "id": "newborn",
        "min_age": 0,
        "max_age": 4,
        "name": "Новорождённые (0–3 месяца)",
        "norm": "14–17 часов",
        "min_hours": 14,
        "max_hours": 17
    },
    {
        "id": "infant",
        "min_age": 4,
        "max_age": 12,
        "name": "Младенцы (4–11 месяцев)",
        "norm": "12–16 часов",
        "min_hours": 12,
        "max_hours": 16
    },
    {
        "id": "toddler",
        "min_age": 12,
        "max_age": 36,
        "name": "Дети (1–2 года)",
        "norm": "11–14 часов",
        "min_hours": 11,
        "max_hours": 14
    },
    {
        "id": "preschool",
        "min_age": 36,
        "max_age": 72,
        "name": "Дошкольники (3–5 лет)",
        "norm": "10–13 часов",
        "min_hours": 10,
        "max_hours": 13
    },
    {
        "id": "school",
        "min_age": 72,
        "max_age": 156,
        "name": "Школьники (6–12 лет)",
        "norm": "9–12 часов",
        "min_hours": 9,
        "max_hours": 12
    },
    {
        "id": "teen",
        "min_age": 156,
        "max_age": 216,
        "name": "Подростки (13–17 лет)",
        "norm": "8–10 часов",
        "min_hours": 8,
        "max_hours": 10
    },
    {
        "id": "adult",
        "min_age": 216,
        "max_age": 732,
        "name": "Взрослые (18–60 лет)",
        "norm": "7 часов и более",
        "min_hours": 7,
        "max_hours": None
    },
    {
        "id": "older_adult",
        "min_age": 732,
        "max_age": 780,
        "name": "Взрослые (61–64 года)",
        "norm": "7–9 часов",
        "min_hours": 7,
        "max_hours": 9
    },
    {
        "id": "senior",
        "min_age": 780,
        "max_age": None,
        "name": "Пожилые (65+ лет)",
        "norm": "7–8 часов",
        "min_hours": 7,
        "max_hours": 8
    }
]


# ==========================================
# РАБОТА С ДАННЫМИ
# ==========================================

def load_data():
    if not DATA_FILE.exists():
        return {}

    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

        return data if isinstance(data, dict) else {}

    except (json.JSONDecodeError, OSError):
        raise RuntimeError("Не удалось прочитать data.json")


def save_data(data):
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)

    temp_file = DATA_FILE.with_suffix(".tmp")

    with open(temp_file, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)

    os.replace(temp_file, DATA_FILE)


# ==========================================
# ОБРАБОТКА ВОЗРАСТА
# ==========================================

def parse_age(text):
    text = text.lower().strip().replace("ё", "е")

    # Возраст в месяцах (до одного года)
    months_match = re.fullmatch(
        r"(\d{1,2})\s*(?:мес(?:яц(?:а|ев)?)?\.?)",
        text
    )

    if months_match:
        months = int(months_match.group(1))

        if 0 <= months <= 11:
            return months

        return None

    # Возраст в полных годах
    years_match = re.fullmatch(
        r"(\d{1,3})\s*(?:лет|года|год|г)?",
        text
    )

    if years_match:
        years = int(years_match.group(1))

        if 1 <= years <= 120:
            return years * 12

    return None


def get_age_text(age_months):
    if age_months < 12:
        value = age_months

        if value % 10 == 1 and value % 100 != 11:
            word = "месяц"
        elif value % 10 in (2, 3, 4) and value % 100 not in (12, 13, 14):
            word = "месяца"
        else:
            word = "месяцев"

        return f"{value} {word}"

    years = age_months // 12

    if years % 10 == 1 and years % 100 != 11:
        word = "год"
    elif years % 10 in (2, 3, 4) and years % 100 not in (12, 13, 14):
        word = "года"
    else:
        word = "лет"

    return f"{years} {word}"


def get_sleep_group(age_months):
    if age_months is None:
        return None

    for group in SLEEP_GROUPS:
        if (
            age_months >= group["min_age"]
            and (
                group["max_age"] is None
                or age_months < group["max_age"]
            )
        ):
            return group

    return None


# ==========================================
# ОЦЕНКА ПРОДОЛЖИТЕЛЬНОСТИ СНА
# ==========================================

def format_duration(total_minutes):
    hours, minutes = divmod(total_minutes, 60)

    return f"{hours} ч. {minutes} мин."


def evaluate_sleep(total_minutes, group):
    min_minutes = group["min_hours"] * 60
    max_hours = group["max_hours"]

    if total_minutes < min_minutes:
        difference = min_minutes - total_minutes

        return (
            "⚠️ <b>Сон короче рекомендуемой нормы.</b>\n"
            f"Недостаёт: {format_duration(difference)}.\n\n"
            "Одна короткая ночь не означает "
            "серьёзных последствий, но старайся "
            "регулярно высыпаться."
        )

    if max_hours is None:
        return (
            "✅ <b>Продолжительность сна соответствует "
            "минимальной рекомендации!</b>\n\n"
            "Для твоей возрастной группы рекомендуется "
            "спать не менее 7 часов."
        )

    max_minutes = max_hours * 60

    if total_minutes <= max_minutes:
        return (
            "✅ <b>Продолжительность сна находится "
            "в рекомендуемом диапазоне!</b>\n\n"
            "Продолжай соблюдать режим сна."
        )

    return (
        "ℹ️ <b>Продолжительность сна выше "
        "типичного рекомендуемого диапазона.</b>\n\n"
        "Это не обязательно означает проблему. "
        "Учитывай своё самочувствие, качество сна "
        "и индивидуальные особенности организма."
    )


# ==========================================
# НОРМЫ СНА И СОВЕТЫ
# ==========================================

def get_sleep_norms(age_months=None):
    group = get_sleep_group(age_months)

    result = "📚 <b>Рекомендуемые нормы сна</b>\n\n"

    for item in SLEEP_GROUPS:
        if group and item["id"] == group["id"]:
            marker = "👉"
        else:
            marker = "▫️"

        result += (
            f"{marker} <b>{item['name']}</b>\n"
            f"   {item['norm']}\n\n"
        )

    if group:
        result += (
            "🎯 <b>Твоя возрастная категория:</b>\n"
            f"{group['name']}\n"
            f"🌙 Твоя норма: {group['norm']}\n\n"
        )
    else:
        result += (
            "🎂 Укажи свой возраст с помощью кнопки "
            "«🎂 Указать возраст», чтобы я определил "
            "твою возрастную категорию.\n\n"
        )

    result += (
        "💡 Для младенцев и детей младшего возраста "
        "рекомендации учитывают дневной сон.\n\n"

        "🌙 <b>Советы для улучшения сна</b>\n\n"

        "1️⃣ <b>Соблюдай режим</b>\n"
        "Ложись спать и просыпайся примерно в одно "
        "и то же время каждый день.\n\n"

        "2️⃣ <b>Подготовь спальню</b>\n"
        "Сделай комнату тихой, тёмной и прохладной.\n\n"

        "3️⃣ <b>Ограничь использование гаджетов</b>\n"
        "Отложи телефон и компьютер минимум за "
        "30 минут до сна.\n\n"

        "4️⃣ <b>Следи за питанием</b>\n"
        "Избегай кофеина во второй половине дня, "
        "обильной еды и алкоголя перед сном.\n\n"

        "5️⃣ <b>Будь физически активен</b>\n"
        "Регулярно занимайся физической активностью "
        "и гуляй на свежем воздухе.\n\n"

        "6️⃣ <b>Создай вечерний ритуал</b>\n"
        "Попробуй почитать книгу, принять тёплый душ "
        "или выполнить дыхательные упражнения.\n\n"

        "7️⃣ <b>Избегай переутомления</b>\n"
        "Выделяй достаточно времени для отдыха.\n\n"

        "❤️ Качественный сон зависит не только от "
        "продолжительности, но и от регулярности "
        "и условий отдыха."
    )

    return result


# ==========================================
# ПОСЛЕДСТВИЯ НЕДОСЫПА
# ==========================================

def get_sleep_risks():
    return (
        "⚠️ <b>Последствия регулярного недосыпа</b>\n\n"

        "🧠 <b>Мозговая деятельность</b>\n"
        "Ухудшение памяти, концентрации и способности "
        "принимать решения.\n\n"

        "😟 <b>Эмоциональное состояние</b>\n"
        "Раздражительность, перепады настроения "
        "и повышенный риск депрессивных состояний.\n\n"

        "❤️ <b>Сердечно-сосудистая система</b>\n"
        "Повышение риска гипертонии и заболеваний сердца.\n\n"

        "⚖️ <b>Обмен веществ</b>\n"
        "Повышение риска ожирения и сахарного диабета.\n\n"

        "🛡 <b>Иммунитет</b>\n"
        "Ухудшение способности организма противостоять инфекциям.\n\n"

        "🚗 <b>Безопасность</b>\n"
        "Замедление реакции, ошибки и повышенный риск "
        "несчастных случаев.\n\n"

        "💡 Хронический недостаток сна может негативно "
        "влиять на физическое и психическое здоровье."
    )


# ==========================================
# /START
# ==========================================

@dp.message(Command("start"))
async def start(message: Message):
    data = load_data()
    user_id = str(message.from_user.id)

    user = data.get(user_id, {})
    age_months = user.get("age_months")

    text = (
        "🌙 <b>Добро пожаловать в SleepTracker!</b>\n\n"
        "Я помогу отслеживать продолжительность сна "
        "и узнавать больше о здоровом отдыхе.\n\n"
    )

    if age_months is None:
        text += (
            "🎂 Для персональных рекомендаций "
            "укажи свой возраст.\n\n"
        )
    else:
        group = get_sleep_group(age_months)

        text += (
            f"👤 Твой возраст: {get_age_text(age_months)}\n"
            f"🎯 Категория: {group['name']}\n"
            f"🌙 Норма: {group['norm']}\n\n"
        )

    text += "Выбери нужное действие в меню ниже 👇"

    await message.answer(
        text,
        parse_mode="HTML",
        reply_markup=keyboard
    )


# ==========================================
# ВВОД И ИЗМЕНЕНИЕ ВОЗРАСТА
# ==========================================

@dp.message(F.text == BTN_AGE)
async def set_age(message: Message):
    data = load_data()
    user_id = str(message.from_user.id)

    user = data.setdefault(user_id, {})
    user["awaiting_age"] = True

    save_data(data)

    await message.answer(
        "🎂 <b>Укажи свой возраст</b>\n\n"
        "Отправь его обычным сообщением.\n\n"
        "Примеры:\n"
        "• 20\n"
        "• 16 лет\n"
        "• 8 месяцев\n\n"
        "Возраст можно изменить в любой момент.",
        parse_mode="HTML"
    )


# ==========================================
# НАЧАЛО СНА
# ==========================================

@dp.message(F.text == BTN_SLEEP)
async def sleep(message: Message):
    data = load_data()
    user_id = str(message.from_user.id)

    user = data.setdefault(user_id, {})

    if user.get("sleep_time"):
        await message.answer(
            "😴 Запись сна уже начата!\n"
            "Используй кнопку «☀️ Проснулся»."
        )
        return

    user["sleep_time"] = datetime.now().astimezone().isoformat()

    save_data(data)

    await message.answer(
        "😴 <b>Спокойной ночи!</b>\n\n"
        "Я запомнил время начала сна.\n"
        "Когда проснёшься, нажми «☀️ Проснулся».",
        parse_mode="HTML"
    )


# ==========================================
# ЗАВЕРШЕНИЕ СНА
# ==========================================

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
            "⚠️ Некорректное время начала сна."
        )
        return

    total_minutes = total_seconds // 60

    hours, remainder = divmod(total_seconds, 3600)
    minutes = remainder // 60

    # Завершаем запись
    user["sleep_time"] = None
    save_data(data)

    text = (
        "☀️ <b>Доброе утро!</b>\n\n"
        f"😴 <b>Продолжительность сна:</b> "
        f"{hours} ч. {minutes} мин.\n\n"
    )

    age_months = user.get("age_months")

    if age_months is not None:
        group = get_sleep_group(age_months)

        text += (
            f"🎂 <b>Твой возраст:</b> {get_age_text(age_months)}\n"
            f"🎯 <b>Возрастная категория:</b> {group['name']}\n"
            f"🌙 <b>Рекомендуемый сон:</b> {group['norm']}\n\n"
        )

        text += evaluate_sleep(total_minutes, group)

        if age_months < 72:
            text += (
                "\n\n💡 Для детей младшего возраста "
                "рекомендация учитывает дневной сон. "
                "Бот пока фиксирует только один период сна."
            )

    else:
        text += (
            "🎂 Я пока не знаю твой возраст.\n"
            "Нажми «🎂 Указать возраст», чтобы "
            "получить персональную оценку сна."
        )

    await message.answer(
        text,
        parse_mode="HTML",
        reply_markup=keyboard
    )


# ==========================================
# ТЕКУЩИЙ СТАТУС СНА
# ==========================================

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

    text = (
        "📊 <b>Текущая запись сна</b>\n\n"
        f"🕒 Начало: {start.strftime('%H:%M %d.%m.%Y')}\n"
        f"😴 Прошло: {hours} ч. {minutes} мин.\n"
    )

    age_months = user.get("age_months")

    if age_months is not None:
        group = get_sleep_group(age_months)

        text += (
            f"\n🎯 Категория: {group['name']}\n"
            f"🌙 Рекомендуемая норма: {group['norm']}"
        )

    await message.answer(
        text,
        parse_mode="HTML"
    )


# ==========================================
# НОРМЫ СНА
# ==========================================

@dp.message(F.text == BTN_NORMS)
async def norms(message: Message):
    data = load_data()
    user_id = str(message.from_user.id)

    user = data.get(user_id, {})
    age_months = user.get("age_months")

    await message.answer(
        get_sleep_norms(age_months),
        parse_mode="HTML"
    )


# ==========================================
# ПОСЛЕДСТВИЯ НЕДОСЫПА
# ==========================================

@dp.message(F.text == BTN_RISKS)
async def risks(message: Message):
    await message.answer(
        get_sleep_risks(),
        parse_mode="HTML"
    )


# ==========================================
# ОБРАБОТКА ВВОДА ВОЗРАСТА
# ==========================================

@dp.message(F.text)
async def handle_text(message: Message):
    data = load_data()
    user_id = str(message.from_user.id)

    user = data.get(user_id, {})

    # Проверяем, ожидает ли бот ввод возраста
    if user.get("awaiting_age"):

        age_months = parse_age(message.text)

        if age_months is None:
            await message.answer(
                "⚠️ Не удалось распознать возраст.\n\n"
                "Введи полное количество лет или месяцев.\n\n"
                "Примеры:\n"
                "• 20\n"
                "• 16 лет\n"
                "• 8 месяцев\n\n"
                "Для возраста до одного года указывай месяцы."
            )
            return

        # Сохраняем возраст
        user["age_months"] = age_months
        user["awaiting_age"] = False

        save_data(data)

        group = get_sleep_group(age_months)

        await message.answer(
            "✅ <b>Возраст успешно сохранён!</b>\n\n"
            f"👤 Возраст: {get_age_text(age_months)}\n"
            f"🎯 Возрастная категория: {group['name']}\n"
            f"🌙 Рекомендуемая норма: {group['norm']}\n\n"
            "Теперь я буду автоматически сравнивать "
            "продолжительность сна с рекомендациями "
            "для твоей возрастной группы.",
            parse_mode="HTML",
            reply_markup=keyboard
        )

        return

    # Неизвестный текст
    await message.answer(
        "Выбери действие с помощью кнопок меню 👇",
        reply_markup=keyboard
    )


# ==========================================
# ЗАПУСК
# ==========================================

async def main():
    async with bot:
        await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
