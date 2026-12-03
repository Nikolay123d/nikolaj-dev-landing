(() => {
  "use strict";
  if (document.querySelector(".nd-guide")) return;

  const pathname = window.location.pathname.replace(/\/index\.html$/, "").replace(/\/$/, "");
  const slug = pathname.split("/").pop();
  const cfg = window.demoConfigs?.[window.demoSlug];
  const guides = {
    "bakery-cafe": ["Пекарня / кафе · Zlatá Pec", "Посетитель видит меню, атмосферу и способы связи до визита. Подходит для пекарни, кофейни или небольшой сети.", [["menu", "Посмотреть меню"], ["gallery", "Открыть галерею"], ["order", "Раздел заявки"]]],
    "beauty-salon": ["Салон красоты · Mira Beauty", "Посетитель сравнивает процедуры и цены, затем переходит к записи. Подходит для салона, студии и частного мастера.", [["services", "Посмотреть услуги"], ["prices", "Сравнить цены"], ["booking", "Экран записи"]]],
    "czechtrip": ["Туры и экскурсии · CzechTrip", "Посетитель выбирает маршрут, знакомится с программой и смотрит, как устроено бронирование.", [["tours", "Открыть туры"], ["gallery", "Посмотреть галерею"], ["flow", "Как устроено бронирование"]]],
    "delivery-fleet": ["Курьерская доставка", "Посетитель выбирает тип доставки, знакомится с зонами и переходит к форме заказа. Есть отдельный раздел для курьеров.", [["services", "Посмотреть услуги"], ["zones", "Зоны и тарифы"], ["order", "Экран заказа"]]],
    "mini-shop": ["Мініінтернет-магазин · ZEVO", "Покупець може відкрити каталог, знайти товар і додати його в кошик, щоб пройти типовий сценарій покупки.", [["catalog", "Переглянути каталог"], ["offers", "Переглянути пропозиції"], ["template-info", "Про шаблон"]]],
    "real-estate": ["Недвижимость · Real Estate Prague", "Покупатель или собственник видит объекты и услуги риелтора, знакомится с процессом и открывает форму консультации.", [["listings", "Посмотреть объекты"], ["services", "Посмотреть услуги"], ["lead", "Экран консультации"]]],
    "rempro": ["Ремонт и стройка · РемПро", "Владелец квартиры изучает виды работ, открывает примеры в портфолио и доходит до формы запроса сметы.", [["services", "Посмотреть услуги"], ["portfolio", "Открыть портфолио"], ["contact", "Экран сметы"]]],
    "restaurant-cafe": ["Ресторан · Luma Bistro", "Гость знакомится с кухней и атмосферой ресторана, смотрит меню и переходит к экрану бронирования.", [["menu", "Посмотреть меню"], ["gallery", "Открыть галерею"], ["booking", "Экран бронирования"]]],
    "tedition-eu": ["Корпоративный сайт · Tedition EU", "Демонстрационная версия корпоративного проекта: разные услуги собраны на одной странице, а посетитель может оставить запрос по нужному направлению.", [["services", "Посмотреть направления"], ["process", "Как устроена работа"], ["contact", "Экран обращения"]]],
    "auto-service": [null, "Посетитель быстро находит нужную услугу, ориентируется в ценах и переходит к записи в автосервис."],
    "bug-fixing": [null, "Посетитель видит, какие проблемы можно разобрать, как проходит диагностика и с чего начать технический запрос."],
    "business-website": [null, "Клиент знакомится с направлениями бизнеса, находит нужную услугу и передаёт запрос в одном месте."],
    "cleaning": [null, "Посетитель сравнивает форматы уборки и понимает, как перейти от выбора услуги к запросу расчёта."],
    "clinic-doctor": [null, "Посетитель знакомится со специализацией врача, услугами и сценарием записи на приём."],
    "education": [null, "Будущий ученик смотрит направления, формат обучения и переходит к заявке на подходящую программу."],
    "event-photo": [null, "Посетитель открывает портфолио, сравнивает варианты съёмки и видит, как уточнить дату события."],
    "fitness": [null, "Посетитель знакомится с занятиями, форматами абонементов и путём до пробной тренировки."],
    "hotel-apartment": [null, "Гость видит размещение, фотографии и условия, а затем переходит к запросу подходящей даты."],
    "law-accounting": [null, "Посетитель находит нужную консультацию, видит порядок работы и переходит к обращению."],
    "mvp-platform": [null, "Будущий клиент знакомится с продуктом, его возможностями и способом оставить заявку на ранний доступ."],
    "personal-brand": [null, "Посетитель быстро знакомится со специалистом, его предложением и способом связаться."],
    "product-catalog": [null, "Посетитель просматривает ассортимент и понимает, как отправить запрос по интересующему товару."],
    "project-rescue": [null, "Посетитель видит, как разбирают незавершённый проект, что проверяют и где оставить запрос на аудит."],
    "recruitment": [null, "Соискатель знакомится с предложением и путём отклика; бизнес видит, как подать запрос на подбор."],
    "start-landing": [null, "Компактная страница ведёт от предложения и примеров к заявке. Формат подходит для одной услуги или отдельной кампании."]
  };
  const entry = guides[slug];
  if (!entry) return;
  const uk = document.documentElement.lang === "uk";
  const name = entry[0] || cfg?.templateName || cfg?.brand || document.title.split("|")[0].trim();
  const jumpTargets = entry[2] || [["offers", "Посмотреть предложение"], ["prices", "Посмотреть цены"], ["request", "Экран заявки"]];
  const lead = new URL("../../index.html", window.location.href);
  lead.searchParams.set("lead", "1");
  lead.searchParams.set("template", name);
  lead.hash = "contacts";
  const portfolio = new URL("../../index.html#catalog", window.location.href);

  const el = (tag, className, value) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (value) node.textContent = value;
    return node;
  };
  const studioLink = (label, className, href) => {
    const a = el("a", className, label);
    a.href = href;
    return a;
  };

  const sourceBar = document.querySelector(".demo-bar, .nd-demo-bar");
  if (sourceBar) {
    sourceBar.querySelectorAll("a.order, a.order-link").forEach((a) => { a.href = lead.href; });
    const label = sourceBar.querySelector("span");
    if (label) label.textContent = "Интерактивное демо · Nikolaj Dev";
  } else {
    const spot = document.querySelector(".hero-copy, .hero-content, .shop-start");
    if (spot) spot.prepend(studioLink(
      uk ? "Демо від Nikolaj Dev" : "Демо от Nikolaj Dev", "nd-guide-marker", "#studio-demo-guide"
    ));
  }

  const panel = el("aside", "nd-guide");
  panel.id = "studio-demo-guide";
  panel.setAttribute("aria-labelledby", "studio-demo-title");
  const frame = el("div", "nd-guide-frame");
  const story = el("div", "nd-guide-story");
  story.append(el("small", "nd-guide-kicker", uk ? "Інтерактивне демо · Nikolaj Dev" : "Интерактивное демо · Nikolaj Dev"));
  const heading = el("h2", "nd-guide-title", name);
  heading.id = "studio-demo-title";
  story.append(heading, el("p", "nd-guide-description", entry[1]));
  const jumps = el("nav", "nd-guide-jumps");
  jumps.setAttribute("aria-label", uk ? "Що подивитися в демо" : "Что посмотреть в демо");
  for (const [id, label] of jumpTargets) {
    if (document.getElementById(id)) jumps.append(studioLink(label + " ↓", "", "#" + id));
  }
  if (jumps.childElementCount) story.append(jumps);

  const actions = el("div", "nd-guide-actions");
  actions.append(
    el("strong", "nd-guide-action-title", uk ? "Потрібен схожий сайт?" : "Нужен похожий сайт?"),
    el("p", "nd-guide-action-note", uk
      ? "У запиті до студії цей приклад уже буде вибрано. Кошик тут демонстраційний."
      : "В заявке в студию этот пример уже будет выбран. Это витрина, а не сайт для настоящего заказа услуг."),
    studioLink(uk ? "Обговорити схожий сайт" : "Обсудить похожий сайт", "nd-guide-primary", lead.href),
    studioLink(uk ? "Повернутися до портфоліо" : "Назад в портфолио", "nd-guide-secondary", portfolio.href)
  );
  frame.append(story, actions);
  panel.append(frame);
  const hero = document.querySelector("main .hero, #hero, .shop-start");
  const companion = hero?.nextElementSibling;
  const anchor = companion?.matches(".info-strip, .trust-strip, .promise, .marquee-wrap") ? companion : hero;
  if (anchor) anchor.after(panel);
  else document.querySelector("main")?.prepend(panel);
})();
