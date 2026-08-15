import os
import asyncio

import httpx
from dotenv import load_dotenv

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    Message,
    CallbackQuery,
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)


# =========================================================
# НАСТРОЙКИ
# =========================================================

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

# Главный администратор
ADMIN_TELEGRAM_ID = 8761042097

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN не найден в .env")


bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


# =========================================================
# СОСТОЯНИЯ ЗАПИСИ
# =========================================================
class AppointmentState(StatesGroup):
    waiting_name = State()
    waiting_phone = State()
    waiting_comment = State()


class BroadcastState(StatesGroup):
    waiting_message = State()
class AppointmentState(StatesGroup):
    waiting_name = State()
    waiting_phone = State()
    waiting_comment = State()

    


# =========================================================
# КЛАВИАТУРЫ
# =========================================================

main_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="📝 Записаться на консультацию")
        ],
        [
            KeyboardButton(text="📅 Мои записи"),
            KeyboardButton(text="👨‍⚕️ О враче"),
        ],
        [
            KeyboardButton(text="⭐ Отзывы"),
            KeyboardButton(text="🤝 Для сотрудничества"),
        ],
    ],
    resize_keyboard=True,
)


admin_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="📋 Заявки"),
        ],
        [
            KeyboardButton(text="👑 Администраторы"),
        ],
        [
            KeyboardButton(text="📢 Рассылка"),
        ],
    ],
    resize_keyboard=True,
)


# =========================================================
# ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ API
# =========================================================

async def get_user(telegram_id: int):
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{API_URL}/users/",
            timeout=10,
        )

        response.raise_for_status()

        users = response.json()

        for user in users:
            if user.get("telegram_id") == telegram_id:
                return user

    return None


async def create_user(
    telegram_id: int,
    name: str,
    phone: str = "",
):
    role = (
        "ADMIN"
        if telegram_id == ADMIN_TELEGRAM_ID
        else "CLIENT"
    )

    data = {
        "telegram_id": telegram_id,
        "name": name,
        "phone": phone,
        "role": role,
    }

    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{API_URL}/users/",
            json=data,
            timeout=10,
        )

        # Пользователь уже существует
        if response.status_code == 409:
            return await get_user(telegram_id)

        response.raise_for_status()

        return response.json()


async def api_get(path: str):
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{API_URL}{path}",
            timeout=10,
        )

        response.raise_for_status()

        return response.json()


async def api_patch(path: str, data: dict):
    async with httpx.AsyncClient() as client:
        response = await client.patch(
            f"{API_URL}{path}",
            json=data,
            timeout=10,
        )

        response.raise_for_status()

        return response.json()


async def is_admin_user(telegram_id: int) -> bool:
    if telegram_id == ADMIN_TELEGRAM_ID:
        return True

    try:
        user = await get_user(telegram_id)

        if user and user.get("role") == "ADMIN":
            return True

    except Exception as error:
        print("ADMIN CHECK ERROR:", error)

    return False

async def is_admin(message: Message) -> bool:
    return await is_admin_user(message.from_user.id)


# =========================================================
# /MYID
# =========================================================

@dp.message(F.text == "/myid")
async def my_id(message: Message):
    await message.answer(
        f"Твой Telegram ID: `{message.from_user.id}`",
        parse_mode="Markdown",
    )


# =========================================================
# START
# =========================================================

@dp.message(CommandStart())
async def start_handler(message: Message):
    telegram_id = message.from_user.id
    name = message.from_user.full_name

    try:
        user = await get_user(telegram_id)

        admin = await is_admin_user(telegram_id)
        keyboard = admin_keyboard if admin else main_keyboard

        if user is None:
            await create_user(
                telegram_id=telegram_id,
                name=name,
            )

            await message.answer(
                f"Здравствуйте, {name}! 👋\n\n"
                "Добро пожаловать!\n\n"
                "Я бот для записи на консультацию.\n\n"
                "Ваш профиль создан.",
                reply_markup=keyboard,
            )

        else:
            await message.answer(
                f"С возвращением, {name}! 👋\n\n"
                "Выберите нужное действие:",
                reply_markup=keyboard,
            )

    except Exception as error:
        print("START ERROR:", error)

        await message.answer(
            "⚠️ Не удалось подключиться к серверу.\n\n"
            "Проверьте, запущен ли API."
        )


# =========================================================
# ГЛАВНОЕ МЕНЮ
# =========================================================

@dp.message(F.text == "⬅️ Главное меню")
async def main_menu(message: Message):
    await message.answer(
        "Главное меню:",
        reply_markup=(
            admin_keyboard
            if await is_admin(message)
            else main_keyboard
        ),
    )


# =========================================================
# СОТРУДНИЧЕСТВО
# =========================================================

