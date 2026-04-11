import os
import shutil
import asyncio
from aiogram import Bot, Dispatcher, types, F
from aiogram.types import CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder

def load_media():
    data = {}
    if not os.path.isdir("media"):
        os.makedirs("media", exist_ok=True)
    for category in os.listdir("media"):
        category_path = os.path.join("media", category)
        if os.path.isdir(category_path):
            data[category] = {}

            for file in os.listdir(category_path):
                name = os.path.splitext(file)[0]
                data[category][name] = os.path.join(category_path, file)

    return data

MEDIA = load_media()
# fuck u
TOKEN = os.getenv("TELEGRAM_TOKEN") or "8547165401:AAHZ7cK3dNf1POpfhYpeO2Zg8X6VUnaSQHY"

bot = Bot(token=TOKEN)
dp = Dispatcher()

# In-memory state for admin flows
PENDING = {}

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
        kb.button(text=category, callback_data=f"cat:{category}")
    kb.button(text="🔄 Обновить", callback_data="reload")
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


def admin_menu():
    kb = InlineKeyboardBuilder()
    kb.button(text="Добавить категорию", callback_data="admin:add_cat")
    kb.button(text="Удалить категорию", callback_data="admin:del_cat")
    kb.button(text="Добавить звук", callback_data="admin:add_sound")
    kb.button(text="Удалить звук", callback_data="admin:del_sound")
    kb.button(text="⬅ Назад", callback_data="back")
    kb.adjust(2)
    return kb.as_markup()


# ================== ХЕНДЛЕРЫ ==================

@dp.message(F.text == "/start")
async def start(message: types.Message):
    kb = main_menu()

    is_admin = await check_is_admin(message)
    if is_admin:
        kb_builder = InlineKeyboardBuilder()
        for category in MEDIA:
            kb_builder.button(text=category, callback_data=f"cat:{category}")
        kb_builder.button(text="⚙ Управление", callback_data="admin:menu")
        kb_builder.button(text="🔄 Обновить", callback_data="reload")
        kb_builder.adjust(2)
        kb = kb_builder.as_markup()

    await message.answer("Выбери категорию:", reply_markup=kb)


async def check_is_admin(message: types.Message) -> bool:
    try:
        if message.chat.type in ("group", "supergroup"):
            member = await bot.get_chat_member(message.chat.id, message.from_user.id)
            return member.status in ("administrator", "creator")
        return True
    except Exception:
        return False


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


@dp.callback_query(F.data == "reload")
async def reload_media(callback: CallbackQuery | types.CallbackQuery):
    global MEDIA
    MEDIA = load_media()
    await callback.message.edit_text("Обновлено.", reply_markup=main_menu())
    await callback.answer()


@dp.callback_query(F.data == "admin:menu")
async def admin_menu_open(callback: CallbackQuery):
    await callback.message.edit_text("Меню управления:", reply_markup=admin_menu())
    await callback.answer()


@dp.callback_query(F.data == "admin:add_cat")
async def admin_add_cat(callback: CallbackQuery):
    PENDING[callback.from_user.id] = {"action": "create_cat"}
    await callback.message.answer("Отправь название новой категории (только текст)")
    await callback.answer()


@dp.callback_query(F.data.startswith("admin:del_cat"))
async def admin_del_cat_choice(callback: CallbackQuery):
    kb = InlineKeyboardBuilder()
    for cat in MEDIA:
        kb.button(text=cat, callback_data=f"delcat:{cat}")
    kb.button(text="⬅ Назад", callback_data="admin:menu")
    kb.adjust(2)
    await callback.message.edit_text("Выбери категорию для удаления:", reply_markup=kb.as_markup())
    await callback.answer()


@dp.callback_query(F.data.startswith("delcat:"))
async def admin_del_cat(callback: CallbackQuery):
    cat = callback.data.split(":", 1)[1]
    path = os.path.join("media", cat)
    if os.path.isdir(path):
        shutil.rmtree(path)
        global MEDIA
        MEDIA = load_media()
        await callback.message.answer(f"Категория '{cat}' удалена.")
    else:
        await callback.message.answer("Категория не найдена.")
    await callback.answer()


