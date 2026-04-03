import asyncio
from aiogram import Bot, Dispatcher, types
from aiogram.types import Message
from aiogram.utils.keyboard import ReplyKeyboardBuilder

TOKEN = "8547165401:AAHZ7cK3dNf1POpfhYpeO2Zg8X6VUnaSQHY"

bot = Bot(token=TOKEN)
dp = Dispatcher()


MEDIA = {
    "warcraft": {
        "Нужно больше золота": "media/warcraft/Need more gold.mp3",
        "Свежее Мясо": "media/warcraft/Fresh meat.mp3",
    },
    "tf2": {
        "Звук крита": "media/tf2/crit.mp3",
    }
}

def main_menu():
    kb = ReplyKeyboardBuilder()
    for category in MEDIA.keys():
        kb.button(text=category)
    kb.adjust(2)
    return kb.as_markup(resize_keyboard=True)


def sub_menu(category):
    kb = ReplyKeyboardBuilder()
    for phrase in MEDIA[category].keys():
        kb.button(text=phrase)
    kb.button(text="⬅ Назад")
    kb.adjust(2)
    return kb.as_markup(resize_keyboard=True)


@dp.message()
async def handler(message: Message):
    text = message.text

    # Назад
    if text == "⬅ Назад":
        await message.answer("Выбери категорию", reply_markup=main_menu())
        return

    # Категории
    if text in MEDIA:
        await message.answer(
            f"Выбери фразу из {text}",
            reply_markup=sub_menu(text)
        )
        return

    # Фразы
    for category, phrases in MEDIA.items():
        if text in phrases:
            path = phrases[text]

            audio = types.FSInputFile(path)
            await message.answer_audio(audio)
            return

    await message.answer("Не понял 🤔", reply_markup=main_menu())


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())