@dp.message(F.text == "🤝 Для сотрудничества")
async def cooperation_handler(message: Message):
    await message.answer(
        "🤝 Для сотрудничества\n\n"
        "По вопросам сотрудничества обращайтесь:\n\n"
        "👤 @yuliannam17",
        reply_markup=main_keyboard,
    )


# =========================================================
# АДМИН-ПАНЕЛЬ
# =========================================================

@dp.message(F.text == "/admin")
async def admin_panel(message: Message):
    if not await is_admin(message):
        await message.answer(
            "⛔ У вас нет доступа."
        )
        return

    await message.answer(
        "🔐 Админ-панель\n\n"
        "Выберите действие:",
        reply_markup=admin_keyboard,
    )


# =========================================================
# АДМИН — ЗАЯВКИ
# =========================================================

@dp.message(F.text == "📢 Рассылка")
async def broadcast_start(
    message: Message,
    state: FSMContext,
):
    if not await is_admin(message):
        await message.answer("⛔ У вас нет доступа.")
        return

    await state.set_state(
        BroadcastState.waiting_message
    )

    await message.answer(
        "📢 Рассылка\n\n"
        "Напишите сообщение, которое будет "
        "отправлено всем клиентам.\n\n"
        "Для отмены напишите «отмена»."
    )


@dp.message(BroadcastState.waiting_message)
async def broadcast_send(
    message: Message,
    state: FSMContext,
):
    if not message.text:
        await message.answer(
            "Пожалуйста, отправьте текстовое "
            "сообщение."
        )
        return

    if message.text.strip().lower() == "отмена":
        await state.clear()
        await message.answer(
            "❌ Рассылка отменена.",
            reply_markup=admin_keyboard,
        )
        return

    text_to_send = message.text

    await state.clear()

    try:
        users = await api_get("/users/")

    except Exception as error:
        print(
            "BROADCAST GET USERS ERROR:",
            error,
        )

        await message.answer(
            "⚠️ Не удалось получить список "
            "клиентов.",
            reply_markup=admin_keyboard,
        )
        return

    clients = [
        user
        for user in users
        if user.get("role") == "CLIENT"
    ]

    sent_count = 0
    failed_count = 0

    for client in clients:
        telegram_id = client.get("telegram_id")

        if not telegram_id:
            continue

        try:
            await bot.send_message(
                chat_id=int(telegram_id),
                text=text_to_send,
            )
            sent_count += 1

        except Exception as error:
            print(
                "BROADCAST SEND ERROR:",
                telegram_id,
                error,
            )
            failed_count += 1

    await message.answer(
        f"✅ Рассылка завершена!\n\n"
        f"Отправлено: {sent_count}\n"
        f"Не удалось отправить: {failed_count}",
        reply_markup=admin_keyboard,
    )
    
@dp.message(F.text == "📋 Заявки")
async def admin_appointments(message: Message):
    if not await is_admin(message):
        await message.answer(
            "⛔ У вас нет доступа."
        )
        return

    try:
        appointments = await api_get(
            "/appointments/"
        )

        # Показываем только активные заявки
        active_appointments = [
            appointment
            for appointment in appointments
            if appointment.get("status")
            in ["pending", "confirmed"]
        ]

        if not active_appointments:
            await message.answer(
                "📋 Заявки\n\n"
                "Активных заявок нет.",
                reply_markup=admin_keyboard,
            )
            return

        for appointment in active_appointments:

            user = appointment.get("user") or {}

            status = appointment.get(
                "status",
                "pending",
            )

            if status == "pending":
                status_text = "⏳ Ожидает подтверждения"

            elif status == "confirmed":
                status_text = "✅ Подтверждена"

            else:
                status_text = status

            appointment_id = appointment.get("id")

            telegram_id = user.get(
                "telegram_id"
            )

            text = (
                f"📋 Заявка #{appointment_id}\n\n"
                f"👤 Имя: "
                f"{user.get('name', 'Неизвестно')}\n"
                f"📱 Телефон: "
                f"{user.get('phone') or '—'}\n"
                f"🆔 Telegram: "
                f"{telegram_id or '—'}\n"
                f"📅 Дата: "
                f"{appointment.get('date', '—')}\n"
                f"💬 Комментарий: "
                f"{appointment.get('comment') or 'нет'}\n\n"
                f"Статус: {status_text}"
            )

            buttons = []

            #            # Кнопки для ожидающей заявки
            if status == "pending":
                buttons.append(
                    [
                        InlineKeyboardButton(
                            text="✅ Подтвердить",
                            callback_data=(
                                f"admin_confirm:"
                                f"{appointment_id}"
                            ),
                        ),
                        InlineKeyboardButton(
                            text="❌ Отклонить",
                            callback_data=(
                                f"admin_reject:"
                                f"{appointment_id}"
                            ),
                        ),
                    ]
                )

            # Кнопка связи с клиентом
            if telegram_id:
                buttons.append(
                    [
                        InlineKeyboardButton(
                            text="💬 Написать клиенту",
                            url=(
                                f"tg://user?id="
                                f"{telegram_id}"
                            ),
                        )
                    ]
                )

            # Кнопка отмены записи администратором
            if status in ["pending", "confirmed"]:
                buttons.append(
                    [
                        InlineKeyboardButton(
                            text="🚫 Отменить запись",
                            callback_data=(
                                f"admin_cancel:"
                                f"{appointment_id}"
                            ),
                        )
                    ]
                )

            reply_markup = None

            if buttons:
                reply_markup = InlineKeyboardMarkup(
                    inline_keyboard=buttons
                )

            await message.answer(
                text,
                reply_markup=reply_markup,
            )

        

    except Exception as error:
        print(
            "ADMIN APPOINTMENTS ERROR:",
            error,
        )

        await message.answer(
            "⚠️ Не удалось получить заявки.\n\n"
            "Проверьте, что API запущен.",
            reply_markup=admin_keyboard,
        )


