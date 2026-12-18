import asyncio
import io
import logging
from pathlib import Path

import httpx
from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import (
    BotCommand,
    BufferedInputFile,
    CallbackQuery,
    FSInputFile,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InputMediaPhoto,
    LabeledPrice,
    PreCheckoutQuery,
    Message,
)

from . import prompts
from .captions import write_captions
from .config import settings
from .db import DB
from .higgsfield import Higgsfield, HiggsfieldError
from .texts import CHOOSE, COMMANDS, LANGS, guess, t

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


def stars(product: str) -> int:
    packs, videos = PRODUCTS[product]
    return packs * settings.stars_pack + videos * settings.stars_video


def som(n: int, lang: str | None = None) -> str:
    unit = {"ru": "сум", "en": "UZS"}.get(lang or "", "so'm")
    return f"{n:,}".replace(",", " ") + f" {unit}"


def product_name(product: str, lang: str | None) -> str:
    return t(lang, f"p_{product}")


def lang_of(user) -> str:
    return db.lang(user.id) or guess(user.language_code)


def lang_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=name, callback_data=f"lang:{code}") for code, name in LANGS.items()]]
    )


def is_admin(user_id: int) -> bool:
    return user_id in settings.admin_ids


def packs_left(user_id: int) -> int:
    return settings.free_packs + db.credits(user_id)[0] - db.count_jobs(user_id, "pack")


def videos_left(user_id: int) -> int:
    return settings.free_videos + db.credits(user_id)[1] - db.count_jobs(user_id, "video")


def buy_keyboard(lang: str, products: tuple[str, ...] = ("pack", "bundle")) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=f"{product_name(p, lang)}: {som(price(p), lang)}", callback_data=f"buy:{p}")]
            for p in products
        ]
    )


def card_display(card: str) -> str:
    digits = card.replace(" ", "")
    return " ".join(digits[i : i + 4] for i in range(0, len(digits), 4))


@router.message(CommandStart())
async def start(message: Message, command: CommandObject) -> None:
    user = message.from_user
    source = (command.args or "")[:32] or None
    db.touch_user(user.id, user.username, user.first_name, source)
    if db.lang(user.id) is None:
        await message.answer(CHOOSE, reply_markup=lang_keyboard())
        return
    await welcome(message, db.lang(user.id))


async def welcome(message: Message, lang: str) -> None:
    examples = sorted(p for p in EXAMPLES.glob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png"})[:10]
    if len(examples) >= 2:
        await message.answer_media_group([InputMediaPhoto(media=FSInputFile(p)) for p in examples])
    await message.answer(
        t(lang, "welcome", pack=som(settings.price_pack, lang), video=som(settings.price_video, lang)),
        reply_markup=buy_keyboard(lang),
    )


@router.message(Command("language"))
async def language(message: Message) -> None:
    db.touch_user(message.from_user.id, message.from_user.username, message.from_user.first_name)
    await message.answer(CHOOSE, reply_markup=lang_keyboard())


@router.callback_query(F.data.startswith("lang:"))
async def set_language(callback: CallbackQuery) -> None:
    lang = callback.data.split(":", 1)[1]
    await callback.answer()
    if lang not in LANGS:
        return
    first_time = db.lang(callback.from_user.id) is None
    db.touch_user(callback.from_user.id, callback.from_user.username, callback.from_user.first_name)
    db.set_lang(callback.from_user.id, lang)
    await callback.message.edit_text(t(lang, "lang_set"))
    if first_time:
        await welcome(callback.message, lang)


@router.callback_query(F.data.startswith("buy:"))
async def buy(callback: CallbackQuery) -> None:
    product = callback.data.split(":", 1)[1]
    await callback.answer()
    if product not in PRODUCTS:
        return
    lang = lang_of(callback.from_user)
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t(lang, "by_stars", stars=stars(product)), callback_data=f"stars:{product}")],
            [InlineKeyboardButton(text=t(lang, "by_card", amount=som(price(product), lang)), callback_data=f"card:{product}")],
        ]
    )
    await callback.message.answer(t(lang, "pay_method", name=product_name(product, lang)), reply_markup=keyboard)


