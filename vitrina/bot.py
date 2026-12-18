import asyncio
import io
import logging
from pathlib import Path

import httpx
from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import (
    BufferedInputFile,
    CallbackQuery,
    FSInputFile,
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
EXAMPLES = Path("examples")

# product -> (packs, videos) granted when paid
PRODUCTS = {"pack": (1, 0), "bundle": (1, 1), "video": (0, 1)}


def price(product: str) -> int:
    packs, videos = PRODUCTS[product]
    return packs * settings.price_pack + videos * settings.price_video


def som(n: int) -> str:
    return f"{n:,}".replace(",", " ") + " so'm"


def product_name(product: str) -> str:
    return {
        "pack": "Paket: 3 rasm + post / Пакет: 3 фото + пост",
        "bundle": "Paket + video / Пакет + видео",
        "video": "Video / Видео",
    }[product]


WELCOME = (
    "Assalomu alaykum! Men <b>Vitrina</b>.\n"
    "Mahsulotingizning oddiy rasmidan professional reklama rasmlari, qisqa video va "
    "o'zbek hamda rus tilida tayyor post qilib beraman.\n\n"
    "Здравствуйте! Я <b>Vitrina</b>.\n"
    "Из обычного фото товара делаю профессиональные рекламные фото, короткое видео и "
    "готовый пост на узбекском и русском.\n\n"
    "<b>Narxlar / Цены</b>\n"
    "• 3 rasm + post / 3 фото + пост: {pack}\n"
    "• + video / + видео: {video}"
)
HOW_TO_PAY = (
    "<b>{name}</b>\nSumma / Сумма: <b>{amount}</b>\n\n"
    "1. Shu kartaga o'tkazing / Переведите на карту:\n<code>{card}</code>{holder}\n"
    "2. To'lov chekini (skrinshot) shu yerga yuboring.\n"
    "Отправьте сюда чек (скриншот) об оплате.\n\n"
    "Tasdiqlangach, mahsulot rasmini yuborasiz.\nПосле подтверждения отправите фото товара."
)
NO_CARD = "To'lov hozircha yopiq. Yozing: @{contact}\nОплата пока недоступна. Напишите: @{contact}"
RECEIPT_THANKS = (
    "Chek qabul qilindi, tez orada tasdiqlaymiz.\nЧек получен, скоро подтвердим."
)
CONFIRMED = (
    "To'lov tasdiqlandi! Endi mahsulot rasmini yuboring.\n"
    "Maslahat: rasm ostiga mahsulot nomi va narxini yozing.\n\n"
    "Оплата подтверждена! Теперь отправьте фото товара.\n"
    "Совет: в подписи укажите название и цену."
)
REJECTED = (
    "To'lovni tasdiqlay olmadik. Savol bo'lsa: @{contact}\n"
    "Не удалось подтвердить оплату. Вопросы: @{contact}"
)
NEED_PAY = "Avval paket sotib oling.\nСначала купите пакет."
WORKING = "Tayyorlanmoqda, taxminan 1 daqiqa...\nГотовим, примерно 1 минуту..."
VIDEO_WORKING = "Video tayyorlanmoqda, 2-4 daqiqa...\nГотовим видео, 2-4 минуты..."
FAILED = (
    "Kechirasiz, xatolik yuz berdi. Paketingiz saqlanib qoldi, qayta urinib ko'ring.\n"
    "Извините, произошла ошибка. Пакет сохранён, попробуйте ещё раз."
)
SEND_PHOTO = "Mahsulot rasmini yuboring.\nОтправьте фото товара."


def is_admin(user_id: int) -> bool:
    return user_id in settings.admin_ids


def packs_left(user_id: int) -> int:
    return settings.free_packs + db.credits(user_id)[0] - db.count_jobs(user_id, "pack")


def videos_left(user_id: int) -> int:
    return settings.free_videos + db.credits(user_id)[1] - db.count_jobs(user_id, "video")


def buy_keyboard(products: tuple[str, ...] = ("pack", "bundle")) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=f"{product_name(p)} · {som(price(p))}", callback_data=f"buy:{p}")]
            for p in products
        ]
    )


def card_display(card: str) -> str:
    digits = card.replace(" ", "")
    return " ".join(digits[i : i + 4] for i in range(0, len(digits), 4))