# =========================================================
# АДМИН — АДМИНИСТРАТОРЫ
# =========================================================

@dp.message(F.text == "👑 Администраторы")
async def administrators_menu(message: Message):
    if not await is_admin(message):
        await message.answer("⛔ У вас нет доступа.")
        return

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="➕ Добавить администратора",
                    callback_data="admin_add",
                )
            ],
            [
                InlineKeyboardButton(
                    text="👑 Список администраторов",
                    callback_data="admin_list",
                )
            ],
        ]
    )

    await message.answer(
        "👑 Администраторы\n\n"
        "Здесь можно управлять доступом "
        "к административной панели.",
        reply_markup=keyboard,
    )

# =========================================================
# НАЧАЛО ЗАПИСИ
# =========================================================

@dp.message(
    F.text == "📝 Записаться на консультацию"
)
async def appointment_start(
    message: Message,
    state: FSMContext,
):
    try:
        appointments = await api_get(
            f"/appointments/user/{message.from_user.id}"
        )

        active_appointments = [
            appointment
            for appointment in appointments
            if appointment.get("status") in ["pending", "confirmed"]
        ]

        if active_appointments:
            appointment = active_appointments[0]
            status = appointment.get("status")

            if status == "pending":
                await message.answer(
                    "⏳ У вас уже есть заявка на консультацию.\n\n"
                    "Она ожидает решения администратора.\n\n"
                    "Пожалуйста, дождитесь решения."
                )
                return

            if status == "confirmed":
                await message.answer(
                    "✅ Ваша заявка уже подтверждена.\n\n"
                    "Дата и время консультации согласовываются с администратором в чате.\n\n"
                    "Если необходимо что-то изменить, свяжитесь с администратором."
                )
                return

    except Exception as error:
        print("CHECK APPOINTMENTS ERROR:", error)

    await state.clear()
    await state.set_state(AppointmentState.waiting_name)

    await message.answer(
        "📝 Запись на консультацию\n\n"
        "Напишите ваше имя:"
    )


# =========================================================
# ИМЯ
# =========================================================

@dp.message(AppointmentState.waiting_name)
async def appointment_name(
    message: Message,
    state: FSMContext,
):
    if not message.text:
        await message.answer("Пожалуйста, напишите ваше имя.")
        return

    name = message.text.strip()
    if len(name) < 2:
        await message.answer("Пожалуйста, введите корректное имя.")
        return

    await state.update_data(name=name)
    await state.set_state(AppointmentState.waiting_phone)

    phone_keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📱 Отправить мой номер", request_contact=True)],
            [KeyboardButton(text="⬅️ Отмена")],
        ],
        resize_keyboard=True,
    )

    await message.answer(
        "Отлично! 👍\n\n"
        "Теперь отправьте номер телефона.",
        reply_markup=phone_keyboard,
    )


# =========================================================
# ТЕЛЕФОН
# =========================================================

@dp.message(AppointmentState.waiting_phone)
async def appointment_phone(
    message: Message,
    state: FSMContext,
):
    if message.text == "⬅️ Отмена":
        await state.clear()
        await message.answer("❌ Запись отменена.", reply_markup=main_keyboard)
        return

    phone = None
    if message.contact:
        phone = message.contact.phone_number
    elif message.text:
        phone = message.text.strip()

    if not phone:
        await message.answer("Пожалуйста, отправьте номер телефона.")
        return

    await state.update_data(phone=phone)
    await state.set_state(AppointmentState.waiting_comment)

    await message.answer(
        "💬 Если хотите, оставьте дополнительный комментарий для специалиста.\n\n"
        "Если комментария нет, напишите «нет»."
    )


# =========================================================
# КОММЕНТАРИЙ
# =========================================================