@router.callback_query(F.data.startswith("stars:"))
async def pay_stars(callback: CallbackQuery) -> None:
    product = callback.data.split(":", 1)[1]
    await callback.answer()
    if product not in PRODUCTS:
        return
    lang = lang_of(callback.from_user)
    name = product_name(product, lang)
    await callback.message.answer_invoice(
        title=f"Vitrina: {name}"[:32],
        description=t(lang, "invoice_desc"),
        payload=product,
        currency="XTR",
        prices=[LabeledPrice(label=name, amount=stars(product))],
        provider_token="",
    )


@router.pre_checkout_query()
async def pre_checkout(query: PreCheckoutQuery) -> None:
    ok = query.invoice_payload in PRODUCTS and query.total_amount == stars(query.invoice_payload)
    await query.answer(ok=ok, error_message=None if ok else "Price changed, open /start again.")


@router.message(F.successful_payment)
async def paid_with_stars(message: Message, bot: Bot) -> None:
    payment = message.successful_payment
    user = message.from_user
    product = payment.invoice_payload
    db.touch_user(user.id, user.username, user.first_name)
    payment_id = db.add_star_payment(user.id, product, payment.total_amount, payment.telegram_payment_charge_id)
    if payment_id is None:
        return
    packs, videos = PRODUCTS[product]
    db.add_credits(user.id, packs, videos)
    db.set_pending(user.id, None)
    await message.answer(t(lang_of(user), "confirmed"))
    who = f"@{user.username}" if user.username else (user.first_name or "")
    for admin in settings.admin_ids:
        try:
            await bot.send_message(
                admin,
                f"<b>Stars to'lov #{payment_id}</b>\n{who} (<code>{user.id}</code>)\n"
                f"{product_name(product, 'uz')}: {payment.total_amount} Stars\nQaytarish: /refund {payment_id}",
            )
        except Exception:
            log.exception("could not notify admin %s", admin)


@router.callback_query(F.data.startswith("card:"))
async def pay_card(callback: CallbackQuery) -> None:
    product = callback.data.split(":", 1)[1]
    await callback.answer()
    if product not in PRODUCTS:
        return
    lang = lang_of(callback.from_user)
    if not settings.pay_card:
        await callback.message.answer(t(lang, "no_card", contact=settings.contact))
        return
    db.touch_user(callback.from_user.id, callback.from_user.username, callback.from_user.first_name)
    db.set_pending(callback.from_user.id, product)
    holder = f"\n{settings.pay_card_name}" if settings.pay_card_name else ""
    await callback.message.answer(
        t(
            lang,
            "how_to_pay",
            name=product_name(product, lang),
            amount=som(price(product), lang),
            card=card_display(settings.pay_card),
            holder=holder,
        )
    )


