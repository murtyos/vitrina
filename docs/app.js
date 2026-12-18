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
  s2: "Оплатите картой",
  s2d: "Бот покажет номер карты. Отправьте скриншот чека.",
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
  p_note: "Если фото не получились, оплаченный пакет сохраняется, и можно попробовать снова.",
  faq_h: "Вопросы",
  q1: "Какое нужно фото?",
  a1: "Обычное фото с телефона. Главное, чтобы товар было видно целиком.",
  q2: "Товар не изменится?",
  a2: "Бот сохраняет форму, цвет и надписи товара и меняет только фон и свет. Перед публикацией всё равно проверьте результат.",
  q3: "Как быстро подтверждают оплату?",
  a3: "Обычно за несколько минут. Пока чек проверяет человек.",
  q4: "Бот сам пишет цену?",
  a4: "Нет. Если напишете цену в подписи к фото, она попадёт в пост. Бот не придумывает цену сам.",
  contact: "По вопросам:",
};

const nodes = [...document.querySelectorAll("[data-i18n]")];
const UZ = {};
nodes.forEach((n) => { UZ[n.dataset.i18n] = n.innerHTML; });
const phone = document.querySelector("[data-i18n-aria]");
UZ[phone.dataset.i18nAria] = phone.getAttribute("aria-label");

function setLang(lang) {
  const dict = lang === "ru" ? RU : UZ;
  nodes.forEach((n) => { if (dict[n.dataset.i18n]) n.innerHTML = dict[n.dataset.i18n]; });
  phone.setAttribute("aria-label", dict[phone.dataset.i18nAria]);
  document.documentElement.lang = lang;
  document.querySelectorAll("[data-lang]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.lang === lang)));
  try { localStorage.setItem("lang", lang); } catch {}
}

document.querySelectorAll("[data-lang]").forEach((b) => b.addEventListener("click", () => setLang(b.dataset.lang)));

let saved = null;
try { saved = localStorage.getItem("lang"); } catch {}
const initial = saved || ((navigator.language || "").toLowerCase().startsWith("ru") ? "ru" : "uz");
if (initial === "ru") setLang("ru");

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
