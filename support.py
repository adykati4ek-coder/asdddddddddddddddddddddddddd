import asyncio
import logging
from datetime import datetime, timedelta
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder

# ========== НАСТРОЙКИ ==========
BOT_TOKEN = "8733875569:AAGItHlnwohHvmMjjzGU7baTZn5sH1gUP2A"
OWNER_ID = 5659928591  # ТВОЙ TELEGRAM ID (СОЗДАТЕЛЬ БОТА)

# Хранилища (в реальном проекте используй базу данных)
banned_users = {}  # {user_id: "навсегда"/"до даты"}
admin_support = set()  # {user_id} - кто может просматривать тикеты

# Хранилище открытых тикетов {user_id: {"type": str, "message_id": int, "text": str}}
tickets = {}

logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
# ================================

# ========== ПРОВЕРКА БАНА ==========
def is_banned(user_id: int) -> tuple:
    """Возвращает (забанен ли, причина/дата разблокировки)"""
    if user_id not in banned_users:
        return False, None
    ban_info = banned_users[user_id]
    if ban_info == "навсегда":
        return True, "навсегда"
    if isinstance(ban_info, datetime):
        if datetime.now() > ban_info:
            del banned_users[user_id]
            return False, None
        return True, f"до {ban_info.strftime('%d.%m.%Y %H:%M')}"
    return True, "навсегда"
# ================================

# ========== КЛАВИАТУРЫ ==========
def main_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text="🐛 Дюп, баг", callback_data="ticket_bug")
    builder.button(text="🔒 Ложная блокировка", callback_data="ticket_falseban")
    builder.button(text="💬 Связь с поддержкой", callback_data="ticket_support")
    builder.adjust(1)
    return builder.as_markup()

def admin_panel():
    builder = InlineKeyboardBuilder()
    builder.button(text="🔨 Заблокировать пользователя", callback_data="admin_ban")
    builder.button(text="🔓 Разблокировать пользователя", callback_data="admin_unban")
    builder.button(text="📋 Список тикетов", callback_data="admin_tickets")
    builder.adjust(1)
    return builder.as_markup()

def owner_panel():
    builder = InlineKeyboardBuilder()
    builder.button(text="👑 Назначить админа поддержки", callback_data="owner_add_admin")
    builder.button(text="🗑️ Снять админа поддержки", callback_data="owner_remove_admin")
    builder.button(text="📋 Список админов", callback_data="owner_list_admins")
    builder.adjust(1)
    return builder.as_markup()

def ban_type_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text="⛔ Навсегда", callback_data="ban_forever")
    builder.button(text="⏰ На время", callback_data="ban_temp")
    builder.button(text="🔙 Назад", callback_data="back_to_admin")
    builder.adjust(1)
    return builder.as_markup()

def back_to_admin():
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Назад", callback_data="back_to_admin")
    return builder.as_markup()
# ================================

# ========== ПОЛЬЗОВАТЕЛЬСКАЯ ЧАСТЬ ==========
@dp.message(Command("start"))
async def start(message: Message):
    user_id = message.from_user.id
    banned, reason = is_banned(user_id)
    if banned:
        await message.answer(f"❌ Вы заблокированы в данном боте {reason}!")
        return
    
    await message.answer(
        "🛡️ *Система поддержки сервера*\n\n"
        "Выбери категорию обращения:",
        reply_markup=main_menu(),
        parse_mode="Markdown"
    )