async def take_receipt(message: Message, bot: Bot, product: str) -> None:
    user = message.from_user
    payment_id = db.add_payment(user.id, product, price(product))
    db.set_pending(user.id, None)
    who = f"@{user.username}" if user.username else (user.first_name or "")
    text = (
        f"<b>To'lov #{payment_id}</b>\n{who} (<code>{user.id}</code>)\n"
        f"{product_name(product, 'uz')}\nKutilgan summa: <b>{som(price(product))}</b>"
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
    await message.answer(t(lang_of(user), "receipt_thanks"))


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
        await bot.send_message(payment["user_id"], t(db.lang(payment["user_id"]), "confirmed"))
        mark = "Tasdiqlandi"
    else:
        await bot.send_message(payment["user_id"], t(db.lang(payment["user_id"]), "rejected", contact=settings.contact))
        mark = "Rad etildi"
    await callback.answer(mark)
    await callback.message.edit_text(f"{callback.message.html_text}\n\n<b>{mark}</b>")


@router.message(F.document)
async def document(message: Message, bot: Bot) -> None:
    product = db.pending(message.from_user.id)
    if product:
        await take_receipt(message, bot, product)
    else:
        await message.answer(t(lang_of(message.from_user), "send_photo"))


@router.message(F.photo)
async def photo(message: Message, bot: Bot) -> None:
    user = message.from_user
    db.touch_user(user.id, user.username, user.first_name)
    product = db.pending(user.id)
    if product:
        await take_receipt(message, bot, product)
        return
    if not is_admin(user.id) and packs_left(user.id) <= 0:
        lang = lang_of(user)
        await message.answer(t(lang, "need_pay"), reply_markup=buy_keyboard(lang))
        return
    await make_pack(message, bot)


async def make_pack(message: Message, bot: Bot) -> None:
    user = message.from_user
    lang = lang_of(user)
    status = await message.answer(t(lang, "working"))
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
            t(lang, "ask_video"),
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[[InlineKeyboardButton(text=t(lang, "video_btn"), callback_data=f"video:{job_id}")]]
            ),
        )
    except Exception as e:
        log.exception("pack failed")
        db.finish_job(job_id, error=repr(e)[:500])
        await message.answer(t(lang, "failed"))
    finally:
        await status.delete()


@router.callback_query(F.data.startswith("video:"))
async def video(callback: CallbackQuery) -> None:
    user = callback.from_user
    pack = db.job(int(callback.data.split(":", 1)[1]))
    await callback.answer()
    if pack is None or pack["user_id"] != user.id or not pack["result_url"]:
        return
    lang = lang_of(user)
    if not is_admin(user.id) and videos_left(user.id) <= 0:
        await callback.message.answer(t(lang, "need_pay"), reply_markup=buy_keyboard(lang, ("video",)))
        return

    await callback.message.edit_reply_markup(reply_markup=None)
    status = await callback.message.answer(t(lang, "video_working"))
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
        await callback.message.answer(t(lang, "failed"))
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
        f"Payments: {s['paid']} from {s['payers']} people · {som(s['revenue'])} + {s['stars']} Stars\n"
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


@router.message(Command("refund"))
async def refund(message: Message, command: CommandObject, bot: Bot) -> None:
    if not is_admin(message.from_user.id):
        return
    try:
        payment_id = int(command.args or "")
    except ValueError:
        await message.answer("Usage: /refund <payment_id>")
        return
    payment = db.refund(payment_id)
    if payment is None:
        await message.answer("Not a confirmed Stars payment (or already refunded).")
        return
    try:
        await bot.refund_star_payment(payment["user_id"], payment["charge_id"])
    except Exception as e:
        db.conn.execute("UPDATE payments SET status = 'confirmed' WHERE id = ?", (payment_id,))
        db.conn.commit()
        await message.answer(f"Telegram refused the refund: {e}")
        return
    packs, videos = PRODUCTS[payment["product"]]
    db.add_credits(payment["user_id"], -packs, -videos)
    await bot.send_message(payment["user_id"], t(db.lang(payment["user_id"]), "refunded"))
    await message.answer(f"Refunded {payment['amount']} Stars for payment #{payment_id}.")


@router.message(Command("id"))
async def my_id(message: Message) -> None:
    await message.answer(f"<code>{message.from_user.id}</code>")


@router.message()
async def fallback(message: Message) -> None:
    lang = lang_of(message.from_user)
    if packs_left(message.from_user.id) > 0 or is_admin(message.from_user.id):
        await message.answer(t(lang, "send_photo"))
    else:
        await message.answer(t(lang, "need_pay"), reply_markup=buy_keyboard(lang))


async def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    if not settings.bot_token:
        raise SystemExit("BOT_TOKEN is missing in .env")
    bot = Bot(settings.bot_token, default=DefaultBotProperties(parse_mode="HTML"))
    dp = Dispatcher()
    dp.include_router(router)
    for code, names in COMMANDS.items():
        commands = [BotCommand(command=c, description=d) for c, d in names.items()]
        await bot.set_my_commands(commands, language_code=None if code == "uz" else code)
    await dp.start_polling(bot)
