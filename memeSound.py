import os
import asyncio
from aiogram import Bot, Dispatcher, types, F
from aiogram.types import CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder

def load_media():
    data = {}
    for category in os.listdir("media"):
        category_path = f"media/{category}"
        if os.path.isdir(category_path):
            data[category] = {}

            for file in os.listdir(category_path):
                name = os.path.splitext(file)[0]
                data[category][name] = f"{category_path}/{file}"

    return data

MEDIA = load_media()
TOKEN = "8547165401:AAHZ7cK3dNf1POpfhYpeO2Zg8X6VUnaSQHY"

bot = Bot(token=TOKEN)
dp = Dispatcher()

# MEDIA = {
#     "warcraft": {
#         "Нужно больше золота": "media/warcraft/Need more gold.mp3",
#         "Свежее мясо": "media/warcraft/Fresh meat.mp3",
#     },
#     "tf2": {
#         "Звук крита": "media/tf2/crit.mp3",
#     }
# }


# ================== КЛАВИАТУРЫ ==================

def main_menu():
    kb = InlineKeyboardBuilder()
    for category in MEDIA:
        kb.button(
            text=category,
            callback_data=f"cat:{category}"
        )
    kb.adjust(2)
    return kb.as_markup()


def sub_menu(category):
    kb = InlineKeyboardBuilder()

    for phrase in MEDIA[category]:
        kb.button(
            text=phrase,
            callback_data=f"sound:{category}:{phrase}"
        )

    kb.button(text="⬅ Назад", callback_data="back")
    kb.adjust(2)

    return kb.as_markup()


# ================== ХЕНДЛЕРЫ ==================

@dp.message(F.text == "/start")
async def start(message: types.Message):
    await message.answer(
        "Выбери категорию:",
        reply_markup=main_menu()
    )


@dp.callback_query(F.data.startswith("cat:"))
async def open_category(callback: CallbackQuery):
    category = callback.data.split(":")[1]

    await callback.message.edit_text(
        f"Категория: {category}",
        reply_markup=sub_menu(category)
    )


@dp.callback_query(F.data == "back")
async def back(callback: CallbackQuery):
    await callback.message.edit_text(
        "Выбери категорию:",
        reply_markup=main_menu()
    )


@dp.callback_query(F.data.startswith("sound:"))
async def send_sound(callback: CallbackQuery):
    _, category, phrase = callback.data.split(":", 2)

    path = MEDIA[category][phrase]

    audio = types.FSInputFile(path)

    # отправляем звук
    await callback.message.answer_audio(audio)

    # убираем "часики"
    await callback.answer()


# ================== ЗАПУСК ==================

async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())