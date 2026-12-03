(function () {
  const cfg = window.demoConfigs?.[window.demoSlug];
  const root = document.querySelector("#demo-root");
  if (!cfg || !root) return;

  const saleConfig = {
    code: "SALE50_3H",
    label: "Скидка 50% / 3 часа",
    discountPercent: 50,
    startedAtKey: "nikolaj_sale50_started_at",
    durationMs: 3 * 60 * 60 * 1000
  };
  const facebookUrl = "https://www.facebook.com/share/1D8igDrmuT/";

  function getSaleState() {
    const now = Date.now();
    const stored = Number(localStorage.getItem(saleConfig.startedAtKey));
    const startedAt = Number.isFinite(stored) && stored > 0 ? stored : now;
    if (!stored) localStorage.setItem(saleConfig.startedAtKey, String(startedAt));
    const expiresAt = startedAt + saleConfig.durationMs;
    const remainingMs = Math.max(0, expiresAt - now);
    return { startedAt, expiresAt, remainingMs, expired: remainingMs <= 0 };
  }

  function formatSaleTime(ms) {
    const total = Math.max(0, Math.floor(ms / 1000));
    return [
      Math.floor(total / 3600),
      Math.floor((total % 3600) / 60),
      total % 60
    ].map((part) => String(part).padStart(2, "0")).join(":");
  }

  function isSaleActive(state = getSaleState()) {
    return !state.expired;
  }

  function updateSaleCountdowns() {
    const state = getSaleState();
    const active = isSaleActive(state);
    const value = active ? formatSaleTime(state.remainingMs) : "";
    document.querySelectorAll("[data-sale-countdown]").forEach((item) => {
      item.textContent = value;
    });
    document.documentElement.classList.toggle("sale-active", active);
    document.documentElement.classList.toggle("sale-expired", !active);
    if (!active) document.querySelectorAll(".sale-demo-chip,.sale-mini-badge,.demo-sale-popup,.sale-form-note").forEach((item) => item.remove());
  }

  const plans = [
    {
      key: "Start",
      title: "START",
      price: "10 000 Kč",
      eur: "≈400 €",
      salePrice: "5 000 Kč",
      saleEur: "≈200 €",
      badge: "Быстрый запуск",
      text: "Готовый demo-шаблон: меняем тексты, фото, контакты, форму заявки и готовим публикацию.",
      extra: "+ домен ~150-300 Kč / год · хостинг 0 Kč для обычного лендинга",
      cta: "Купить Start по акции"
    },
    {
      key: "Plus",
      title: "PLUS",
      price: "20 000 Kč",
      eur: "≈800 €",
      salePrice: "10 000 Kč",
      saleEur: "≈400 €",
      badge: "Оптимально",
      text: "Больше блоков, второй язык по задаче, thank-you страница, базовая аналитика и аккуратная доработка.",
      extra: "+ домен ~150-300 Kč / год · хостинг 0 Kč для обычного лендинга",
      cta: "Купить Plus по акции",
      recommended: true
    },
    {
      key: "Pro",
      title: "PRO",
      price: "от 30 000 Kč",
      eur: "от ≈1 200 €",
      salePrice: "от 15 000 Kč",
      saleEur: "от ≈600 €",
      badge: "Под рост",
      text: "Расширенная структура, SEO-основа, аналитика кликов, UTM и подготовка под рекламу или сложнее логику. Объём фиксируется заранее.",
      extra: "+ домен ~150-300 Kč / год · платные сервисы по задаче",
      cta: "Обсудить Pro по акции",
      premium: true
    }
  ];

  const galleryImages = Array.isArray(cfg.galleryImages) && cfg.galleryImages.length
    ? cfg.galleryImages
    : [cfg.image].filter(Boolean);
  const image = cfg.heroImage || galleryImages[0] || cfg.image;
  const ambientImage = cfg.ambientImage || galleryImages[Math.min(7, galleryImages.length - 1)] || image;
  const thirdImage = galleryImages[4] || ambientImage;
  const heroVideo = cfg.heroVideo || cfg.video || "../../assets/videos/portfolio-hero-tech.mp4";
  const ambientVideo = cfg.ambientVideo || cfg.video || heroVideo;
  const layout = cfg.layout || "classic";
  const heroMode = {
    clean: "appointment",
    editorial: "editorial",
    garage: "garage",
    fresh: "service",
    estate: "search",
    catalog: "catalog",
    academy: "program",
    gallery: "gallery",
    bold: "fitness",
    hospitality: "booking",
    action: "recruit",
    startup: "launch",
    corporate: "corporate",
    product: "dashboard",
    rescue: "audit",
    terminal: "terminal"
  }[layout] || "classic";

  document.body.classList.add(`demo-${cfg.slug}`, `layout-${layout}`, `hero-${heroMode}`);
  document.title = cfg.metaTitle || `${cfg.templateName} | Nikolaj Dev`;
  document.querySelector("meta[name='description']")?.setAttribute("content", cfg.metaDescription || cfg.subtitle);
  document.documentElement.style.setProperty("--accent", cfg.accent);
  document.documentElement.style.setProperty("--accent-2", cfg.accent2);
  document.documentElement.style.setProperty("--dark", cfg.dark);
  document.documentElement.style.setProperty("--soft", cfg.soft);
  document.documentElement.style.setProperty("--bg", cfg.bg);

  const cardMarkup = (items, className = "") => items.map((item, index) => `
    <article class="card offer-card ${className}"${className.startsWith("offer-") ? ` id="offer-${index + 1}"` : ""}>
      <span class="card-index">${String(index + 1).padStart(2, "0")}</span>
      <h3>${item.title}</h3>
      <p>${item.text}</p>
      <strong>${item.meta}</strong>
    </article>
  `).join("");

  const isCzech = document.documentElement.lang === "cs";
  const trade = {
    "clinic-doctor": ["care", ["První návštěva", "Vybrat péči", "Ukázka objednání"], ["Первый визит", "Выбрать направление", "Открыть запись"]],
    "law-accounting": ["brief", ["První konzultace", "Vybrat službu", "Přejít k poptávce"], ["Первая консультация", "Выбрать услугу", "Открыть запрос"]],
    "auto-service": ["dispatch", ["Servisní příjem", "Najít servis", "Otevřít objednání"], ["Приём автомобиля", "Найти услугу", "Открыть запись"]],
    "cleaning": ["care", ["Výběr úklidu", "Porovnat typy úklidu", "Přejít k poptávce"], ["Выбор уборки", "Сравнить виды уборки", "Открыть запрос"]],
    "real-estate": ["visual", ["Výběr nemovitosti", "Prohlédnout možnosti", "Přejít ke konzultaci"], ["Выбор недвижимости", "Посмотреть варианты", "Открыть консультацию"]],
    "product-catalog": ["directory", ["Přehled sortimentu", "Otevřít katalog", "Poptávka produktu"], ["Обзор ассортимента", "Открыть каталог", "Запрос по товару"]],
    "education": ["directory", ["Průvodce výběrem", "Prohlédnout program", "Otevřít přihlášení"], ["Выбор программы", "Посмотреть программу", "Открыть заявку"]],
    "personal-brand": ["visual", ["Portfolio specialisty", "Prohlédnout práci", "Přejít ke kontaktu"], ["Портфолио специалиста", "Посмотреть работы", "Перейти к контакту"]],
    "event-photo": ["visual", ["Fotografické portfolio", "Prohlédnout galerii", "Poptávka termínu"], ["Портфолио фотографа", "Открыть галерею", "Запросить дату"]],
    "fitness": ["dispatch", ["Tréninkový plán", "Vybrat formu tréninku", "Přejít k zápisu"], ["План тренировок", "Выбрать формат", "Открыть запись"]],
    "hotel-apartment": ["visual", ["Výběr ubytování", "Prohlédnout ubytování", "Přejít k poptávce termínu"], ["Выбор размещения", "Посмотреть варианты", "Запросить даты"]],
    "recruitment": ["directory", ["Pracovní nabídky", "Prohlédnout možnosti", "Přejít k reakci"], ["Варианты работы", "Посмотреть направления", "Открыть отклик"]],
    "start-landing": ["brief", ["Připraveno pro rychlý start", "Prohlédnout nabídku", "Otevřít poptávku"], ["Старт страницы", "Посмотреть предложение", "Открыть запрос"]],
    "business-website": ["brief", ["Přehled pro zákazníka", "Prohlédnout služby", "Přejít k poptávce"], ["Обзор для клиента", "Посмотреть услуги", "Открыть запрос"]],
    "mvp-platform": ["brief", ["Rozsah prototypu", "Prohlédnout funkce", "Popsat projekt"], ["Состав прототипа", "Посмотреть функции", "Описать проект"]],
    "project-rescue": ["dispatch", ["Přehled auditu", "Prohlédnout oblasti auditu", "Popsat problém"], ["Обзор аудита", "Посмотреть направления", "Описать проблему"]],
    "bug-fixing": ["dispatch", ["Příjem technického problému", "Prohlédnout typy problémů", "Popsat problém"], ["Приём техзапроса", "Посмотреть виды проблем", "Описать проблему"]]
  };
  const [industry, labelsCs, labelsRu] = trade[cfg.slug] || trade["start-landing"];
  const [task, explore, act] = isCzech ? labelsCs : labelsRu;
  document.body.dataset.industry = industry;
  const editorialCopy = {
    "clinic-doctor": [["Péče a první návštěva", "Vyberte oblast péče, podívejte se, jak první návštěva probíhá, nebo si otevřete ukázku objednání."], ["Направления помощи и первый визит", "Выберите направление, посмотрите порядок первого визита или откройте демонстрационную форму записи."]],
    "law-accounting": [["Právní a účetní konzultace", "Projděte oblasti konzultací a zjistěte, jak připravit dotaz k prvnímu rozhovoru."], ["Юридические и бухгалтерские консультации", "Выберите направление и посмотрите, как подготовить вопрос к первой консультации."]],
    "auto-service": [["Servis a diagnostika vozu", "Prohlédněte servisní služby, postup příjmu a ukázku objednání s popisem závady."], ["Сервис и диагностика автомобиля", "Посмотрите виды работ, порядок приёма машины и форму, в которой можно описать неисправность."]],
    "cleaning": [["Úklid podle typu prostoru", "Porovnejte pravidelný, generální a kancelářský úklid. V ukázce poptávky lze popsat prostor a rozsah práce."], ["Уборка дома, квартиры или офиса", "Сравните регулярную, генеральную и офисную уборку. В форме показано, как указать тип помещения и объём работ."]],
    "product-catalog": [["Katalog produktů na jednom místě", "Projděte si prezentaci sortimentu a podívejte se, jak může zákazník poptat zajímavý produkt bez nákupního košíku."], ["Ассортимент в одном каталоге", "Посмотрите подачу товаров и путь от просмотра к запросу по позиции, без полноценного магазина и корзины."]],
    "education": [["Programy a způsob výuky", "Prohlédněte nabídku, zjistěte, jak je výuka uspořádaná, a otevřete ukázku formuláře pro zájemce."], ["Учебные программы и форматы занятий", "Посмотрите варианты обучения, структуру программы и пример заявки от будущего ученика."]],
    "personal-brand": [["Portfolio, služby a spolupráce", "Seznamte se s přístupem specialisty, projděte ukázky a přejděte k poptávce spolupráce."], ["Работы, услуги и сотрудничество", "Познакомьтесь со специалистом, откройте примеры работ и посмотрите, как отправить запрос на сотрудничество."]],
    "event-photo": [["Focení pro události a portréty", "Nejdřív si projděte styl práce v galerii, potom se podívejte na možnosti focení a ukázku poptávky termínu."], ["Фотосъёмка событий и портретов", "Сначала оцените стиль по галерее, затем посмотрите форматы съёмки и пример запроса даты."]],
    "fitness": [["Trénink podle vašeho cíle", "Porovnejte individuální trénink, skupinové lekce a online vedení. Potom si prohlédněte ukázku zápisu."], ["Тренировки под вашу цель", "Сравните персональные занятия, групповой формат и онлайн-сопровождение, затем откройте пример записи."]],
    "hotel-apartment": [["Pokoje, vybavení a pobyt", "Prohlédněte si prezentaci ubytování, podmínky pobytu a ukázku poptávky termínu."], ["Номера, удобства и проживание", "Откройте фотографии, условия размещения и пример запроса на нужные даты."]],
    "recruitment": [["Pracovní nabídky a první krok", "Projděte směry spolupráce, požadavky a ukázku reakce na nabídku. Nejde o inzerát skutečných volných míst."], ["Варианты работы и первый шаг", "Посмотрите направления сотрудничества, условия и пример отклика. Это демонстрация, а не список действующих вакансий."]],
    "start-landing": [["Představte nabídku na jedné stránce", "Jasný první dojem, kompaktní přehled a cesta k poptávce. Vyzkoušejte si, jak zákazník projde celou stránku."], ["Одно предложение на одной странице", "Короткое знакомство, обзор услуги и понятный переход к заявке. Посмотрите, как клиент пройдёт этот путь."]],
    "business-website": [["Služby firmy v uceleném přehledu", "Zákazník najde vhodnou službu, projde postup spolupráce a může otevřít poptávku."], ["Услуги компании в понятной структуре", "Клиент может найти подходящую услугу, посмотреть порядок работы и перейти к запросу."]],
    "mvp-platform": [["Prototyp s jasným rozsahem", "Projděte možnosti uživatelských rolí, dat a administrace. O skutečném rozsahu rozhoduje až zadání."], ["Прототип с понятным объёмом", "Посмотрите варианты ролей, работы с данными и администрирования. Конкретный объём определяется после обсуждения задачи."]],
    "project-rescue": [["Nejdřív zjistit stav projektu", "Projděte, co se dá posoudit na rozpracovaném webu a jak přejít od zjištění k plánu oprav."], ["Сначала понять состояние проекта", "Посмотрите, что можно проверить на незавершённом сайте и как перейти от найденных проблем к плану исправлений."]],
    "bug-fixing": [["Opravy konkrétních chyb webu", "Vyberte typ závady a podívejte se, jak předat popis problému, místo kde vzniká, a očekávaný výsledek."], ["Точечное исправление ошибок сайта", "Выберите тип проблемы и посмотрите, как передать её описание, место возникновения и ожидаемый результат."]]
  };
  const displayCopy = editorialCopy[cfg.slug]?.[isCzech ? 0 : 1] || [cfg.title, cfg.subtitle];

  const galleryFirst = ["personal-brand", "event-photo"].includes(cfg.slug);
  const target = galleryFirst ? "#examples" : "#offers";
  const stepLabels = isCzech ? ["Přehled", "Jak to funguje", "Kontakt"] : ["Обзор", "Как это работает", "Контакты"];
  const guideLabel = isCzech ? "Rychlá navigace v ukázce" : "Быстрая навигация по демо";
  const demoImageLabel = isCzech ? "Ilustrační fotografie" : "Иллюстративное фото";
  const media = (extra = "") => `
    <figure class="industry-image ${extra}">
      <img src="${image}" alt="" decoding="async" fetchpriority="high">
      <figcaption>${demoImageLabel} · ${cfg.brand}</figcaption>
    </figure>`;
  const industryLinks = () => `
    <div class="industry-actions">
      <a class="btn primary" href="#request">${act}</a>
      <a class="btn soft" href="${target}">${explore}</a>
    </div>`;
  const industryPath = () => `
    <nav class="industry-path" aria-label="${guideLabel}">
      ${[target, "#process", "#contact"].map((id, i) => `<a href="${id}"><span>0${i + 1}</span>${stepLabels[i]}<svg aria-hidden="true" width="13" height="13" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M3 8h9m-4-4 4 4-4 4"/></svg></a>`).join("")}
    </nav>`;
  const industryOverview = (className = "") => `
    <aside class="industry-overview ${className}" aria-label="${task}">
      <p class="industry-kicker">${task}</p>
      ${cfg.offers.slice(0, 3).map((item, index) => `<a href="#offer-${index + 1}"><span>0${index + 1}</span><strong>${item.title}</strong><svg aria-hidden="true" width="13" height="13" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M3 8h9m-4-4 4 4-4 4"/></svg></a>`).join("")}
    </aside>`;
  const heroPanel = () => {
    const chips = cfg.chips.slice(0, 3).map((chip) => `<span>${chip}</span>`).join("");
    const content = `
      <div class="industry-copy">
        <p class="industry-kicker">${cfg.brand} <span aria-hidden="true">/</span> ${task}</p>
        <h1>${displayCopy[0]}</h1>
        <p class="industry-deck">${displayCopy[1]}</p>
        ${industryLinks()}
        ${chips ? `<div class="industry-chips">${chips}</div>` : ""}
      </div>`;
    if (industry === "visual") {
      return `<section class="hero industry-hero industry-visual">
        <div class="wrap industry-visual-inner">${media()}${content}</div>
        <div class="wrap">${industryPath()}</div>
      </section>`;
    }
    if (industry === "directory") {
      return `<section class="hero industry-hero industry-directory">
        <div class="wrap industry-intro">${content}${media()}</div>
        <div class="wrap">${industryOverview("industry-directory-grid")}</div>
      </section>`;
    }
    if (industry === "dispatch") {
      return `<section class="hero industry-hero industry-dispatch">
        <div class="wrap industry-intro">${content}<div class="industry-stack">${media()}${industryOverview()}</div></div>
        <div class="wrap">${industryPath()}</div>
      </section>`;
    }
    return `<section class="hero industry-hero industry-${industry}">
      <div class="wrap industry-intro">${content}${media()}</div>
      <div class="wrap">${industryPath()}</div>
    </section>`;
  };

  const nav = () => `
    <div class="demo-bar">
      <span>${cfg.demoLabel}</span>${isSaleActive() ? `<span>·</span><strong>-50% <b data-sale-countdown>03:00:00</b></strong>` : ""}<span>·</span>
      <a href="../../index.html#catalog">← Назад</a><span>·</span>
      <a class="order" href="#request">Заказать похожий</a>
    </div>
    <nav class="site-nav" aria-label="${cfg.brand} navigation">
      <div class="wrap nav-inner">
        <a class="brand" href="#top">
          <span class="brand-mark">${cfg.mark}</span>
          <span>${cfg.brand}<small>${cfg.descriptor}</small></span>
        </a>
        <div class="nav-links">
          <a href="#offers">Услуги</a>
          <a href="#prices">Цены</a>
          <a href="#process">Процесс</a>
          <a href="#request">Заявка</a>
        </div>
        <a class="btn primary" href="#request">${act}</a>
      </div>
    </nav>
  `;

  const infoStrip = (style = "") => `
    <section class="info-strip ${style}">
      <div class="wrap info-grid">
        ${cfg.info.map((item) => `<article><span>${item.label}</span><strong>${item.value}</strong></article>`).join("")}
      </div>
    </section>
  `;

  const intro = (variant = "split") => `
    <section class="section-intro ${variant}">
      <div class="wrap ${variant === "banner" ? "banner-layout" : "split"}">
        <div>
          <p class="kicker">${cfg.introKicker}</p>
          <h2>${cfg.introTitle}</h2>
          <p class="lead">${cfg.introText}</p>
          <div class="${variant === "banner" ? "horizontal-cards" : "grid-2"}" style="margin-top:22px">${cardMarkup(cfg.valueCards)}</div>
        </div>
        <div class="media-card">
          <img src="${ambientImage}" alt="${cfg.imageAlt}" loading="lazy">
          <video class="lazy-video" muted loop playsinline preload="none" poster="${ambientImage}" data-src="${ambientVideo}"></video>
        </div>
      </div>
    </section>
  `;

  const offers = (variant = "grid") => `
    <section id="offers" class="offers-section ${variant}">
      <div class="wrap">
        <div class="section-head">
          <div><p class="kicker">${cfg.offerKicker}</p><h2>${cfg.offerTitle}</h2></div>
          <p>${cfg.offerText}</p>
        </div>
        <div class="${variant === "lane" ? "service-lane" : variant === "compact" ? "compact-list" : "grid-3"}">
          ${cardMarkup(cfg.offers, `offer-${variant}`)}
        </div>
      </div>
    </section>
  `;

  const prices = (variant = "") => {
    const saleActive = isSaleActive();
    return `
      <section id="prices" class="pricing-section ${variant}">
        <div class="wrap">
          <div class="section-head">
            <div><p class="kicker">Стоимость сайта</p><h2>START / PLUS / PRO</h2></div>
            <p>Клиент сразу видит, чем отличается быстрый запуск по demo-шаблону от более глубокой доработки.</p>
          </div>
          <div class="price-grid">
            ${plans.map((plan) => `
              <article class="price-card ${plan.recommended ? "recommended" : ""} ${plan.premium ? "premium" : ""}">
                ${saleActive ? `<span class="sale-mini-badge">-50% сегодня</span>` : ""}
                <span class="badge">${plan.badge}</span>
                <h3>${plan.title}</h3>
                <strong>${saleActive ? `<del>${plan.price} ${plan.eur}</del>${plan.salePrice}<small>${plan.saleEur}</small>` : `${plan.price}<small>${plan.eur}</small>`}</strong>
                <p>${plan.text}</p>
                <small>${plan.extra}</small>
                <button class="btn ${plan.premium || plan.recommended ? "primary" : "soft"}" type="button" data-package="${plan.key}" data-package-price="${saleActive ? `${plan.salePrice} / ${plan.saleEur}` : `${plan.price} / ${plan.eur}`}" data-regular-price="${saleActive ? `${plan.price} / ${plan.eur}` : ""}" data-source-cta="demo_pricing_${plan.key.toLowerCase()}">${saleActive ? plan.cta : (plan.key === "Pro" ? "Обсудить Pro" : `Выбрать ${plan.title}`)}</button>
              </article>
            `).join("")}
          </div>
          <div class="price-note"><strong>${saleActive ? "Минимальный запуск по акции:" : "Минимальный запуск:"}</strong> ${saleActive ? "START 5 000 Kč / ≈200 €" : "START 10 000 Kč / ≈400 €"} + домен примерно 150-300 Kč / год + бесплатный хостинг.${saleActive ? ` До конца предложения: <b data-sale-countdown>03:00:00</b>.` : ""} Домен, платные формы, платный хостинг, рекламный бюджет, логотип, профессиональные фото, переводы и сложные функции оплачиваются отдельно.</div>
        </div>
      </section>
    `;
  };

  const process = (variant = "split") => `
    <section id="process" class="process-section ${variant}">
      <div class="wrap ${variant === "board" ? "process-board-layout" : "split"}">
        <div class="media-card">
          <img src="${thirdImage}" alt="${cfg.imageAlt}" loading="lazy">
          <video class="lazy-video" muted loop playsinline preload="none" poster="${thirdImage}" data-src="${ambientVideo}"></video>
        </div>
        <div>
          <p class="kicker">Процесс</p>
          <h2>${cfg.processTitle}</h2>
          <p class="lead">${cfg.processText}</p>
          <div class="${variant === "board" ? "timeline-board" : "grid-2"}" style="margin-top:22px">${cardMarkup(cfg.processCards)}</div>
        </div>
      </div>
    </section>
  `;

  const gallery = (variant = "photo-gallery") => `
    <section id="examples" class="gallery-section ${variant}">
      <div class="wrap">
        <div class="section-head">
          <div><p class="kicker">Визуальная подача</p><h2>${galleryTitle()}</h2></div>
          <p>В реальном проекте сюда ставятся настоящие фото бизнеса, команды, работ, пространства или продукта.</p>
        </div>
        <div class="gallery ${variant}">
          ${galleryImages.slice(0, 15).map((src, index) => `<img class="${index === 0 ? "wide" : ""}" src="${src}" alt="${cfg.imageAlt}" loading="lazy">`).join("")}
          <div class="visual-tile"><strong>${cfg.galleryCards[0].title}</strong><span>${cfg.galleryCards[0].text}</span></div>
          <div class="visual-tile"><strong>${cfg.galleryCards[1].title}</strong><span>${cfg.galleryCards[1].text}</span></div>
          <div class="visual-tile"><strong>${cfg.galleryCards[2].title}</strong><span>${cfg.galleryCards[2].text}</span></div>
        </div>
      </div>
    </section>
  `;

  function galleryTitle() {
    if (layout === "gallery") return "Портфолио и визуальная история";
    if (layout === "estate") return "Объекты, детали и доверие";
    if (layout === "catalog") return "Продукты и витрина";
    if (layout === "garage") return "Работы, детали и сервис";
    return "Фото, оффер и CTA под нишу";
  }

  const request = () => {
    const saleActive = isSaleActive();
    return `
    <section class="booking" id="request">
      <div class="wrap split">
        <div>
          <p class="kicker">Заявка</p>
          <h2>Заказать похожий сайт</h2>
          <p class="lead">Форма отправляет заявку на email. В письме будет видно выбранный шаблон и пакет START / PLUS / PRO.</p>
          <div class="cta-row">
            <a class="btn facebook" href="${facebookUrl}" target="_blank" rel="noopener">Написать в Facebook</a>
            <a class="btn telegram" href="https://t.me/pracehub" target="_blank" rel="noopener">Написать в Telegram</a>
          </div>
        </div>
        <div class="panel">
          <form action="https://forminit.com/f/kshbr37bfe4" method="POST">
            <input type="hidden" name="selected_template" value="${cfg.templateName}">
            <input type="hidden" name="selected_package" value="">
            <input type="hidden" name="package_price" value="">
            <input type="hidden" name="regular_price" value="">
            <input type="hidden" name="discount_price" value="">
            <input type="hidden" name="promo_code" value="${saleActive ? saleConfig.code : ""}">
            <input type="hidden" name="promo_label" value="${saleActive ? saleConfig.label : ""}">
            <input type="hidden" name="discount_percent" value="${saleActive ? saleConfig.discountPercent : ""}">
            <input type="hidden" name="promo_status" value="${saleActive ? "ACTIVE" : ""}">
            <input type="hidden" name="source_cta" value="${cfg.slug}-demo_form">
            <input type="hidden" name="request_type" value="">
            <input type="hidden" name="message_source" value="">
            <input type="hidden" name="sale_started_at" value="">
            <input type="hidden" name="sale_expires_at" value="">
            <input type="hidden" name="sale_remaining" value="">
            <input type="hidden" name="source" value="${cfg.slug}-demo">
            ${saleActive ? `<div class="sale-form-note">
              <strong>Заявка по акции 50%</strong>
              <span>До конца предложения: <b data-sale-countdown>03:00:00</b></span>
              <span>Если проект подходит под готовый demo-шаблон, старт от 5 000 Kč / ≈200 €.</span>
            </div>` : ""}
            <select name="selected_package_visible" required>
              <option value="">Выберите пакет сайта</option>
              <option value="Start" data-price="${saleActive ? "5 000 Kč / ≈200 €" : "10 000 Kč / ≈400 €"}" data-regular="${saleActive ? "10 000 Kč / ≈400 €" : ""}">${saleActive ? "START — акция 5 000 Kč / ≈200 € — готовый demo-шаблон" : "START — 10 000 Kč / ≈400 € — готовый demo-шаблон"}</option>
              <option value="Plus" data-price="${saleActive ? "10 000 Kč / ≈400 €" : "20 000 Kč / ≈800 €"}" data-regular="${saleActive ? "20 000 Kč / ≈800 €" : ""}">${saleActive ? "PLUS — акция 10 000 Kč / ≈400 € — больше блоков и доработка" : "PLUS — 20 000 Kč / ≈800 € — больше блоков и доработка"}</option>
              <option value="Pro" data-price="${saleActive ? "от 15 000 Kč / от ≈600 €" : "от 30 000 Kč / от ≈1 200 €"}" data-regular="${saleActive ? "от 30 000 Kč / от ≈1 200 €" : ""}">${saleActive ? "PRO — акция от 15 000 Kč / от ≈600 € — под рекламу и рост" : "PRO — от 30 000 Kč / от ≈1 200 € — под рекламу и рост"}</option>
            </select>
            <input name="package_price_visible" placeholder="Цена пакета" readonly>
            <div class="field-row">
              <input name="name" placeholder="Имя" required>
              <input name="phone" placeholder="Телефон" required>
            </div>
            <input name="email" type="email" placeholder="Email" required>
            <input name="telegram_whatsapp" placeholder="Telegram / WhatsApp" required>
            <input name="business_type" value="${cfg.businessType}" required>
            <textarea name="message" rows="4" placeholder="${cfg.messagePlaceholder}" required>${saleActive ? `Хочу похожий сайт по акции 50%. Demo: ${cfg.templateName}.` : `Хочу похожий сайт. Demo: ${cfg.templateName}.`}</textarea>
            <button class="btn primary full" type="submit">Отправить заявку</button>
          </form>
        </div>
      </div>
    </section>
    `;
  };

  const contact = () => `
    <section id="contact">
      <div class="wrap contact-card">
        <div>
          <p class="kicker">Контакты</p>
          <h2>Телефон, карта и быстрые кнопки</h2>
          <p class="lead">В реальном проекте сюда ставится адрес, часы работы, телефон, email, мессенджеры и ссылка на карту.</p>
          <div class="contact-list">
            <span>Demo location — Prague / your city</span>
            <span>+420 XXX XXX XXX</span>
            <span>email@yourbusiness.cz</span>
            <a href="#request">Открыть форму заявки</a>
          </div>
        </div>
        <div class="map-box">
          <div>
            <h3 style="color:#fff">DEMO LOCATION</h3>
            <p>Карта подключается под реальный адрес клиента.</p>
            <a class="btn soft" href="#request">Подключить под мой бизнес</a>
          </div>
        </div>
      </div>
    </section>
  `;

  const finalCta = () => `
    <section class="final">
      <div class="wrap final-card">
        <div>
          <p class="kicker">Nikolaj Dev template</p>
          <h2>${cfg.finalTitle}</h2>
          <p>${cfg.finalText}</p>
        </div>
        <div class="cta-row">
          <a class="btn primary" href="#request">Заказать похожий</a>
          <a class="btn soft" href="../../index.html#catalog">Вернуться к портфолио</a>
          <a class="btn facebook" href="${facebookUrl}" target="_blank" rel="noopener">Facebook</a>
          <a class="btn telegram" href="https://t.me/pracehub" target="_blank" rel="noopener">Telegram</a>
        </div>
      </div>
    </section>
  `;

  const layoutSections = {
    clean: [infoStrip("minimal"), offers("compact"), process("board"), intro("split"), prices("soft-band"), gallery("clinic-gallery"), request(), contact(), finalCta()],
    editorial: [intro("banner"), offers("lane"), process("board"), prices(), gallery("editorial-gallery"), request(), contact(), finalCta()],
    garage: [infoStrip("dark-strip"), offers("lane"), gallery("garage-gallery"), prices(), process("board"), request(), contact(), finalCta()],
    fresh: [infoStrip("minimal"), offers("grid"), intro("banner"), gallery("fresh-gallery"), prices(), process("split"), request(), contact(), finalCta()],
    estate: [infoStrip("search-strip"), gallery("estate-gallery"), offers("grid"), prices(), process("board"), request(), contact(), finalCta()],
    catalog: [offers("grid"), gallery("catalog-gallery"), prices(), intro("banner"), process("split"), request(), contact(), finalCta()],
    academy: [intro("banner"), offers("compact"), process("board"), prices(), gallery("academy-gallery"), request(), contact(), finalCta()],
    gallery: [gallery("studio-gallery"), offers("lane"), prices(), intro("split"), process("board"), request(), contact(), finalCta()],
    bold: [infoStrip("dark-strip"), offers("lane"), intro("banner"), prices(), gallery("fitness-gallery"), process("split"), request(), contact(), finalCta()],
    hospitality: [infoStrip("search-strip"), gallery("hotel-gallery"), offers("grid"), prices(), intro("split"), process("board"), request(), contact(), finalCta()],
    action: [infoStrip("dark-strip"), offers("compact"), process("board"), prices(), gallery("recruit-gallery"), request(), contact(), finalCta()],
    startup: [offers("compact"), prices("soft-band"), intro("banner"), process("board"), gallery("startup-gallery"), request(), contact(), finalCta()],
    corporate: [infoStrip("minimal"), intro("split"), offers("grid"), process("board"), prices(), gallery("corporate-gallery"), request(), contact(), finalCta()],
    product: [offers("compact"), process("board"), prices(), gallery("product-gallery"), intro("banner"), request(), contact(), finalCta()],
    rescue: [infoStrip("dark-strip"), process("board"), offers("compact"), prices(), gallery("rescue-gallery"), request(), contact(), finalCta()],
    terminal: [infoStrip("dark-strip"), offers("compact"), process("board"), gallery("terminal-gallery"), prices(), request(), contact(), finalCta()]
  };

  root.innerHTML = `
    ${nav()}
    <main id="top">
      ${heroPanel()}
      ${(layoutSections[layout] || [infoStrip(), intro(), offers(), prices(), process(), gallery(), request(), contact(), finalCta()]).join("")}
    </main>
    <nav class="bottom-nav" aria-label="Быстрые действия">
      <a href="#offers">Услуги</a>
      <a href="#prices">Цены</a>
      <a href="#request">Заявка</a>
      <a href="#contact">Карта</a>
    </nav>
    <footer>
      <div class="wrap">
        <span>${cfg.brand} · демонстрационный сайт</span>
        <span>Nikolaj Dev · ${cfg.templateName}</span>
      </div>
    </footer>
  `;

  function showSalePopup() {
    if (!isSaleActive()) return;
    const key = `nikolaj_sale_popup_seen_${cfg.slug}`;
    if (sessionStorage.getItem(key) === "1" || document.querySelector(".demo-sale-popup")) return;
    sessionStorage.setItem(key, "1");
    const popup = document.createElement("aside");
    popup.className = "demo-sale-popup";
    popup.innerHTML = `
      <button type="button" aria-label="Закрыть">×</button>
      <strong>Хотите похожий сайт?</strong>
      <p>Сейчас можно заказать похожий по акции -50%. Цена от 5 000 Kč, если проект подходит под готовый demo-шаблон.</p>
      <span>До конца предложения: <b data-sale-countdown>03:00:00</b></span>
      <div>
        <a class="btn facebook" href="${facebookUrl}" target="_blank" rel="noopener">Написать в Facebook</a>
        <a class="btn primary" href="#request">Заказать похожий по акции</a>
        <button class="btn soft" type="button">Продолжить смотреть</button>
      </div>
    `;
    document.body.appendChild(popup);
    popup.querySelector("[aria-label='Закрыть']").addEventListener("click", () => popup.remove());
    popup.querySelector(".btn.soft").addEventListener("click", () => popup.remove());
    popup.querySelector(".btn.primary").addEventListener("click", () => {
      syncPackage("Start", "5 000 Kč / ≈200 €", "10 000 Kč / ≈400 €");
      const sourceInput = form?.querySelector("[name='source_cta']");
      const requestType = form?.querySelector("[name='request_type']");
      const messageSource = form?.querySelector("[name='message_source']");
      if (sourceInput) sourceInput.value = "demo_scroll50_popup_form";
      if (requestType) requestType.value = "demo_sale_popup";
      if (messageSource) messageSource.value = "demo_scroll50_popup";
      popup.remove();
    });
    updateSaleCountdowns();
  }

  let popupTriggered = false;
  const maybeShowSalePopup = () => {
    if (popupTriggered) return;
    const maxScroll = document.documentElement.scrollHeight - window.innerHeight;
    const progress = maxScroll > 0 ? window.scrollY / maxScroll : 0;
    if (progress >= 0.45) {
      popupTriggered = true;
      showSalePopup();
    }
  };
  window.addEventListener("scroll", maybeShowSalePopup, { passive: true });
  window.setTimeout(() => {
    if (!popupTriggered) {
      popupTriggered = true;
      showSalePopup();
    }
  }, 26000);

  const form = document.querySelector("form");
  const packageButtons = document.querySelectorAll("[data-package]");
  const packageSelect = form?.querySelector("[name='selected_package_visible']");
  const packagePriceInput = form?.querySelector("[name='package_price_visible']");

  function syncPackage(packageName, packagePrice, regularPrice = "") {
    if (!form) return;
    const active = isSaleActive();
    form.querySelector("[name='selected_package']").value = packageName || "";
    form.querySelector("[name='package_price']").value = packagePrice || "";
    form.querySelector("[name='discount_price']").value = active ? (packagePrice || "") : "";
    form.querySelector("[name='regular_price']").value = regularPrice || "";
    form.querySelector("[name='promo_code']").value = active ? saleConfig.code : "";
    form.querySelector("[name='promo_label']").value = active ? saleConfig.label : "";
    form.querySelector("[name='discount_percent']").value = active ? saleConfig.discountPercent : "";
    form.querySelector("[name='promo_status']").value = active ? "ACTIVE" : "EXPIRED";
    if (packageSelect && packageName) packageSelect.value = packageName;
    if (packagePriceInput) packagePriceInput.value = packagePrice || "";
  }

  packageButtons.forEach((button) => {
    button.addEventListener("click", () => {
      syncPackage(button.dataset.package, button.dataset.packagePrice, button.dataset.regularPrice);
      const sourceInput = form?.querySelector("[name='source_cta']");
      if (sourceInput) sourceInput.value = button.dataset.sourceCta || "demo_pricing_sale";
      document.querySelector("#request")?.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  });

  packageSelect?.addEventListener("change", () => {
    const option = packageSelect.selectedOptions[0];
    syncPackage(packageSelect.value, option?.dataset.price || "", option?.dataset.regular || "");
  });

  form?.addEventListener("submit", () => {
    const state = getSaleState();
    const saleActive = isSaleActive(state);
    if (packageSelect) {
      const option = packageSelect.selectedOptions[0];
      syncPackage(packageSelect.value, option?.dataset.price || packagePriceInput?.value || "", option?.dataset.regular || "");
    }
    form.querySelector("[name='sale_started_at']").value = saleActive ? new Date(state.startedAt).toISOString() : "";
    form.querySelector("[name='sale_expires_at']").value = saleActive ? new Date(state.expiresAt).toISOString() : "";
    form.querySelector("[name='sale_remaining']").value = saleActive ? formatSaleTime(state.remainingMs) : "";
    const message = form.querySelector("[name='message']");
    const summaryLines = saleActive
      ? [
        "SALE 50%",
        `Пакет: ${form.querySelector("[name='selected_package']").value || "не выбран"}`,
        `Обычная цена: ${form.querySelector("[name='regular_price']").value || "не указана"}`,
        `Цена по акции: ${form.querySelector("[name='discount_price']").value || "не указана"}`,
        `Промокод: ${saleConfig.code}`,
        `Источник кнопки: ${form.querySelector("[name='source_cta']").value || "demo_form"}`,
        `Тип запроса: ${form.querySelector("[name='request_type']").value || "не указан"}`,
        `Источник сообщения: ${form.querySelector("[name='message_source']").value || "не указан"}`,
        `Осталось времени по таймеру: ${form.querySelector("[name='sale_remaining']").value || "не указано"}`
      ]
      : [
        "Заявка без активной акции",
        `Пакет: ${form.querySelector("[name='selected_package']").value || "не выбран"}`,
        `Цена пакета: ${form.querySelector("[name='package_price']").value || "не указана"}`,
        `Источник кнопки: ${form.querySelector("[name='source_cta']").value || "demo_form"}`,
        `Тип запроса: ${form.querySelector("[name='request_type']").value || "не указан"}`,
        `Источник сообщения: ${form.querySelector("[name='message_source']").value || "не указан"}`
      ];
    if (message && !message.value.includes("SALE 50%") && !message.value.includes("Заявка без активной акции")) {
      message.value = `${message.value.trim()}\n\n${summaryLines.join("\n")}`.trim();
    }
    if (saleActive) {
      sessionStorage.setItem("nikolaj_last_sale_lead", JSON.stringify({
        promo_code: saleConfig.code,
        promo_status: "ACTIVE",
        selected_template: cfg.templateName,
        selected_package: form.querySelector("[name='selected_package']").value,
        discount_price: form.querySelector("[name='discount_price']").value,
        regular_price: form.querySelector("[name='regular_price']").value
      }));
    } else {
      sessionStorage.removeItem("nikolaj_last_sale_lead");
    }
  });

  if (!document.querySelector("script[data-forminit-safe-submit]")) {
    const safeSubmitScript = document.createElement("script");
    safeSubmitScript.src = "../../assets/js/forminit-submit.js?v=forminit-safe-2";
    safeSubmitScript.dataset.forminitSafeSubmit = "1";
    document.body.appendChild(safeSubmitScript);
  }

  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce), (max-width: 640px)").matches || navigator.connection?.saveData === true;

  document.querySelectorAll(".hero-video").forEach((item) => {
    if (reducedMotion) {
      item.classList.add("is-disabled");
      item.pause();
      return;
    }
    item.muted = true;
    item.defaultMuted = true;
    item.setAttribute("muted", "");
    item.setAttribute("playsinline", "");
    const start = () => {
      const reveal = () => item.classList.add("is-ready");
      if (item.readyState >= 2) reveal();
      item.addEventListener("loadeddata", reveal, { once: true });
      item.addEventListener("canplay", reveal, { once: true });
      item.addEventListener("playing", reveal, { once: true });
      try { item.load(); } catch (error) {}
      item.play().catch(() => item.classList.remove("is-ready"));
    };
    if ("requestIdleCallback" in window) window.requestIdleCallback(start, { timeout: 1500 });
    else window.setTimeout(start, 700);
  });

  document.querySelectorAll(".lazy-video").forEach((item) => {
    const src = item.dataset.src;
    const inAppBrowser = /FBAN|FBAV|FB_IAB|Instagram|Messenger/i.test(navigator.userAgent || "");
    if (!src || reducedMotion || inAppBrowser) {
      item.classList.add("is-disabled");
      return;
    }
    let loaded = false;
    const load = () => {
      if (loaded) return;
      loaded = true;
      const source = document.createElement("source");
      source.src = src;
      source.type = "video/mp4";
      item.appendChild(source);
      item.addEventListener("canplay", () => {
        item.classList.add("is-ready");
        item.play().catch(() => {});
      }, { once: true });
      item.load();
    };
    if ("IntersectionObserver" in window) {
      const observer = new IntersectionObserver((entries) => {
        if (entries.some((entry) => entry.isIntersecting)) {
          load();
          observer.disconnect();
        }
      }, { rootMargin: "480px 0px", threshold: .04 });
      observer.observe(item);
    } else {
      window.setTimeout(load, 1400);
    }
  });

  updateSaleCountdowns();
  window.setInterval(updateSaleCountdowns, 1000);
})();