@dp.message(AppointmentState.waiting_comment)
async def appointment_comment(
    message: Message,
    state: FSMContext,
):
    if not message.text:
        await message.answer("Напишите комментарий или «нет».")
        return

    comment = message.text.strip()
    if comment.lower() == "нет":
        comment = ""

    await state.update_data(comment=comment)
    data = await state.get_data()

    name = data.get("name", "")
    phone = data.get("phone", "")

    confirm_keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Отправить заявку",
                    callback_data="confirm_appointment",
                )
            ],
            [
                InlineKeyboardButton(
                    text="❌ Отменить",
                    callback_data="cancel_appointment",
                )
            ],
        ]
    )

    await message.answer(
        "📋 Проверьте данные:\n\n"
        f"👤 Имя: {name}\n"
        f"📱 Телефон: {phone}\n"
        f"💬 Комментарий: {comment or 'нет'}\n\n"
        "❗ Заявка ещё НЕ отправлена.\n"
        "В ближайшее время с вами свяжется администратор, чтобы согласовать дату и время консультации.",
        reply_markup=confirm_keyboard,
    )


# =========================================================
# ОТМЕНА СОЗДАНИЯ ЗАЯВКИ
# =========================================================

@dp.callback_query(F.data == "cancel_appointment")
async def cancel_appointment(
    callback: CallbackQuery,
    state: FSMContext,
):
    await state.clear()
    await callback.message.edit_text("❌ Заявка отменена.")
    await callback.message.answer(
        "Выберите нужное действие:",
        reply_markup=main_keyboard,
    )
    await callback.answer()


# =========================================================
# ПОДТВЕРЖДЕНИЕ ОТПРАВКИ ЗАЯВКИ
# =========================================================

@dp.callback_query(F.data == "confirm_appointment")
async def confirm_appointment(
    callback: CallbackQuery,
    state: FSMContext,
):
    data = await state.get_data()
    if not data:
        await callback.answer("Данные заявки не найдены.", show_alert=True)
        return

    telegram_id = callback.from_user.id
    name = data.get("name", "")
    phone = data.get("phone", "")
    comment = data.get("comment", "")

    await callback.message.edit_text("⏳ Отправляем заявку...")

    payload = {
        "telegram_id": telegram_id,
        "comment": comment or None,
    }

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{API_URL}/appointments/",
                json=payload,
                timeout=10,
            )
            response.raise_for_status()
            appointment = response.json()
            appointment_id = appointment.get("id")
    except Exception as error:
        print("APPOINTMENT API ERROR:", error)
        await callback.message.answer(
            "⚠️ Не удалось отправить заявку на сервер.\n\n"
            "Проверьте, что API запущен.",
            reply_markup=main_keyboard,
        )
        await state.clear()
        await callback.answer()
        return

    await callback.message.answer(
        "✅ Заявка отправлена!\n\n"
        f"👤 {name}\n"
        f"📱 {phone}\n"
        f"💬 {comment or 'Комментарий не указан'}\n\n"
        "В ближайшее время с вами свяжется администратор, чтобы согласовать дату и время консультации.",
        reply_markup=main_keyboard,
    )

    admin_request_keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Подтвердить",
                    callback_data=f"admin_confirm:{appointment_id}",
                ),
                InlineKeyboardButton(
                    text="❌ Отклонить",
                    callback_data=f"admin_reject:{appointment_id}",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="💬 Написать клиенту",
                    url=f"tg://user?id={telegram_id}",
                )
            ],
        ]
    )

    admin_text = (
        "🔔 НОВАЯ ЗАЯВКА\n\n"
        f"📋 Заявка #{appointment_id or '—'}\n"
        f"👤 Имя: {name}\n"
        f"📱 Телефон: {phone}\n"
        f"🆔 Telegram ID: {telegram_id}\n"
        f"💬 Комментарий: {comment or 'нет'}\n\n"
        "⏳ Ожидает решения администратора."
    )

    try:
        await bot.send_message(
            chat_id=ADMIN_TELEGRAM_ID,
            text=admin_text,
            reply_markup=admin_request_keyboard,
        )
    except Exception as error:
        print("ADMIN MESSAGE ERROR:", error)

    await state.clear()
    await callback.answer("Заявка отправлена!")


# =========================================================
# АДМИН — ПОДТВЕРЖДЕНИЕ
# =========================================================

