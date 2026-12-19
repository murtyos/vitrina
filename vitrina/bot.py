import asyncio
import io
import json
import logging
from pathlib import Path

import httpx
from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.exceptions import TelegramAPIError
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
    MessageOriginChannel,
    KeyboardButton,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)

from . import prompts
from .captions import write_captions
from .config import settings
from .db import DB
from .higgsfield import Higgsfield, HiggsfieldError
from .texts import CHOOSE, COMMANDS, LANGS, T, guess, t

log = logging.getLogger("vitrina")
router = Router()
db = DB(settings.db_path)
http = httpx.AsyncClient(timeout=60)
hf = Higgsfield(settings.hf_key_id, settings.hf_key_secret, http)
EXAMPLES = Path("examples")
WAITING_NOTE: dict[int, str] = {}  # user id -> photo file_id waiting for a description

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


def lang_keyboard(then_welcome: bool = False) -> InlineKeyboardMarkup:
    suffix = ":start" if then_welcome else ""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=name, callback_data=f"lang:{code}{suffix}") for code, name in LANGS.items()]
        ]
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


CLEAR_DEPTH = 1000
MENU = ("m_photo", "m_prices", "m_channel", "m_lang", "m_custom")
CONTACT_URL = "https://t.me/murtyos"


def labels(key: str) -> set[str]:
    return {T[key][code] for code in LANGS}


def menu_keyboard(lang: str) -> ReplyKeyboardMarkup:
    b = {k: KeyboardButton(text=t(lang, k)) for k in MENU}
    return ReplyKeyboardMarkup(
        keyboard=[[b["m_photo"], b["m_prices"]], [b["m_channel"], b["m_lang"]], [b["m_custom"]]],
        resize_keyboard=True,
        is_persistent=True,
    )


@router.message(CommandStart())
async def start(message: Message, command: CommandObject) -> None:
    user = message.from_user
    source = (command.args or "")[:32] or None
    db.touch_user(user.id, user.username, user.first_name, source)
    db.set_pending(user.id, None)
    WAITING_NOTE.pop(user.id, None)
    await message.answer(CHOOSE, reply_markup=lang_keyboard(then_welcome=True))


@router.message(F.text.in_(labels("m_photo")))
async def menu_photo(message: Message) -> None:
    await fallback(message)


@router.message(F.text.in_(labels("m_prices")))
async def menu_prices(message: Message) -> None:
    await welcome(message, lang_of(message.from_user))


@router.message(F.text.in_(labels("m_channel")))
async def menu_channel(message: Message) -> None:
    await message.answer(t(lang_of(message.from_user), "channel_help"))


@router.message(F.text.in_(labels("m_custom")))
async def menu_custom(message: Message, bot: Bot) -> None:
    await custom_order(message, bot, message.from_user)


@router.callback_query(F.data == "custom")
async def custom_button(callback: CallbackQuery, bot: Bot) -> None:
    await callback.answer()
    await custom_order(callback.message, bot, callback.from_user)


async def custom_order(message: Message, bot: Bot, user) -> None:
    lang = lang_of(user)
    await message.answer(
        t(lang, "custom"),
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text=t(lang, "custom_btn"), url=CONTACT_URL)]]
        ),
    )
    who = f"@{user.username}" if user.username else (user.first_name or "")
    for admin in settings.admin_ids:
        if admin != user.id:
            await bot.send_message(admin, f"Maxsus buyurtma qiziqishi: {who} (<code>{user.id}</code>)")


@router.message(F.text.in_(labels("m_lang")))
async def menu_lang(message: Message) -> None:
    await language(message)


