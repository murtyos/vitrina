const RU = {
  open_short: "Открыть бота",
  h1: "Превратите фото с телефона в рекламу",
  lead: "Отправьте фото товара Telegram-боту. Через пару минут получите 3 рекламных фото и готовый пост на узбекском и русском.",
  open: "Открыть в Telegram",
  hint: "Пакет 10 000 сум. Регистрация не нужна.",
  chat_label: "Пример переписки с ботом",
  bot: "бот",
  msg_ph: "Сообщение",
  chat_note: "Риштанская пиала, 85&nbsp;000",
  chat_post: 'Риштанская пиала ручной работы. Каждый узор нарисован мастером вручную: и для дастархана, и в подарок. Цена 85 000 сум. Для заказа пишите в директ.<br><span class="tag">#риштан #пиала #handmade</span>',
  styles_h: "Одно фото, три подачи",
  t_before: "Исходник",
  t_studio: "Студия",
  t_life: "Жизненное",
  t_premium: "Премиум",
  d_before: "Обычное фото на телефон, на столе. Боту достаточно такого.",
  d_studio: "Чистый фон и мягкая тень. Для каталога и маркетплейса.",
  d_life: "Товар в домашней обстановке, при дневном свете. Для ленты Instagram.",
  d_premium: "Тёмный фон и направленный свет. Для товаров подороже.",
  illustration: "Здесь иллюстрации. Бот делает настоящие фото из вашего снимка.",
  steps_h: "Как это работает",
  s1: "Выберите пакет",
  s1d: "Нажмите /start в боте и выберите пакет.",
  s2: "Оплатите",
  s2d: "Через Telegram Stars мгновенно или переводом на карту: тогда отправите скриншот чека.",
  s3: "Отправьте фото товара",
  s3d: "После подтверждения оплаты отправьте любое фото: фон и свет не важны.",
  s4: "Получите фото и пост",
  s4d: "Придут 3 фото и пост на двух языках. По желанию ещё 5-секундное видео.",
  prices_h: "Цены",
  p1: "Пакет",
  som: "сум",
  p1d: "3 рекламных фото и пост на узбекском и русском.",
  p2: "Пакет и видео",
  p2d: "Всё из пакета и 5-секундное видео из фото.",
  p_note: "Можно платить через Telegram Stars или переводом на карту. Если фото не получились, оплаченный пакет сохраняется, и можно попробовать снова.",
  faq_h: "Вопросы",
  q1: "Какое нужно фото?",
  a1: "Обычное фото с телефона. Главное, чтобы товар было видно целиком.",
  q2: "Товар не изменится?",
  a2: "Бот сохраняет форму, цвет и надписи товара и меняет только фон и свет. Перед публикацией всё равно проверьте результат.",
  q3: "Как быстро подтверждают оплату?",
  a3: "Через Telegram Stars сразу. Переводом на карту обычно за несколько минут: чек проверяет человек.",
  q4: "Бот сам пишет цену?",
  a4: "Нет. Если напишете цену в подписи к фото, она попадёт в пост. Бот не придумывает цену сам.",
  contact: "По вопросам:",
};