@dp.callback_query(F.data == "admin:add_sound")
async def admin_add_sound(callback: CallbackQuery):
    kb = InlineKeyboardBuilder()
    for cat in MEDIA:
        kb.button(text=cat, callback_data=f"addsound:{cat}")
    kb.button(text="⬅ Назад", callback_data="admin:menu")
    kb.adjust(2)
    await callback.message.edit_text("Выбери категорию для добавления звука:", reply_markup=kb.as_markup())
    await callback.answer()


@dp.callback_query(F.data.startswith("addsound:"))
async def admin_add_sound_wait(callback: CallbackQuery):
    cat = callback.data.split(":", 1)[1]
    PENDING[callback.from_user.id] = {"action": "add_sound", "category": cat}
    await callback.message.answer("Отправь аудиофайл (видео/документ/voice) для добавления. В подписи можно указать имя звука.")
    await callback.answer()


@dp.callback_query(F.data == "admin:del_sound")
async def admin_del_sound(callback: CallbackQuery):
    kb = InlineKeyboardBuilder()
    for cat in MEDIA:
        kb.button(text=cat, callback_data=f"delsound_choose:{cat}")
    kb.button(text="⬅ Назад", callback_data="admin:menu")
    kb.adjust(2)
    await callback.message.edit_text("Выбери категорию:", reply_markup=kb.as_markup())
    await callback.answer()


@dp.callback_query(F.data.startswith("delsound_choose:"))
async def admin_del_sound_choose(callback: CallbackQuery):
    cat = callback.data.split(":", 1)[1]
    kb = InlineKeyboardBuilder()
    for name in MEDIA.get(cat, {}):
        kb.button(text=name, callback_data=f"delsound:{cat}:{name}")
    kb.button(text="⬅ Назад", callback_data="admin:menu")
    kb.adjust(2)
    await callback.message.edit_text(f"Звуки в {cat}:", reply_markup=kb.as_markup())
    await callback.answer()


@dp.callback_query(F.data.startswith("delsound:"))
async def admin_del_sound_confirm(callback: CallbackQuery):
    _, cat, name = callback.data.split(":", 2)
    path = MEDIA.get(cat, {}).get(name)
    if path and os.path.exists(path):
        os.remove(path)
        MEDIA.clear()
        MEDIA.update(load_media())
        await callback.message.answer(f"Звук '{name}' удалён из '{cat}'")
    else:
        await callback.message.answer("Файл не найден.")
    await callback.answer()


@dp.message()
async def catch_text_and_files(message: types.Message):
    user_id = message.from_user.id
    if user_id not in PENDING:
        return

    state = PENDING.pop(user_id)
    action = state.get("action")

    if action == "create_cat":
        name = (message.text or "").strip()
        if not name:
            await message.answer("Неверное имя категории. Попробуй ещё раз.")
            return
        path = os.path.join("media", name)
        os.makedirs(path, exist_ok=True)
        global MEDIA
        MEDIA = load_media()
        await message.answer(f"Категория '{name}' создана.")
        return

    if action == "add_sound":
        cat = state.get("category")
        # support audio, voice, document
        file_obj = None
        filename = None
        if message.audio:
            file_obj = message.audio
            filename = getattr(message.audio, "file_name", None)
        elif message.voice:
            file_obj = message.voice
            filename = getattr(message.voice, "file_name", None) or f"voice_{message.message_id}.ogg"
        elif message.document:
            file_obj = message.document
            filename = getattr(message.document, "file_name", None)

        if not file_obj:
            await message.answer("Не найден аудиофайл. Операция отменена.")
            return

        # determine target filename and name key
        caption = (message.caption or "").strip()
        if caption:
            name_key = caption
            ext = os.path.splitext(filename or "")[1] or ".ogg"
            target_filename = f"{caption}{ext}"
        else:
            base = os.path.splitext(filename or f"file_{message.message_id}")[0]
            name_key = base
            target_filename = filename or f"{base}.ogg"

        # sanitize
        safe_fname = target_filename.replace(os.sep, "_")
        dest = os.path.join("media", cat, safe_fname)

        # download
        try:
            await file_obj.download(destination_file=dest)
        except Exception:
            # fallback using bot.get_file
            file_id = file_obj.file_id
            f = await bot.get_file(file_id)
            await bot.download_file(f.file_path, destination=dest)

        MEDIA.clear()
        MEDIA.update(load_media())
        await message.answer(f"Звук '{name_key}' добавлен в категорию '{cat}'")
        return


# ================== ЗАПУСК ==================

async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())