@router.message(Command("clear"))
async def clear(message: Message, bot: Bot) -> None:
    user = message.from_user
    db.touch_user(user.id, user.username, user.first_name)
    db.reset(user.id)
    WAITING_NOTE.pop(user.id, None)
    # Telegram lets a bot delete private-chat messages younger than 48 hours; missing ids are skipped.
    last = message.message_id
    for top in range(last, max(last - CLEAR_DEPTH, 0), -100):
        try:
            await bot.delete_messages(message.chat.id, list(range(max(top - 99, 1), top + 1)))
        except TelegramAPIError:
            log.warning("could not delete messages up to %s", top)
    # Removing the menu needs a carrier message; deleting it leaves an empty chat.
    carrier = await message.answer("...", reply_markup=ReplyKeyboardRemove())
    await carrier.delete()


async def welcome(message: Message, lang: str) -> None:
    examples = sorted(p for p in EXAMPLES.glob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png"})[:10]
    if len(examples) >= 2:
        await message.answer_media_group([InputMediaPhoto(media=FSInputFile(p)) for p in examples])
    await message.answer(
        t(lang, "welcome", pack=som(settings.price_pack, lang), video=som(settings.price_video, lang)),
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                *buy_keyboard(lang).inline_keyboard,
                [InlineKeyboardButton(text=t(lang, "m_custom"), callback_data="custom")],
            ]
        ),
    )


@router.message(Command("language"))
async def language(message: Message) -> None:
    db.touch_user(message.from_user.id, message.from_user.username, message.from_user.first_name)
    await message.answer(CHOOSE, reply_markup=lang_keyboard())


@router.callback_query(F.data.startswith("lang:"))
async def set_language(callback: CallbackQuery) -> None:
    _, lang, *rest = callback.data.split(":")
    await callback.answer()
    if lang not in LANGS:
        return
    db.touch_user(callback.from_user.id, callback.from_user.username, callback.from_user.first_name)
    db.set_lang(callback.from_user.id, lang)
    await callback.message.delete()
    await callback.message.answer(t(lang, "lang_set"), reply_markup=menu_keyboard(lang))
    if rest == ["start"]:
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
        f"<b>URGENT! TO'LOVNI TEKSHIRING #{payment_id}</b>\n\n"
        f"{who} (<code>{user.id}</code>)\n"
        f"{product_name(product, 'uz')}\nKutilgan summa: <b>{som(price(product))}</b>\n\n"
        "Bank ilovasida pul kelganini tekshiring, keyin tasdiqlang."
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
            await message.copy_to(admin, caption=text, reply_markup=keyboard)
        except Exception:
            log.exception("could not notify admin %s", admin)
    await message.answer(t(lang_of(user), "receipt_thanks", id=payment_id, contact=settings.contact))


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
    done = f"{callback.message.html_text}\n\n<b>{mark}</b>".replace("URGENT! ", "", 1)
    if callback.message.text:
        await callback.message.edit_text(done)
    else:
        await callback.message.edit_caption(caption=done)


@router.message(Command("channel"))
async def channel(message: Message, command: CommandObject, bot: Bot) -> None:
    if command.args:
        await connect_channel(message, bot, command.args.strip().split()[0])
    else:
        await message.answer(t(lang_of(message.from_user), "channel_help"))


@router.message(F.forward_origin.func(lambda o: isinstance(o, MessageOriginChannel)))
async def forwarded_from_channel(message: Message, bot: Bot) -> None:
    await connect_channel(message, bot, message.forward_origin.chat.id)


async def connect_channel(message: Message, bot: Bot, chat_ref: str | int) -> None:
    user = message.from_user
    lang = lang_of(user)
    try:
        chat = await bot.get_chat(chat_ref)
        me = await bot.get_chat_member(chat.id, bot.id)
        can_post = chat.type == "channel" and me.status == "administrator" and me.can_post_messages
        if not can_post:
            await message.answer(t(lang, "channel_no_bot"))
            return
        member = await bot.get_chat_member(chat.id, user.id)
    except TelegramAPIError:
        await message.answer(t(lang, "channel_no_bot"))
        return
    if member.status not in ("creator", "administrator"):
        await message.answer(t(lang, "channel_not_yours"))
        return
    db.set_channel(user.id, chat.id)
    await message.answer(t(lang, "channel_set", title=chat.title))


