import asyncio
import logging
import sqlite3
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, ChatJoinRequest

# --- НАСТРОЙКИ ---
BOT_TOKEN = "8021017130:AAHVZva3AXcFDq2dkB980hlfJCj23zC7roI"
CHANNEL_ID = -1003321986926  # ID вашего канала (обязательно добавьте бота в админы канала!)

LINKS = {
    "MAIN": "https://t.me/+kal7ghAqlNxlNGVi",
    "SALE10": "https://t.me/+iEyZ8f6IJkdiMjIy",
    "SALE20": "https://t.me/+lZBpFXh8imVkZWEy",
    "SALE30": "https://t.me/+ebsY3fvjhA0wNDRi",
    "SALE40": "https://t.me/+YKPZpHUvf9syZWMy",
    "SALE50": "https://t.me/+ROcEoXg8Xd01MzRi"
}

# --- БД ---
conn = sqlite3.connect('users_db.sqlite', check_same_thread=False)
cursor = conn.cursor()
cursor.execute('CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY)')
cursor.execute('CREATE TABLE IF NOT EXISTS used_promos (user_id INTEGER, promo_code TEXT, msg_id INTEGER)')
conn.commit()

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
logging.basicConfig(level=logging.INFO)

# --- ЛОГИКА ---

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    cursor.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (message.from_user.id,))
    conn.commit()

    kb = [
        [InlineKeyboardButton(text="Вступить в VIP (75 ⭐️)", url=LINKS["MAIN"])],
        [InlineKeyboardButton(text="🎟 Ввести промокод", callback_data="enter_promo")]
    ]
    await message.answer("**Добро пожаловать в VIP @demiurge_work! 🔒**", 
                         reply_markup=InlineKeyboardMarkup(inline_keyboard=kb), parse_mode="Markdown")

@dp.callback_query(F.data == "enter_promo")
async def promo_step(callback: types.CallbackQuery):
    await callback.message.answer("⌨️ **Отправь мне промокод:**", parse_mode="Markdown")

@dp.message(F.text)
async def check_promo(message: types.Message):
    user_id = message.from_user.id
    code = message.text.strip().upper()
    
    if code in LINKS:
        cursor.execute("SELECT * FROM used_promos WHERE user_id = ? AND promo_code = ?", (user_id, code))
        if cursor.fetchone():
            await message.answer("⚠️ Вы уже использовали этот код.")
            return

        percents = {"SALE10": "10%", "SALE20": "20%", "SALE30": "30%", "SALE40": "40%", "SALE50": "50%"}
        p = percents.get(code)
        kb = [[InlineKeyboardButton(text=f"Вступить со скидкой {p} ✨", url=LINKS[code])]]
        
        # Отправляем сообщение и сохраняем его ID, чтобы потом удалить
        sent_msg = await message.answer(f"✅ Промокод на **{p}** активирован!", 
                                       reply_markup=InlineKeyboardMarkup(inline_keyboard=kb), parse_mode="Markdown")
        
        cursor.execute("INSERT INTO used_promos (user_id, promo_code, msg_id) VALUES (?, ?, ?)", 
                       (user_id, code, sent_msg.message_id))
        conn.commit()
    else:
        await message.answer("❌ Промокод не найден.")

# --- УДАЛЕНИЕ СООБЩЕНИЯ ПРИ ВСТУПЛЕНИИ ---

@dp.chat_join_request()
async def handle_join_request(update: ChatJoinRequest):
    user_id = update.from_user.id
    
    # Ищем в базе ID сообщения с ссылкой для этого юзера
    cursor.execute("SELECT msg_id FROM used_promos WHERE user_id = ? ORDER BY msg_id DESC LIMIT 1", (user_id,))
    result = cursor.fetchone()
    
    if result:
        msg_id = result[0]
        try:
            await bot.delete_message(chat_id=user_id, message_id=msg_id)
            await bot.send_message(user_id, "✅ Спасибо за оплату! Твоя заявка принята, добро пожаловать в канал.")
        except Exception as e:
            logging.error(f"Ошибка удаления: {e}")

    # Одобряем заявку автоматически
    await update.approve()

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