@dp.callback_query(
    F.data.startswith("admin_confirm:")
)
async def admin_confirm(
    callback: CallbackQuery,
):
    if not await is_admin_user(callback.from_user.id):
        await callback.answer(
            "У вас нет прав администратора.",
            show_alert=True,
        )
        return

    try:
        appointment_id = int(
            callback.data.split(":")[1]
        )

    except (ValueError, IndexError):
        await callback.answer(
            "Некорректный ID заявки.",
            show_alert=True,
        )
        return

    try:
        appointment = await api_patch(
            f"/appointments/"
            f"{appointment_id}/status",
            {
                "status": "confirmed"
            },
        )

        telegram_id = appointment.get(
            "telegram_id"
        )

        if not telegram_id:
            raise RuntimeError(
                "Telegram ID клиента не найден"
            )

        # Сообщение клиенту
        await bot.send_message(
            chat_id=int(telegram_id),
            text=(
                "✅ Ваша запись подтверждена!\n\n"
                "Администратор подтвердил вашу "
                "запись на консультацию.\n\n"
                "Пожалуйста, ожидайте, в ближайшее "
                "время с вами свяжется администратор.\n\n"
                "Спасибо за обращение! ❤️"
            ),
            reply_markup=main_keyboard,
        )

        # Обновляем сообщение админа
        await callback.message.edit_text(
            f"{callback.message.text}\n\n"
            "━━━━━━━━━━━━━━\n"
            "✅ ЗАПИСЬ ПОДТВЕРЖДЕНА"
        )

        await callback.answer(
            "Запись подтверждена."
        )

    except Exception as error:

        print(
            "ADMIN CONFIRM ERROR:",
            error,
        )

        await callback.answer(
            "Не удалось подтвердить запись.",
            show_alert=True,
        )


# =========================================================
# АДМИН — ОТКЛОНЕНИЕ
# =========================================================

@dp.callback_query(
    F.data.startswith("admin_reject:")
)
async def admin_reject(
    callback: CallbackQuery,
):
    if not await is_admin_user(callback.from_user.id):
        await callback.answer(
            "У вас нет прав администратора.",
            show_alert=True,
        )
        return

    try:
        appointment_id = int(
            callback.data.split(":")[1]
        )

    except (ValueError, IndexError):
        await callback.answer(
            "Некорректный ID заявки.",
            show_alert=True,
        )
        return

    try:
        appointment = await api_patch(
            f"/appointments/"
            f"{appointment_id}/status",
            {
                "status": "rejected"
            },
        )

        telegram_id = appointment.get(
            "telegram_id"
        )

        if not telegram_id:
            raise RuntimeError(
                "Telegram ID клиента не найден"
            )

        # Сообщение клиенту
        await bot.send_message(
            chat_id=int(telegram_id),
            text=(
                "❌ Заявка не подтверждена.\n\n"
                "К сожалению, выбранные дата "
                "и время сейчас недоступны.\n\n"
                "Пожалуйста, выберите другое "
                "время."
            ),
            reply_markup=main_keyboard,
        )

        # Обновляем сообщение админа
        await callback.message.edit_text(
            f"{callback.message.text}\n\n"
            "━━━━━━━━━━━━━━\n"
            "❌ ЗАЯВКА ОТКЛОНЕНА"
        )

        await callback.answer(
            "Заявка отклонена."
        )

    except Exception as error:

        print(
            "ADMIN REJECT ERROR:",
            error,
        )

        await callback.answer(
            "Не удалось отклонить заявку.",
            show_alert=True,
        )

        # =========================================================
# АДМИН — ОТМЕНА ЗАПИСИ
# =========================================================

@dp.callback_query(
    F.data.startswith("admin_cancel:")
)
async def admin_cancel_appointment(
    callback: CallbackQuery,
):
    if not await is_admin_user(callback.from_user.id):
        await callback.answer(
            "У вас нет прав администратора.",
            show_alert=True,
        )
        return

    try:
        appointment_id = int(
            callback.data.split(":")[1]
        )

        appointment = await api_patch(
            f"/appointments/{appointment_id}/status",
            {
                "status": "cancelled"
            },
        )

        telegram_id = appointment.get(
            "telegram_id"
        )

        # Уведомляем клиента
        if telegram_id:
            await bot.send_message(
                chat_id=int(telegram_id),
                text=(
                    "🚫 Ваша запись отменена.\n\n"
                    f"📋 Заявка #{appointment_id}\n"
                    f"📅 Дата: "
                    f"{appointment.get('date', '—')}\n\n"
                    "Если хотите записаться снова, "
                    "выберите «📝 Записаться на консультацию»."
                ),
                reply_markup=main_keyboard,
            )

        # Обновляем сообщение администратора
        await callback.message.edit_text(
            f"{callback.message.text}\n\n"
            "━━━━━━━━━━━━━━\n"
            "🚫 ЗАПИСЬ ОТМЕНЕНА АДМИНИСТРАТОРОМ"
        )

        await callback.answer(
            "Запись отменена."
        )

    except Exception as error:
        print(
            "ADMIN CANCEL ERROR:",
            error,
        )

        await callback.answer(
            "Не удалось отменить запись.",
            show_alert=True,
        )


        # =========================================================