@router.callback_query(F.data.startswith("post:"))
async def post_to_channel(callback: CallbackQuery, bot: Bot) -> None:
    user = callback.from_user
    lang = lang_of(user)
    pack = db.job(int(callback.data.split(":", 1)[1]))
    await callback.answer()
    if pack is None or pack["user_id"] != user.id or not pack["post_media"]:
        return
    channel_id = db.channel(user.id)
    if not channel_id:
        await callback.message.answer(t(lang, "channel_help"))
        return
    photos = json.loads(pack["post_media"])
    text = pack["post_text"] or ""
    caption = text if len(text) <= 1024 else None
    try:
        if len(photos) == 1:
            await bot.send_photo(channel_id, photos[0], caption=caption, parse_mode=None)
        else:
            group = [
                InputMediaPhoto(media=fid, caption=caption if i == 0 else None, parse_mode=None)
                for i, fid in enumerate(photos)
            ]
            await bot.send_media_group(channel_id, group)
        if text and caption is None:
            await bot.send_message(channel_id, text, parse_mode=None)
    except TelegramAPIError:
        log.exception("post to channel failed")
        await callback.message.answer(t(lang, "post_failed"))
        return
    await callback.message.answer(t(lang, "posted"))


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
    lang = lang_of(user)
    if not is_admin(user.id) and packs_left(user.id) <= 0:
        await message.answer(t(lang, "need_pay"), reply_markup=buy_keyboard(lang))
        return
    if message.caption:
        await make_pack(message, bot, user, message.photo[-1].file_id, message.caption)
        return
    WAITING_NOTE[user.id] = message.photo[-1].file_id
    await message.answer(
        t(lang, "ask_note"),
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text=t(lang, "skip_btn"), callback_data="skip_note")]]
        ),
    )


@router.message(F.text, ~F.text.startswith("/"), F.from_user.id.func(lambda uid: uid in WAITING_NOTE))
async def got_note(message: Message, bot: Bot) -> None:
    file_id = WAITING_NOTE.pop(message.from_user.id)
    await make_pack(message, bot, message.from_user, file_id, message.text)


@router.callback_query(F.data == "skip_note")
async def skip_note(callback: CallbackQuery, bot: Bot) -> None:
    await callback.answer()
    file_id = WAITING_NOTE.pop(callback.from_user.id, None)
    await callback.message.edit_reply_markup(reply_markup=None)
    if file_id:
        await make_pack(callback.message, bot, callback.from_user, file_id, "")


async def make_pack(message: Message, bot: Bot, user, file_id: str, note: str) -> None:
    lang = lang_of(user)
    status = await message.answer(t(lang, "working"))
    buf = io.BytesIO()
    await bot.download(file_id, destination=buf)
    image = buf.getvalue()
    job_id = db.start_job(user.id, "pack")

    try:
        source_url = await hf.upload(image)
        image_tasks = [hf.edit_image(settings.image_model, source_url, p) for p in prompts.STYLES.values()]
        caption_task = (
            write_captions(http, settings.gemini_key, settings.gemini_model, image, note)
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
            sent = [await message.answer_photo(media[0].media)]
        else:
            sent = await message.answer_media_group(media)

        texts = [captions[k] for k in ("uz", "ru") if captions[k]] if isinstance(captions, dict) else []
        for text in texts:
            await message.answer(text, parse_mode=None)

        db.finish_job(job_id, result_url=urls[0])
        db.save_post(job_id, [m.photo[-1].file_id for m in sent], "\n\n".join(texts))
        await message.answer(
            t(lang, "ask_video"),
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(text=t(lang, "post_btn"), callback_data=f"post:{job_id}")],
                    [InlineKeyboardButton(text=t(lang, "video_btn"), callback_data=f"video:{job_id}")],
                ]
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

    await callback.message.edit_reply_markup(
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text=t(lang, "post_btn"), callback_data=f"post:{pack['id']}")]]
        )
    )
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
    if db.pending(message.from_user.id):
        await message.answer(t(lang, "need_receipt"))
        return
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
