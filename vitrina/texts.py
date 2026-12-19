LANGS = {"uz": "O'zbekcha", "ru": "Русский", "en": "English"}
DEFAULT = "uz"

CHOOSE = "Tilni tanlang\nВыберите язык\nChoose your language"

T: dict[str, dict[str, str]] = {
    "welcome": {
        "uz": "Assalomu alaykum! Men <b>Vitrina</b>.\n"
        "Mahsulotingizning oddiy rasmidan 3 ta reklama surati va o'zbek hamda rus tilida tayyor post "
        "qilib beraman. Xohlasangiz, 5 soniyalik video ham.\n\n"
        "<b>Narxlar</b>\n• 3 ta surat + post: {pack}\n• Video qo'shish: +{video}",
        "ru": "Здравствуйте! Я <b>Vitrina</b>.\n"
        "Из обычного фото товара делаю 3 рекламных фото и готовый пост на узбекском и русском. "
        "По желанию ещё 5-секундное видео.\n\n"
        "<b>Цены</b>\n• 3 фото + пост: {pack}\n• Добавить видео: +{video}",
        "en": "Hi! I'm <b>Vitrina</b>.\n"
        "Send a plain photo of your product and get 3 ad photos plus a ready sales post in Uzbek and "
        "Russian. Add a 5-second video if you like.\n\n"
        "<b>Prices</b>\n• 3 photos + post: {pack}\n• Add a video: +{video}",
    },
    "lang_set": {
        "uz": "Til: O'zbekcha. O'zgartirish uchun /language",
        "ru": "Язык: русский. Сменить: /language",
        "en": "Language: English. To change it: /language",
    },
    "m_photo": {"uz": "Rasm yuborish", "ru": "Отправить фото", "en": "Send a photo"},
    "m_prices": {"uz": "Narxlar", "ru": "Цены", "en": "Prices"},
    "m_channel": {"uz": "Kanalni ulash", "ru": "Подключить канал", "en": "Connect channel"},
    "m_custom": {"uz": "Maxsus buyurtma", "ru": "Индивидуальный заказ", "en": "Custom order"},
    "custom": {
        "uz": "<b>Maxsus buyurtma</b>\n"
        "Ko'p mahsulot, Uzum va Wildberries uchun infografikali kartochkalar, uzunroq video "
        "yoki brendingiz uslubidagi rasmlar kerakmi? Narx va muddatni kelishib olamiz.\n\n"
        "Yozing: @murtyos",
        "ru": "<b>Индивидуальный заказ</b>\n"
        "Много товаров, карточки с инфографикой для Uzum и Wildberries, видео подлиннее "
        "или фото в стиле вашего бренда? Обсудим цену и сроки.\n\n"
        "Пишите: @murtyos",
        "en": "<b>Custom order</b>\n"
        "Many products, infographic cards for Uzum and Wildberries, longer videos "
        "or photos in your brand's style? Let's agree on price and timing.\n\n"
        "Message: @murtyos",
    },
    "custom_btn": {"uz": "@murtyos ga yozish", "ru": "Написать @murtyos", "en": "Message @murtyos"},
    "m_lang": {"uz": "Til", "ru": "Язык", "en": "Language"},
    "p_pack": {"uz": "3 ta surat + post", "ru": "3 фото + пост", "en": "3 photos + post"},
    "p_bundle": {"uz": "Surat, post va video", "ru": "Фото, пост и видео", "en": "Photos, post and video"},
    "p_video": {"uz": "Video", "ru": "Видео", "en": "Video"},
    "pay_method": {
        "uz": "<b>{name}</b>\nQanday to'laysiz?\n\nTelegram Stars bilan to'lov darhol tasdiqlanadi.",
        "ru": "<b>{name}</b>\nКак будете платить?\n\nОплата через Telegram Stars подтверждается сразу.",
        "en": "<b>{name}</b>\nHow would you like to pay?\n\nTelegram Stars payments are confirmed instantly.",
    },
    "by_stars": {"uz": "Telegram Stars: {stars} ⭐", "ru": "Telegram Stars: {stars} ⭐", "en": "Telegram Stars: {stars} ⭐"},
    "by_card": {"uz": "Karta orqali: {amount}", "ru": "Переводом на карту: {amount}", "en": "Card transfer: {amount}"},
    "invoice_desc": {
        "uz": "Mahsulot rasmingizdan reklama suratlari. To'lovdan so'ng mahsulot rasmini yuborasiz.",
        "ru": "Рекламные фото из снимка вашего товара. После оплаты отправьте фото товара.",
        "en": "Ad photos made from your product photo. After paying, send your product photo.",
    },
    "how_to_pay": {
        "uz": "<b>{name}</b>\nSumma: <b>{amount}</b>\n\n"
        "1. Shu kartaga o'tkazing:\n<code>{card}</code>{holder}\n"
        "2. To'lov chekining skrinshotini shu yerga yuboring.\n\n"
        "Tasdiqlangach, mahsulot rasmini yuborasiz.",
        "ru": "<b>{name}</b>\nСумма: <b>{amount}</b>\n\n"
        "1. Переведите на карту:\n<code>{card}</code>{holder}\n"
        "2. Отправьте сюда скриншот чека.\n\n"
        "После подтверждения отправите фото товара.",
        "en": "<b>{name}</b>\nAmount: <b>{amount}</b>\n\n"
        "1. Transfer to this card:\n<code>{card}</code>{holder}\n"
        "2. Send a screenshot of the receipt here.\n\n"
        "Once it's confirmed, you send your product photo.",
    },
    "no_card": {
        "uz": "To'lov hozircha yopiq. Yozing: @{contact}",
        "ru": "Оплата пока недоступна. Напишите: @{contact}",
        "en": "Payment isn't open yet. Message @{contact}",
    },
    "receipt_thanks": {
        "uz": "Chek qabul qilindi. Buyurtma raqami: <b>#{id}</b>\n\nOdatda 15 daqiqa ichida tasdiqlaymiz (har kuni 9:00 dan 23:00 gacha). Tasdiqlangach, sizga xabar keladi.\n\nKechiksa yoki savol bo'lsa, buyurtma raqami bilan yozing: @{contact}",
        "ru": "Чек получен. Номер заказа: <b>#{id}</b>\n\nОбычно подтверждаем в течение 15 минут (ежедневно с 9:00 до 23:00). После подтверждения вам придёт сообщение.\n\nЕсли задерживается или есть вопрос, напишите с номером заказа: @{contact}",
        "en": "Receipt received. Order number: <b>#{id}</b>\n\nWe usually confirm within 15 minutes (daily, 9:00 to 23:00). You'll get a message once it's confirmed.\n\nIf it takes longer or you have a question, message @{contact} with your order number.",
    },
    "confirmed": {
        "uz": "To'lov tasdiqlandi! Endi mahsulot rasmini yuboring.\n"
        "Maslahat: rasm ostiga mahsulot nomi va narxini yozing.",
        "ru": "Оплата подтверждена! Теперь отправьте фото товара.\nСовет: в подписи укажите название и цену.",
        "en": "Payment confirmed! Now send your product photo.\nTip: add the product name and price as the caption.",
    },
    "refunded": {
        "uz": "Stars qaytarildi.",
        "ru": "Stars возвращены.",
        "en": "Your Stars were refunded.",
    },
    "rejected": {
        "uz": "To'lovni tasdiqlay olmadik. Savol bo'lsa: @{contact}",
        "ru": "Не удалось подтвердить оплату. Вопросы: @{contact}",
        "en": "We couldn't confirm the payment. Questions: @{contact}",
    },
    "need_pay": {
        "uz": "Avval paket sotib oling.",
        "ru": "Сначала купите пакет.",
        "en": "Buy a pack first.",
    },
    "working": {
        "uz": "Tayyorlanmoqda, taxminan 1 daqiqa...",
        "ru": "Готовим, примерно 1 минуту...",
        "en": "Working on it, about 1 minute...",
    },
    "video_working": {
        "uz": "Video tayyorlanmoqda, 2-4 daqiqa...",
        "ru": "Готовим видео, 2-4 минуты...",
        "en": "Making the video, 2-4 minutes...",
    },
    "failed": {
        "uz": "Rasmlarni yasab bo'lmadi. Paketingiz saqlanib qoldi, rasmni qayta yuboring.",
        "ru": "Не получилось сделать фото. Пакет сохранён, отправьте фото ещё раз.",
        "en": "Couldn't make the photos. Your pack is kept, so send the photo again.",
    },
    "ask_note": {
        "uz": "Mahsulot haqida bir qator yozing: nima u, narxi, o'lcham yoki rangi.\nMasalan: <i>Suv 0,5 l, 5000 so'm, Toshkent bo'ylab yetkazib beramiz</i>",
        "ru": "Напишите одну строку о товаре: что это, цена, размер или цвет.\nНапример: <i>Вода 0,5 л, 5000 сум, доставка по Ташкенту</i>",
        "en": "Write one line about the product: what it is, the price, size or color.\nFor example: <i>Water 0.5 l, 5000 so'm, delivery across Tashkent</i>",
    },
    "skip_btn": {"uz": "O'tkazib yuborish", "ru": "Пропустить", "en": "Skip"},
    "need_receipt": {
        "uz": "To'lov chekining <b>skrinshotini</b> (rasmini) yuboring. Matn emas, rasm kerak.\n\nFikringiz o'zgargan bo'lsa: /start",
        "ru": "Отправьте <b>скриншот</b> чека об оплате. Нужна картинка, не текст.\n\nЕсли передумали: /start",
        "en": "Send a <b>screenshot</b> of the payment receipt. It has to be a picture, not text.\n\nChanged your mind? /start",
    },
    "send_photo": {
        "uz": "Mahsulot rasmini yuboring.",
        "ru": "Отправьте фото товара.",
        "en": "Send a photo of your product.",
    },
    "ask_video": {
        "uz": "Shu rasmdan video ham kerakmi?",
        "ru": "Сделать видео из этого фото?",
        "en": "Make a video from this photo?",
    },
    "video_btn": {"uz": "Video yasash", "ru": "Сделать видео", "en": "Make video"},
    "post_btn": {"uz": "Kanalga joylash", "ru": "Опубликовать в канал", "en": "Post to my channel"},
    "channel_help": {
        "uz": "Postlarni kanalingizga bir tugma bilan joylash uchun:\n"
        "1. Meni kanalingizga admin qiling (post joylash huquqi bilan).\n"
        "2. Kanalingizdan istalgan postni menga forward qiling yoki yozing: /channel @kanal_nomi",
        "ru": "Чтобы публиковать посты в канал одной кнопкой:\n"
        "1. Сделайте меня админом канала (с правом публикации).\n"
        "2. Перешлите мне любой пост из канала или напишите: /channel @имя_канала",
        "en": "To post to your channel with one tap:\n"
        "1. Make me an admin of your channel (allowed to post messages).\n"
        "2. Forward me any post from the channel, or send: /channel @channel_name",
    },
    "channel_set": {
        "uz": "Tayyor! Postlar endi <b>{title}</b> kanaliga joylanadi.",
        "ru": "Готово! Посты будут публиковаться в канал <b>{title}</b>.",
        "en": "Done! Posts will go to <b>{title}</b>.",
    },
    "channel_no_bot": {
        "uz": "Men bu kanalda admin emasman yoki post joylay olmayman. Avval meni admin qiling.",
        "ru": "Я не админ этого канала или не могу публиковать. Сначала сделайте меня админом.",
        "en": "I'm not an admin there or can't post. Make me an admin first.",
    },
    "channel_not_yours": {
        "uz": "Siz bu kanalning admini emassiz.",
        "ru": "Вы не админ этого канала.",
        "en": "You're not an admin of that channel.",
    },
    "posted": {"uz": "Kanalga joylandi.", "ru": "Опубликовано в канал.", "en": "Posted to your channel."},
    "post_failed": {
        "uz": "Joylab bo'lmadi. Men hali ham kanalda adminmanmi? Tekshiring: /channel",
        "ru": "Не получилось опубликовать. Я всё ещё админ канала? Проверьте: /channel",
        "en": "Couldn't post. Am I still an admin of the channel? Check: /channel",
    },
}

COMMANDS = {
    "uz": {"start": "Boshlash", "language": "Tilni o'zgartirish", "channel": "Kanalni ulash", "clear": "Hammasini tozalash"},
    "ru": {"start": "Начать", "language": "Сменить язык", "channel": "Подключить канал", "clear": "Сбросить всё"},
    "en": {"start": "Start", "language": "Change language", "channel": "Connect your channel", "clear": "Reset everything"},
}


def guess(language_code: str | None) -> str:
    code = (language_code or "").split("-")[0]
    return code if code in LANGS else DEFAULT


def t(lang: str | None, key: str, **kw: object) -> str:
    text = T[key].get(lang or DEFAULT) or T[key][DEFAULT]
    return text.format(**kw) if kw else text