const EN = {
  open_short: "Open the bot",
  h1: "Turn a phone photo into an ad",
  lead: "Send a photo of your product to the Telegram bot. In a couple of minutes you get 3 ad photos and a ready sales post in Uzbek and Russian.",
  open: "Open in Telegram",
  hint: "A pack is 10 000 so\u02bbm. No sign-up needed.",
  chat_label: "Example chat with the bot",
  bot: "bot",
  msg_ph: "Message",
  chat_note: "Rishtan bowl, 85&nbsp;000",
  chat_post: 'Handmade Rishtan bowl. Every pattern is painted by a master: right for the dastarkhan and as a gift. Price 85 000 so\u02bbm. DM us to order.<br><span class="tag">#rishtan #bowl #handmade</span>',
  styles_h: "One photo, three looks",
  t_before: "Original",
  t_studio: "Studio",
  t_life: "Lifestyle",
  t_premium: "Premium",
  d_before: "An ordinary phone photo on a table. That is all the bot needs.",
  d_studio: "Clean background and a soft shadow. For catalogs and marketplaces.",
  d_life: "The product at home, in daylight. For an Instagram feed.",
  d_premium: "Dark background and focused light. For pricier products.",
  illustration: "These are illustrations. The bot makes real photos from your picture.",
  steps_h: "How it works",
  s1: "Choose a pack",
  s1d: "Tap /start in the bot and choose a pack.",
  s2: "Pay",
  s2d: "Instantly with Telegram Stars, or by card transfer and then send a screenshot of the receipt.",
  s3: "Send a product photo",
  s3d: "Once the payment is confirmed, send any photo: background and light don't matter.",
  s4: "Get the photos and post",
  s4d: "You get 3 photos and a post in two languages. Add a 5-second video if you like.",
  prices_h: "Prices",
  p1: "Pack",
  som: "so\u02bbm",
  p1d: "3 ad photos and a post in Uzbek and Russian.",
  p2: "Pack and video",
  p2d: "Everything in the pack plus a 5-second video from the photo.",
  p_note: "Pay with Telegram Stars or by card transfer. If the photos don't come out, your paid pack is kept and you can try again.",
  faq_h: "Questions",
  q1: "What photo do I need?",
  a1: "An ordinary phone photo. The whole product just needs to be visible.",
  q2: "Will my product change?",
  a2: "The bot keeps the product's shape, color and lettering and changes only the background and light. Still check the result before you post it.",
  q3: "How fast is payment confirmed?",
  a3: "Instantly with Telegram Stars. By card transfer, usually within a few minutes: a person checks each receipt.",
  q4: "Does the bot write the price?",
  a4: "No. If you write the price in the photo caption, it goes into the post. The bot never makes up a price.",
  contact: "Questions:",
};

const nodes = [...document.querySelectorAll("[data-i18n]")];
const UZ = {};
nodes.forEach((n) => { UZ[n.dataset.i18n] = n.innerHTML; });
const phone = document.querySelector("[data-i18n-aria]");
UZ[phone.dataset.i18nAria] = phone.getAttribute("aria-label");

function setLang(lang) {
  const dict = { ru: RU, en: EN }[lang] || UZ;
  nodes.forEach((n) => { if (dict[n.dataset.i18n]) n.innerHTML = dict[n.dataset.i18n]; });
  phone.setAttribute("aria-label", dict[phone.dataset.i18nAria]);
  document.documentElement.lang = lang;
  document.querySelectorAll("[data-lang]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.lang === lang)));
  try { localStorage.setItem("lang", lang); } catch {}
}

document.querySelectorAll("[data-lang]").forEach((b) => b.addEventListener("click", () => setLang(b.dataset.lang)));

let saved = null;
try { saved = localStorage.getItem("lang"); } catch {}
const browser = (navigator.languages || [navigator.language || ""]).map((l) => l.toLowerCase().slice(0, 2));
const initial = saved || browser.find((l) => ["uz", "ru", "en"].includes(l)) || "uz";
if (initial !== "uz") setLang(initial);

const tabs = [...document.querySelectorAll('[role="tab"]')];
const pane = document.getElementById("pane");

function select(tab) {
  tabs.forEach((t) => {
    const on = t === tab;
    t.setAttribute("aria-selected", String(on));
    t.tabIndex = on ? 0 : -1;
  });
  pane.setAttribute("aria-labelledby", tab.id);
  pane.querySelectorAll("[data-scene]").forEach((el) => el.classList.toggle("on", el.dataset.scene === tab.dataset.scene));
}

tabs.forEach((t, i) => {
  t.addEventListener("click", () => select(t));
  t.addEventListener("keydown", (e) => {
    const step = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key];
    if (!step) return;
    e.preventDefault();
    const next = tabs[(i + step + tabs.length) % tabs.length];
    next.focus();
    select(next);
  });
});

// Real results: put examples/before.jpg, studio.jpg, life.jpg, premium.jpg in docs/ and set <body data-photos="on">.
if (document.body.dataset.photos === "on") {
  ["before", "studio", "life", "premium"].forEach((name) => {
    document.querySelectorAll(`svg:has(> use[href="#scene-${name}"])`).forEach((svg) => {
      const img = document.createElement("img");
      img.src = `examples/${name}.jpg`;
      img.alt = svg.getAttribute("aria-label") || "";
      img.className = svg.getAttribute("class") || "";
      if (svg.dataset.scene) img.dataset.scene = svg.dataset.scene;
      svg.replaceWith(img);
    });
  });
  document.querySelectorAll('[data-i18n="illustration"]').forEach((n) => n.remove());
}