# МОИ ЗАПИСИ
# =========================================================


    try:
        appointments = await api_get(
            f"/appointments/user/{message.from_user.id}"
        )

        if not appointments:
            await message.answer(
                "📅 У вас пока нет заявок.",
                reply_markup=main_keyboard,
            )
            return

        for appointment in appointments:
            appointment_id = appointment.get("id")
            status = appointment.get("status", "pending")

            status_text = {
                "pending": "⏳ Ожидает подтверждения",
                "confirmed": "✅ Подтверждена",
                "rejected": "❌ Отклонена",
                "cancelled": "🚫 Отменена",
            }.get(
                status,
                status,
            )

            text = (
                f"📋 Заявка #{appointment_id}\n\n"
                f"📅 Дата: {appointment.get('date', '—')}\n"
                f"💬 Комментарий: "
                f"{appointment.get('comment') or 'нет'}\n\n"
                f"Статус: {status_text}"
            )
            

            buttons = []

            # Клиент может отменить активную заявку
            if status in {
                "pending",
                "confirmed",
            }:
                buttons.append([
                    InlineKeyboardButton(
                        text="❌ Отменить запись",
                        callback_data=(
                            f"client_cancel:{appointment_id}"
                        ),
                    )
                ])
                

            keyboard = (
                InlineKeyboardMarkup(
                    inline_keyboard=buttons
                )
                if buttons
                else None
            )

            await message.answer(
                text,
                reply_markup=keyboard,
            )

        await message.answer(
    "Выберите нужное действие:",
    reply_markup=main_keyboard,
)

    except Exception as error:
        print("MY APPOINTMENTS ERROR:", error)

        await message.answer(
            "⚠️ Не удалось получить ваши записи.",
            reply_markup=main_keyboard,
        )


# =========================================================
# КЛИЕНТ — ОТМЕНА ЗАПИСИ
# =========================================================

@dp.callback_query(
    F.data.startswith("client_cancel:")
)
async def client_cancel_appointment(
    callback: CallbackQuery,
):
    try:
        appointment_id = int(
            callback.data.split(":")[1]
        )

        telegram_id = callback.from_user.id

        appointment = await api_patch(
            f"/appointments/{appointment_id}/cancel",
            {
                "telegram_id": telegram_id,
            },
        )

        await callback.message.edit_text(
            f"📋 Запись #{appointment_id}\n\n"
            "🚫 Запись отменена.\n\n"
            "Вы можете выбрать новую дату и время "
            "через кнопку «📝 Записаться на консультацию»."
        )

        # Уведомляем администратора
        await bot.send_message(
            chat_id=ADMIN_TELEGRAM_ID,
            text=(
                "🚫 КЛИЕНТ ОТМЕНИЛ ЗАПИСЬ\n\n"
                f"📋 Заявка #{appointment_id}\n"
                f"🆔 Telegram ID: {telegram_id}\n"
                f"📅 Дата: "
                f"{appointment.get('date', '—')}\n\n"
                "Клиент самостоятельно отменил запись."
            ),
        )

        await callback.answer(
            "Запись отменена."
        )

    except httpx.HTTPStatusError as error:
        print(
            "CLIENT CANCEL API ERROR:",
            error.response.text,
        )

        await callback.answer(
            "Не удалось отменить запись.",
            show_alert=True,
        )

    except Exception as error:
        print(
            "CLIENT CANCEL ERROR:",
            error,
        )

        await callback.answer(
            "Произошла ошибка.",
            show_alert=True,
        )

# =========================================================
# О ВРАЧЕ
# =========================================================

# =========================================================
# МОИ ЗАПИСИ
# =========================================================

@dp.message(F.text == "📅 Мои записи")
async def my_appointments(message: Message):
    try:
        appointments = await api_get(
            f"/appointments/user/{message.from_user.id}"
        )
        
        

        if not appointments:
            appointments = await api_get(
            f"/appointments/user/{message.from_user.id}"
        )

        appointments = appointments[:3]

        if not appointments:
            await message.answer(
                "📅 У вас пока нет заявок.",
                reply_markup=main_keyboard,
            )
            return

        for appointment in appointments:
            appointment_id = appointment.get("id")
            status = appointment.get("status", "pending")

            status_text = {
                "pending": "⏳ Ожидает подтверждения",
                "confirmed": "✅ Подтверждена",
                "rejected": "❌ Отклонена",
                "cancelled": "🚫 Отменена",
            }.get(status, status)

            text = (
                f"📋 Заявка #{appointment_id}\n\n"
                f"📅 Дата: {appointment.get('date', '—')}\n"
                f"💬 Комментарий: "
                f"{appointment.get('comment') or 'нет'}\n\n"
                f"Статус: {status_text}"
            )

            buttons = []

            if status in {"pending", "confirmed"}:
                buttons.append([
                    InlineKeyboardButton(
                        text="❌ Отменить запись",
                        callback_data=f"client_cancel:{appointment_id}",
                    )
                ])

            keyboard = (
                InlineKeyboardMarkup(
                    inline_keyboard=buttons
                )
                if buttons
                else None
            )

            await message.answer(
                text,
                reply_markup=keyboard,
            )

        

    except Exception as error:
        print(
            "MY APPOINTMENTS ERROR:",
            error,
        )

        await message.answer(
            "⚠️ Не удалось получить ваши записи.",
            reply_markup=main_keyboard,
        )