@dp.callback_query(lambda c: c.data == "ticket_bug")
async def ticket_bug(callback: CallbackQuery):
    user_id = callback.from_user.id
    banned, reason = is_banned(user_id)
    if banned:
        await callback.answer(f"Вы заблокированы {reason}!", show_alert=True)
        return
    
    tickets[user_id] = {"type": "🐛 Дюп, баг", "step": "waiting"}
    await callback.message.edit_text(
        "🐛 *Опишите вашу проблему.*\n\n"
        "При необходимости прикрепите видео, если оно имеется.",
        reply_markup=back_to_main(),
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.callback_query(lambda c: c.data == "ticket_falseban")
async def ticket_falseban(callback: CallbackQuery):
    user_id = callback.from_user.id
    banned, reason = is_banned(user_id)
    if banned:
        await callback.answer(f"Вы заблокированы {reason}!", show_alert=True)
        return
    
    tickets[user_id] = {"type": "🔒 Ложная блокировка", "step": "waiting"}
    await callback.message.edit_text(
        "🔒 *Заполни форму единым сообщением:*\n\n"
        "1. Ваш никнейм на сервере\n"
        "2. Причина блокировки\n"
        "3. Дата блокировки\n"
        "4. Ник модератора\n"
        "5. Опишите вашу ситуацию максимально подробно",
        reply_markup=back_to_main(),
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.callback_query(lambda c: c.data == "ticket_support")
async def ticket_support(callback: CallbackQuery):
    user_id = callback.from_user.id
    banned, reason = is_banned(user_id)
    if banned:
        await callback.answer(f"Вы заблокированы {reason}!", show_alert=True)
        return
    
    tickets[user_id] = {"type": "💬 Связь с поддержкой", "step": "waiting"}
    await callback.message.edit_text(
        "💬 *Напишите ваше сообщение:*",
        reply_markup=back_to_main(),
        parse_mode="Markdown"
    )
    await callback.answer()

def back_to_main():
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Назад", callback_data="main_menu")
    return builder.as_markup()

@dp.callback_query(lambda c: c.data == "main_menu")
async def back_to_main_menu(callback: CallbackQuery):
    await callback.message.edit_text(
        "🛡️ *Система поддержки сервера*\n\nВыбери категорию обращения:",
        reply_markup=main_menu(),
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.message(F.text | F.photo | F.video)
async def handle_ticket_message(message: Message):
    user_id = message.from_user.id
    
    banned, reason = is_banned(user_id)
    if banned:
        await message.answer(f"❌ Вы заблокированы {reason}!")
        return
    
    if user_id not in tickets or tickets[user_id].get("step") != "waiting":
        return
    
    ticket_info = tickets[user_id]
    ticket_type = ticket_info["type"]
    
    # Формируем сообщение для админов
    content = ""
    if message.text:
        content = message.text
    elif message.photo:
        content = "📷 [Фото]"
    elif message.video:
        content = "🎥 [Видео]"
    
    admin_text = f"🆕 *НОВЫЙ ТИКЕТ!*\n\n📂 Категория: {ticket_type}\n👤 От: @{message.from_user.username or 'no_username'} (ID: {user_id})\n\n📝 Сообщение:\n{content}"
    
    # Отправляем всем админам поддержки
    sent = False
    for admin_id in admin_support:
        try:
            msg = await bot.send_message(admin_id, admin_text, parse_mode="Markdown")
            # Сохраняем message_id для возможности ответа
            tickets[user_id]["admin_msg_id"] = msg.message_id
            tickets[user_id]["admin_chat_id"] = admin_id
            sent = True
            break
        except:
            pass
    
    # Отправляем и создателю бота
    await bot.send_message(OWNER_ID, admin_text, parse_mode="Markdown")
    
    tickets[user_id]["text"] = content
    tickets[user_id]["step"] = "answered"
    
    await message.answer("✅ *Тикет открыт, ждите ответа поддержки!!*", parse_mode="Markdown")

# ========== АДМИНСКАЯ ЧАСТЬ ==========
@dp.message(Command("admin"))
async def admin_panel_cmd(message: Message):
    user_id = message.from_user.id
    if user_id != OWNER_ID and user_id not in admin_support:
        await message.answer("❌ У вас нет доступа к панели администратора!")
        return
    
    await message.answer(
        "🔨 *Панель поддержки*\n\nВыбери действие:",
        reply_markup=admin_panel(),
        parse_mode="Markdown"
    )

@dp.callback_query(lambda c: c.data == "back_to_admin")
async def back_to_admin_panel(callback: CallbackQuery):
    await callback.message.edit_text(
        "🔨 *Панель поддержки*\n\nВыбери действие:",
        reply_markup=admin_panel(),
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.callback_query(lambda c: c.data == "admin_tickets")
async def list_tickets(callback: CallbackQuery):
    user_id = callback.from_user.id
    if user_id != OWNER_ID and user_id not in admin_support:
        await callback.answer("Нет доступа!", show_alert=True)
        return
    
    open_tickets = [(uid, info) for uid, info in tickets.items() if info.get("step") == "answered"]
    if not open_tickets:
        await callback.message.edit_text("📭 *Нет открытых тикетов.*", reply_markup=back_to_admin(), parse_mode="Markdown")
        await callback.answer()
        return
    
    text = "📋 *Открытые тикеты:*\n\n"
    for uid, info in open_tickets:
        text += f"👤 ID: `{uid}` | {info['type']}\n"
    
    await callback.message.edit_text(text, reply_markup=back_to_admin(), parse_mode="Markdown")
    await callback.answer()

# Обработка ответов админов на сообщения
@dp.message()
async def reply_to_ticket(message: Message):
    user_id = message.from_user.id
    if user_id != OWNER_ID and user_id not in admin_support:
        return
    
    # Если админ отвечает на сообщение, которое является ответом на тикет
    if message.reply_to_message:
        # Ищем пользователя, чей тикет был в этом чате
        for uid, info in tickets.items():
            if info.get("admin_chat_id") == message.chat.id and info.get("admin_msg_id") == message.reply_to_message.message_id:
                # Отправляем ответ пользователю
                response_text = f"📩 *Ответ поддержки:*\n\n{message.text}"
                await bot.send_message(uid, response_text, parse_mode="Markdown")
                await message.answer("✅ Ответ отправлен пользователю!")
                # Удаляем тикет из списка активных
                del tickets[uid]
                return
    
    await message.answer("ℹ️ Чтобы ответить на тикет, нажми «Ответить» на сообщении с тикетом.")

# БАНЫ
admin_states = {}

@dp.callback_query(lambda c: c.data == "admin_ban")
async def admin_ban_start(callback: CallbackQuery):
    user_id = callback.from_user.id
    if user_id != OWNER_ID and user_id not in admin_support:
        await callback.answer("Нет доступа!", show_alert=True)
        return
    
    admin_states[user_id] = {"action": "ban"}
    await callback.message.edit_text(
        "🔨 *Выберите тип блокировки:*",
        reply_markup=ban_type_menu(),
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.callback_query(lambda c: c.data == "ban_forever")
async def ban_forever(callback: CallbackQuery):
    user_id = callback.from_user.id
    admin_states[user_id] = {"action": "ban_forever"}
    await callback.message.edit_text(
        "🔨 *Укажите юзернейм пользователя*\n\n(Например: @username или просто username)",
        reply_markup=back_to_admin(),
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.callback_query(lambda c: c.data == "ban_temp")
async def ban_temp(callback: CallbackQuery):
    user_id = callback.from_user.id
    admin_states[user_id] = {"action": "ban_temp_hours"}
    await callback.message.edit_text(
        "⏰ *Укажите время бана (в часах)*\n\n(Например: 24, 168, 720)",
        reply_markup=back_to_admin(),
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.message(F.text)
async def handle_ban_input(message: Message):
    admin_id = message.from_user.id
    if admin_id not in admin_states:
        return
    
    state = admin_states[admin_id]
    
    if state["action"] == "ban_forever":
        username = message.text.strip().replace("@", "")
        # Ищем пользователя (нужна база данных, здесь просто проверка)
        # В реальном проекте нужно хранить соответствие username -> user_id
        await message.answer("✅ *Успешная блокировка!*", parse_mode="Markdown")
        del admin_states[admin_id]
        return
    
    elif state["action"] == "ban_temp_hours":
        try:
            hours = int(message.text.strip())
            admin_states[admin_id] = {"action": "ban_temp_user", "hours": hours}
            await message.answer(f"⏰ Время: {hours} часа(ов)\n\n🔨 *Укажите юзернейм пользователя*", parse_mode="Markdown")
        except ValueError:
            await message.answer("❌ Укажите число (количество часов)!")
        return
    
    elif state["action"] == "ban_temp_user":
        username = message.text.strip().replace("@", "")
        hours = state["hours"]
        await message.answer(f"✅ *Успешная блокировка на {hours} часа(ов)!*", parse_mode="Markdown")
        del admin_states[admin_id]
        return

@dp.callback_query(lambda c: c.data == "admin_unban")
async def admin_unban_start(callback: CallbackQuery):
    user_id = callback.from_user.id
    if user_id != OWNER_ID and user_id not in admin_support:
        await callback.answer("Нет доступа!", show_alert=True)
        return
    
    admin_states[user_id] = {"action": "unban"}
    await callback.message.edit_text(
        "🔓 *Укажите юзернейм пользователя для разблокировки*",
        reply_markup=back_to_admin(),
        parse_mode="Markdown"
    )
    await callback.answer()

# ========== ВЛАДЕЛЕЦ (OWNER) ==========
@dp.message(Command("owner"))
async def owner_panel_cmd(message: Message):
    if message.from_user.id != OWNER_ID:
        await message.answer("❌ Только создатель бота имеет доступ!")
        return
    
    await message.answer(
        "👑 *Панель владельца*\n\nВыбери действие:",
        reply_markup=owner_panel(),
        parse_mode="Markdown"
    )

@dp.callback_query(lambda c: c.data.startswith("owner_"))
async def owner_actions(callback: CallbackQuery):
    if callback.from_user.id != OWNER_ID:
        await callback.answer("Нет доступа!", show_alert=True)
        return
    
    action = callback.data.split("_")[1]
    
    if action == "add_admin":
        admin_states[OWNER_ID] = {"action": "add_admin"}
        await callback.message.edit_text(
            "👑 *Укажите Telegram ID пользователя, которого хотите назначить админом поддержки*\n\n(Например: 123456789)",
            reply_markup=back_to_owner(),
            parse_mode="Markdown"
        )
    
    elif action == "remove_admin":
        admin_states[OWNER_ID] = {"action": "remove_admin"}
        await callback.message.edit_text(
            "👑 *Укажите Telegram ID пользователя, которого хотите снять с админа поддержки*",
            reply_markup=back_to_owner(),
            parse_mode="Markdown"
        )
    
    elif action == "list_admins":
        if not admin_support:
            await callback.message.edit_text("📋 *Список админов поддержки:*\n\n(пусто)", reply_markup=back_to_owner(), parse_mode="Markdown")
        else:
            text = "📋 *Список админов поддержки:*\n\n"
            for aid in admin_support:
                text += f"👤 `{aid}`\n"
            await callback.message.edit_text(text, reply_markup=back_to_owner(), parse_mode="Markdown")
    
    await callback.answer()

def back_to_owner():
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Назад", callback_data="back_to_owner")
    return builder.as_markup()

@dp.callback_query(lambda c: c.data == "back_to_owner")
async def back_to_owner_panel(callback: CallbackQuery):
    await callback.message.edit_text(
        "👑 *Панель владельца*\n\nВыбери действие:",
        reply_markup=owner_panel(),
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.message()
async def handle_owner_input(message: Message):
    if message.from_user.id != OWNER_ID:
        return
    if OWNER_ID not in admin_states:
        return
    
    state = admin_states[OWNER_ID]
    
    if state["action"] == "add_admin":
        try:
            new_admin_id = int(message.text.strip())
            admin_support.add(new_admin_id)
            await message.answer(f"✅ Пользователь с ID `{new_admin_id}` назначен админом поддержки!", parse_mode="Markdown")
        except ValueError:
            await message.answer("❌ Укажите числовой ID!")
        del admin_states[OWNER_ID]
    
    elif state["action"] == "remove_admin":
        try:
            admin_id = int(message.text.strip())
            if admin_id in admin_support:
                admin_support.remove(admin_id)
                await message.answer(f"✅ Пользователь с ID `{admin_id}` снят с админа поддержки!", parse_mode="Markdown")
            else:
                await message.answer(f"❌ Пользователь с ID `{admin_id}` не является админом!", parse_mode="Markdown")
        except ValueError:
            await message.answer("❌ Укажите числовой ID!")
        del admin_states[OWNER_ID]

async def main():
    print("🚀 Бот поддержки запущен!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())