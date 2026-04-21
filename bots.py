import asyncio
import time
import logging

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardMarkup,
    KeyboardButton
)

TOKEN = "8665928853:AAFr-b7myIZCqAeq_kdRa7b_m54I34ApFpY"
GROUP_ID = -1003999327443
ADMIN_ID = 1128695715

logging.basicConfig(level=logging.INFO)

bot = Bot(token=TOKEN)
dp = Dispatcher()

# -------------------------
# UX MENU
# -------------------------
menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📩 Отправить пост")],
        [KeyboardButton(text="ℹ️ Помощь")]
    ],
    resize_keyboard=True
)

# -------------------------
# CATEGORIES
# -------------------------
categories = ["📰 Новости", "💬 Жалоба", "❤️ Признание", "😂 Мем", "❓ Другое"]

def category_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=c, callback_data=f"cat:{c}")] for c in categories
    ])


# -------------------------
# MODERATION
# -------------------------
pending_posts = {}
user_category = {}


def moderation_keyboard(post_id: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Одобрить", callback_data=f"approve:{post_id}"),
            InlineKeyboardButton(text="❌ Отклонить", callback_data=f"reject:{post_id}")
        ]
    ])


# -------------------------
# START
# -------------------------
@dp.message(Command("start"))
async def start(message: types.Message):
    await message.answer(
        "👋 Добро пожаловать в Подслушано!\n\n"
        "📩 Нажми кнопку и отправь пост",
        reply_markup=menu
    )


# -------------------------
# UX BUTTONS
# -------------------------
@dp.message(F.text == "ℹ️ Помощь")
async def help_cmd(message: types.Message):
    await message.answer(
        "📌 Как пользоваться:\n"
        "1. Выбери категорию\n"
        "2. Отправь текст / фото / видео\n"
        "3. Админ проверит и опубликует"
    )


@dp.message(F.text == "📩 Отправить пост")
async def send_post_ui(message: types.Message):
    await message.answer("🗂 Выбери категорию:", reply_markup=category_keyboard())


# -------------------------
# CATEGORY SELECT
# -------------------------
@dp.callback_query(F.data.startswith("cat:"))
async def select_category(callback: types.CallbackQuery):
    cat = callback.data.split(":")[1]
    user_category[callback.from_user.id] = cat

    await callback.message.answer(
        f"📂 Категория выбрана: {cat}\n\n"
        "Теперь отправь пост (текст / фото / видео)"
    )
    await callback.answer()


# -------------------------
# SEND TO ADMIN
# -------------------------
async def send_to_admin(message: types.Message, content_type: str):
    post_id = str(message.message_id)
    user = message.from_user

    category = user_category.get(user.id, "❓ Без категории")

    pending_posts[post_id] = (message, content_type, user, category)

    caption = (
        f"📥 Новый пост\n"
        f"👤 {user.full_name} (@{user.username})\n"
        f"🆔 {user.id}\n"
        f"📂 {category}\n"
        f"📦 {content_type}"
    )

    # TEXT
    if content_type == "text":
        await bot.send_message(
            ADMIN_ID,
            f"{caption}\n\n📝 {message.text}",
            reply_markup=moderation_keyboard(post_id)
        )

    # PHOTO (улучшено: подпись + текст)
    elif content_type == "photo":
        await bot.send_photo(
            ADMIN_ID,
            message.photo[-1].file_id,
            caption=f"{caption}\n\n📝 {message.caption or ''}",
            reply_markup=moderation_keyboard(post_id)
        )

    # VIDEO
    elif content_type == "video":
        await bot.send_video(
            ADMIN_ID,
            message.video.file_id,
            caption=f"{caption}\n\n📝 {message.caption or ''}",
            reply_markup=moderation_keyboard(post_id)
        )


# -------------------------
# HANDLER
# -------------------------
@dp.message()
async def handler(message: types.Message):
    try:
        if message.text and not message.text.startswith("/"):
            await send_to_admin(message, "text")

        elif message.photo:
            await send_to_admin(message, "photo")

        elif message.video:
            await send_to_admin(message, "video")

    except Exception as e:
        logging.error(e)


# -------------------------
# APPROVE
# -------------------------
@dp.callback_query(F.data.startswith("approve:"))
async def approve(callback: types.CallbackQuery):
    post_id = callback.data.split(":")[1]

    if post_id not in pending_posts:
        await callback.answer("Не найдено")
        return

    message, content_type, user, category = pending_posts.pop(post_id)

    text_header = f"📢 {category}\n\n"

    if content_type == "text":
        await bot.send_message(GROUP_ID, text_header + message.text)

    elif content_type == "photo":
        await bot.send_photo(
            GROUP_ID,
            message.photo[-1].file_id,
            caption=text_header + (message.caption or "")
        )

    elif content_type == "video":
        await bot.send_video(
            GROUP_ID,
            message.video.file_id,
            caption=text_header + (message.caption or "")
        )

    await callback.message.edit_text("✅ Одобрено и опубликовано")
    await callback.answer()


# -------------------------
# REJECT
# -------------------------
@dp.callback_query(F.data.startswith("reject:"))
async def reject(callback: types.CallbackQuery):
    post_id = callback.data.split(":")[1]

    pending_posts.pop(post_id, None)

    await callback.message.edit_text("❌ Отклонено")
    await callback.answer()


# -------------------------
# START
# -------------------------
async def main():
    logging.info("Bot started...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())