@dp.message(F.text == "👨‍⚕️ О враче")
async def about_doctor(
    message: Message,
):
    await message.answer(
        "👩‍⚕️ Мира — психиатр и психотерапевт\n\n"

        "Мира — врач-психиатр и психотерапевт "
        "с более чем 22-летним опытом "
        "профессиональной деятельности в США.\n\n"

        "🎓 Она получила два высших медицинских "
        "образования в Узбекистане, после чего "
        "продолжила профессиональное развитие "
        "в США.\n\n"

        "🇺🇸 Более 22 лет Мира работала и проходила "
        "повышение квалификации в сфере психиатрии, "
        "психотерапии и профайлинга.\n\n"

        "🎓 За годы работы в Америке она совмещала "
        "практическую деятельность с преподавательской "
        "работой, выступала лектором в американских "
        "университетах и продолжала развиваться "
        "в сфере психотерапии и изучения поведения "
        "человека.\n\n"

        "🌍 Сегодня Мира консультирует пациентов "
        "из Узбекистана и других стран, помогая "
        "разобраться с эмоциональными состояниями, "
        "внутренними конфликтами и психологическими "
        "трудностями.\n\n"

        "🗣 Консультации проводятся на:\n"
        "🇺🇿 узбекском\n"
        "🇷🇺 русском\n"
        "🇬🇧 английском языках.\n\n"

        "💙 Международный опыт, медицинское образование "
        "и многолетняя практика позволяют Мире "
        "находить индивидуальный подход к каждому "
        "пациенту и выстраивать работу на основе "
        "профессионализма, внимания и доверия.",
        reply_markup=main_keyboard,
    )


# =========================================================
# ОТЗЫВЫ
# =========================================================

@dp.message(F.text == "⭐ Отзывы")
async def reviews_handler(
    message: Message,
):
    await message.answer(
        "⭐ Отзывы\n\n"
        "Посмотреть отзывы наших клиентов "
        "можно здесь:\n\n"
        "👉 https://t.me/+nSVLOqmJw8U1ZjEy",
        reply_markup=main_keyboard,
    )
    # =========================================================
# АДМИН — СПИСОК ПОЛЬЗОВАТЕЛЕЙ ДЛЯ НАЗНАЧЕНИЯ
# =========================================================

@dp.callback_query(F.data == "admin_add")
async def admin_add(callback: CallbackQuery):
    if not await is_admin_user(callback.from_user.id):
        await callback.answer(
            "⛔ Только главный администратор может менять права.",
            show_alert=True,
        )
        return

    try:
        users = await api_get("/users/")

        clients = [
            user
            for user in users
            if user.get("role") != "ADMIN"
        ]

        if not clients:
            await callback.message.edit_text(
                "➕ Добавление администратора\n\n"
                "Нет пользователей, которым можно "
                "назначить права администратора."
            )
            await callback.answer()
            return

        buttons = []

        for user in clients:
            user_id = user.get("id")
            name = user.get("name") or "Без имени"
            telegram_id = user.get("telegram_id")

            buttons.append([
                InlineKeyboardButton(
                    text=f"👤 {name} ({telegram_id})",
                    callback_data=f"make_admin:{user_id}",
                )
            ])

        buttons.append([
            InlineKeyboardButton(
                text="⬅️ Назад",
                callback_data="admin_back",
            )
        ])

        await callback.message.edit_text(
            "➕ Добавить администратора\n\n"
            "Выберите пользователя:",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=buttons
            ),
        )

        await callback.answer()

    except Exception as error:
        print("ADMIN ADD ERROR:", error)

        await callback.answer(
            "⚠️ Не удалось получить пользователей.",
            show_alert=True,
        )


# =========================================================
# АДМИН — СПИСОК АДМИНИСТРАТОРОВ
# =========================================================