@router.message(CommandStart())
async def start(message: Message, command: CommandObject) -> None:
    source = (command.args or "")[:32] or None
    db.touch_user(message.from_user.id, message.from_user.username, message.from_user.first_name, source)
    examples = sorted(p for p in EXAMPLES.glob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png"})[:10]
    if len(examples) >= 2:
        await message.answer_media_group([InputMediaPhoto(media=FSInputFile(p)) for p in examples])
    await message.answer(
        WELCOME.format(pack=som(settings.price_pack), video=som(settings.price_video)),
        reply_markup=buy_keyboard(),
    )


@router.callback_query(F.data.startswith("buy:"))
async def buy(callback: CallbackQuery) -> None:
    product = callback.data.split(":", 1)[1]
    await callback.answer()
    if product not in PRODUCTS:
        return
    if not settings.pay_card:
        await callback.message.answer(NO_CARD.format(contact=settings.contact))
        return
    db.touch_user(callback.from_user.id, callback.from_user.username, callback.from_user.first_name)
    db.set_pending(callback.from_user.id, product)
    holder = f"\n{settings.pay_card_name}" if settings.pay_card_name else ""
    await callback.message.answer(
        HOW_TO_PAY.format(
            name=product_name(product), amount=som(price(product)), card=card_display(settings.pay_card), holder=holder
        )
    )


async def take_receipt(message: Message, bot: Bot, product: str) -> None:
    user = message.from_user
    payment_id = db.add_payment(user.id, product, price(product))
    db.set_pending(user.id, None)
    who = f"@{user.username}" if user.username else (user.first_name or "")
    text = (
        f"<b>To'lov #{payment_id}</b>\n{who} (<code>{user.id}</code>)\n"
        f"{product_name(product)}\nKutilgan summa: <b>{som(price(product))}</b>"
    )
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="Tasdiqlash", callback_data=f"pay:ok:{payment_id}"),
                InlineKeyboardButton(text="Rad etish", callback_data=f"pay:no:{payment_id}"),
            ]
        ]
    )
    for admin in settings.admin_ids:
        try:
            await message.copy_to(admin)
            await bot.send_message(admin, text, reply_markup=keyboard)
        except Exception:
            log.exception("could not notify admin %s", admin)
    await message.answer(RECEIPT_THANKS)


@router.callback_query(F.data.startswith("pay:"))
async def decide(callback: CallbackQuery, bot: Bot) -> None:
    if not is_admin(callback.from_user.id):
        await callback.answer()
        return
    _, verdict, raw_id = callback.data.split(":")
    payment = db.decide_payment(int(raw_id), approve=verdict == "ok")
    if payment is None:
        await callback.answer("Allaqachon hal qilingan / Already decided", show_alert=True)
        return
    if verdict == "ok":
        packs, videos = PRODUCTS[payment["product"]]
        db.add_credits(payment["user_id"], packs, videos)
        await bot.send_message(payment["user_id"], CONFIRMED)
        mark = "Tasdiqlandi"
    else:
        await bot.send_message(payment["user_id"], REJECTED.format(contact=settings.contact))
        mark = "Rad etildi"
    await callback.answer(mark)
    await callback.message.edit_text(f"{callback.message.html_text}\n\n<b>{mark}</b>")


@router.message(F.document)
async def document(message: Message, bot: Bot) -> None:
    product = db.pending(message.from_user.id)
    if product:
        await take_receipt(message, bot, product)
    else:
        await message.answer(SEND_PHOTO)


@router.message(F.photo)
async def photo(message: Message, bot: Bot) -> None:
    user = message.from_user
    db.touch_user(user.id, user.username, user.first_name)
    product = db.pending(user.id)
    if product:
        await take_receipt(message, bot, product)
        return
    if not is_admin(user.id) and packs_left(user.id) <= 0:
        await message.answer(NEED_PAY, reply_markup=buy_keyboard())
        return
    await make_pack(message, bot)


async def make_pack(message: Message, bot: Bot) -> None:
    user = message.from_user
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
            "Shu rasmdan video ham kerakmi? / Сделать видео из этого фото?",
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
    await callback.answer()
    if pack is None or pack["user_id"] != user.id or not pack["result_url"]:
        return
    if not is_admin(user.id) and videos_left(user.id) <= 0:
        await callback.message.answer(NEED_PAY, reply_markup=buy_keyboard(("video",)))
        return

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
        f"Users: {s['users']} (new 24h: {s['users_24h']}, from website: {s['from_site']})\n"
        f"Made content: {s['active_users']}\n"
        f"Packs: {s['packs']} · Videos: {s['videos']} · Failed: {s['failed']}\n"
        f"Payments: {s['paid']} from {s['payers']} people · {som(s['revenue'])}\n"
        f"Waiting for confirmation: {s['pending']}"
    )


@router.message(Command("give"))
async def give(message: Message, command: CommandObject) -> None:
    if not is_admin(message.from_user.id):
        return
    try:
        parts = [int(x) for x in (command.args or "").split()]
        user_id, packs = parts[0], parts[1]
        videos = parts[2] if len(parts) > 2 else 0
    except (ValueError, IndexError):
        await message.answer("Usage: /give <user_id> <packs> [videos]")
        return
    db.add_credits(user_id, packs, videos)
    await message.answer(f"Added {packs} packs and {videos} videos to {user_id}.")


@router.message(Command("id"))
async def my_id(message: Message) -> None:
    await message.answer(f"<code>{message.from_user.id}</code>")


@router.message()
async def fallback(message: Message) -> None:
    if packs_left(message.from_user.id) > 0 or is_admin(message.from_user.id):
        await message.answer(SEND_PHOTO)
    else:
        await message.answer(NEED_PAY, reply_markup=buy_keyboard())


async def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    if not settings.bot_token:
        raise SystemExit("BOT_TOKEN is missing in .env")
    bot = Bot(settings.bot_token, default=DefaultBotProperties(parse_mode="HTML"))
    dp = Dispatcher()
    dp.include_router(router)
    await dp.start_polling(bot)
