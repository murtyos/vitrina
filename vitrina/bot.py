import asyncio
import io
import logging

import httpx
from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import (
    BufferedInputFile,
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InputMediaPhoto,
    Message,
)

from . import prompts
from .captions import write_captions
from .config import settings
from .db import DB
from .higgsfield import Higgsfield, HiggsfieldError

log = logging.getLogger("vitrina")
router = Router()
db = DB(settings.db_path)
http = httpx.AsyncClient(timeout=60)
hf = Higgsfield(settings.hf_key_id, settings.hf_key_secret, http)

WELCOME = (
    "Assalomu alaykum! Men <b>Vitrina</b>.\n"
    "Mahsulotingiz rasmini yuboring: men professional reklama rasmlari, qisqa video va "
    "o'zbek hamda rus tilida tayyor post tayyorlab beraman.\n"
    "Maslahat: rasm ostiga mahsulot nomi va narxini yozing.\n\n"
    "Здравствуйте! Я <b>Vitrina</b>.\n"
    "Отправьте фото товара: я сделаю профессиональные рекламные фото, короткое видео и "
    "готовый пост на узбекском и русском.\n"
    "Совет: в подписи к фото укажите название и цену."
)
WORKING = "Tayyorlanmoqda, taxminan 1 daqiqa...\nГотовим, примерно 1 минуту..."
NO_QUOTA = (
    "Bepul paketlar tugadi. Yana olish uchun yozing: @{admin}\n"
    "Бесплатные пакеты закончились. Чтобы получить ещё, напишите: @{admin}"
)
FAILED = "Kechirasiz, xatolik yuz berdi. Qayta urinib ko'ring.\nИзвините, произошла ошибка. Попробуйте ещё раз."
SEND_PHOTO = "Mahsulot rasmini yuboring.\nОтправьте фото товара."
VIDEO_WORKING = "Video tayyorlanmoqda, 2-4 daqiqa...\nГотовим видео, 2-4 минуты..."
CONTACT = "murtyos"


def is_admin(user_id: int) -> bool:
    return user_id in settings.admin_ids


def packs_left(user_id: int) -> int:
    return settings.free_packs + db.extra_packs(user_id) - db.count_jobs(user_id, "pack")


@router.message(CommandStart())
async def start(message: Message) -> None:
    db.touch_user(message.from_user.id, message.from_user.username, message.from_user.first_name)
    await message.answer(WELCOME)


@router.message(F.photo)
async def photo(message: Message, bot: Bot) -> None:
    user = message.from_user
    db.touch_user(user.id, user.username, user.first_name)
    if not is_admin(user.id) and packs_left(user.id) <= 0:
        await message.answer(NO_QUOTA.format(admin=CONTACT))
        return

    status = await message.answer(WORKING)
    buf = io.BytesIO()
    await bot.download(message.photo[-1], destination=buf)
    image = buf.getvalue()
    job_id = db.start_job(user.id, "pack")

    try:
        source_url = await hf.upload(image)
        image_tasks = [hf.edit_image(settings.image_model, source_url, p) for p in prompts.STYLES.values()]
        caption_task = (
            write_captions(http, settings.gemini_key, settings.gemini_model, image, message.caption or "")
            if settings.gemini_key
            else asyncio.sleep(0, result=None)
        )
        *images, captions = await asyncio.gather(*image_tasks, caption_task, return_exceptions=True)
        urls = [u for u in images if isinstance(u, str)]
        for err in [e for e in [*images, captions] if isinstance(e, BaseException)]:
            log.warning("generation part failed: %r", err)
        if not urls:
            raise HiggsfieldError("no images")

        files = await asyncio.gather(*(hf.download(u) for u in urls))
        media = [
            InputMediaPhoto(media=BufferedInputFile(data, filename=f"vitrina_{i}.png")) for i, data in enumerate(files)
        ]
        if len(media) == 1:
            await message.answer_photo(media[0].media)
        else:
            await message.answer_media_group(media)

        if isinstance(captions, dict):
            for text in (captions["uz"], captions["ru"]):
                if text:
                    await message.answer(text, parse_mode=None)

        db.finish_job(job_id, result_url=urls[0])
        await message.answer(
            "Video ham kerakmi? / Нужно видео?",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[[InlineKeyboardButton(text="Video / Видео", callback_data=f"video:{job_id}")]]
            ),
        )
    except Exception as e:
        log.exception("pack failed")
        db.finish_job(job_id, error=repr(e)[:500])
        await message.answer(FAILED)
    finally:
        await status.delete()


@router.callback_query(F.data.startswith("video:"))
async def video(callback: CallbackQuery) -> None:
    user = callback.from_user
    pack = db.job(int(callback.data.split(":", 1)[1]))
    if pack is None or pack["user_id"] != user.id or not pack["result_url"]:
        await callback.answer()
        return
    if not is_admin(user.id) and db.count_jobs(user.id, "video") >= settings.free_videos:
        await callback.answer()
        await callback.message.answer(NO_QUOTA.format(admin=CONTACT))
        return

    await callback.answer()
    await callback.message.edit_reply_markup(reply_markup=None)
    status = await callback.message.answer(VIDEO_WORKING)
    job_id = db.start_job(user.id, "video", source_url=pack["result_url"])
    try:
        url = await hf.image_to_video(
            settings.video_model, pack["result_url"], prompts.VIDEO, settings.video_seconds, settings.video_draft
        )
        data = await hf.download(url)
        await callback.message.answer_video(BufferedInputFile(data, filename="vitrina.mp4"))
        db.finish_job(job_id, result_url=url)
    except Exception as e:
        log.exception("video failed")
        db.finish_job(job_id, error=repr(e)[:500])
        await callback.message.answer(FAILED)
    finally:
        await status.delete()


@router.message(Command("stats"))
async def stats(message: Message) -> None:
    if not is_admin(message.from_user.id):
        return
    s = db.stats()
    await message.answer(
        f"Users: {s['users']} (new 24h: {s['users_24h']})\n"
        f"Active (made content): {s['active_users']}\n"
        f"Packs: {s['packs']}\nVideos: {s['videos']}\nFailed: {s['failed']}"
    )


@router.message(Command("give"))
async def give(message: Message, command: CommandObject) -> None:
    if not is_admin(message.from_user.id):
        return
    try:
        user_id, n = (int(x) for x in (command.args or "").split())
    except ValueError:
        await message.answer("Usage: /give <user_id> <packs>")
        return
    db.add_packs(user_id, n)
    await message.answer(f"Added {n} packs to {user_id}.")


@router.message(Command("id"))
async def my_id(message: Message) -> None:
    await message.answer(f"<code>{message.from_user.id}</code>")


@router.message()
async def fallback(message: Message) -> None:
    await message.answer(SEND_PHOTO)


async def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    if not settings.bot_token:
        raise SystemExit("BOT_TOKEN is missing in .env")
    bot = Bot(settings.bot_token, default=DefaultBotProperties(parse_mode="HTML"))
    dp = Dispatcher()
    dp.include_router(router)
    await dp.start_polling(bot)