@dp.callback_query(F.data == "admin_list")
async def admin_list(callback: CallbackQuery):
    if not await is_admin_user(callback.from_user.id):
        await callback.answer(
            "⛔ Только главный администратор может "
            "просматривать администраторов.",
            show_alert=True,
        )
        return

    try:
        users = await api_get("/users/")

        admins = [
            user
            for user in users
            if user.get("role") == "ADMIN"
        ]

        if not admins:
            await callback.message.edit_text(
                "👑 Администраторы\n\n"
                "Администраторов пока нет."
            )
            await callback.answer()
            return

        buttons = []

        text = "👑 Список администраторов\n\n"

        for user in admins:
            user_id = user.get("id")
            name = user.get("name") or "Без имени"
            telegram_id = user.get("telegram_id")

            if telegram_id == ADMIN_TELEGRAM_ID:
                text += (
                    f"👑 {name}\n"
                    f"🆔 {telegram_id}\n"
                    "⭐ Главный администратор\n\n"
                )
            else:
                text += (
                    f"👤 {name}\n"
                    f"🆔 {telegram_id}\n\n"
                )

                buttons.append([
                    InlineKeyboardButton(
                        text=f"❌ Снять права: {name}",
                        callback_data=f"remove_admin:{user_id}",
                    )
                ])

        buttons.append([
            InlineKeyboardButton(
                text="⬅️ Назад",
                callback_data="admin_back",
            )
        ])

        await callback.message.edit_text(
            text,
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=buttons
            ),
        )

        await callback.answer()

    except Exception as error:
        print("ADMIN LIST ERROR:", error)

        await callback.answer(
            "⚠️ Не удалось получить список администраторов.",
            show_alert=True,
        )


# =========================================================
# АДМИН — НАЗАД В МЕНЮ АДМИНИСТРАТОРОВ
# =========================================================

@dp.callback_query(F.data == "admin_back")
async def admin_back(callback: CallbackQuery):
    if not await is_admin_user(callback.from_user.id):
        await callback.answer(
            "⛔ У вас нет прав.",
            show_alert=True,
        )
        return

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="➕ Добавить администратора",
                    callback_data="admin_add",
                )
            ],
            [
                InlineKeyboardButton(
                    text="👑 Список администраторов",
                    callback_data="admin_list",
                )
            ],
        ]
    )

    await callback.message.edit_text(
        "👑 Администраторы\n\n"
        "Здесь можно управлять доступом "
        "к административной панели.",
        reply_markup=keyboard,
    )

    await callback.answer()

# =========================================================
# НАЗНАЧИТЬ АДМИНИСТРАТОРА
# =========================================================

@dp.callback_query(
    F.data.startswith("make_admin:")
)
async def make_admin(
    callback: CallbackQuery,
):
    if not await is_admin_user(callback.from_user.id):
        await callback.answer(
            "⛔ Только главный администратор может менять права.",
            show_alert=True,
        )
        return

    try:
        user_id = int(
            callback.data.split(":")[1]
        )

        user = await api_patch(
            f"/users/{user_id}",
            {
                "role": "ADMIN"
            },
        )

        await callback.message.edit_text(
            "👑 Пользователь назначен администратором.\n\n"
            f"👤 {user.get('name', '—')}"
        )

        telegram_id = user.get("telegram_id")

        if telegram_id:
            await bot.send_message(
                chat_id=int(telegram_id),
                text=(
                    "👑 Вам предоставлены права "
                    "администратора.\n\n"
                    "Теперь вам доступна "
                    "административная панель бота."
                ),
                reply_markup=admin_keyboard,
            )

        await callback.answer(
            "Администратор назначен."
        )

    except Exception as error:
        print("MAKE ADMIN ERROR:", error)

        await callback.answer(
            "⚠️ Не удалось назначить администратора.",
            show_alert=True,
        )

        # =========================================================
# СНЯТЬ ПРАВА АДМИНИСТРАТОРА
# =========================================================

@dp.callback_query(
    F.data.startswith("remove_admin:")
)
async def remove_admin(
    callback: CallbackQuery,
):
    if not await is_admin_user(callback.from_user.id):
        await callback.answer(
            "⛔ Только главный администратор может менять права.",
            show_alert=True,
        )
        return

    try:
        user_id = int(
            callback.data.split(":")[1]
        )

        user = await api_patch(
            f"/users/{user_id}",
            {
                "role": "CLIENT"
            },
        )

        await callback.message.edit_text(
            "👤 Права администратора сняты.\n\n"
            f"Пользователь: {user.get('name', '—')}"
        )

        telegram_id = user.get("telegram_id")

        if telegram_id:
            await bot.send_message(
                chat_id=int(telegram_id),
                text=(
                    "ℹ️ Права администратора были сняты."
                ),
                reply_markup=main_keyboard,
            )

        await callback.answer(
            "Права сняты."
        )

    except Exception as error:
        print("REMOVE ADMIN ERROR:", error)

        await callback.answer(
            "⚠️ Не удалось снять права.",
            show_alert=True,
        )

# =========================================================
# ЗАПУСК
# =========================================================

from aiohttp import web


async def health(request):
    return web.Response(text="Bot is running")


async def start_web_server():
    app = web.Application()
    app.router.add_get("/", health)

    runner = web.AppRunner(app)
    await runner.setup()

    port = int(os.getenv("PORT", 8000))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()


async def main():
    print("Telegram bot started")

    await start_web_server()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())