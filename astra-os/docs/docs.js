'use strict';
(() => {
  const $ = id => document.getElementById(id);
  const root = new URL('../', location.href);
  const asArray = value => Array.isArray(value) ? value : [];
  const records = data => asArray(data?.items ?? data);
  const node = (tag, text, cls) => {const e=document.createElement(tag);if(text!=null)e.textContent=String(text);if(cls)e.className=cls;return e;};
  const labels = {help:'Общие вопросы',privacy:'Приватность',installation:'Установка',voice:'Голос и патруль',browser:'Браузер',qa:'Испытания',verified:'Проверено в указанном тесте',available:'Доступно',experimental:'Экспериментально',legacy:'Прежняя версия',archive:'Архив',not_tested:'Не сертифицировано',published:'Опубликовано',beta:'Beta'};
  const aliases = {docs:'help',help:'help',start:'help',installation:'help',voice:'voice',guide:'voice',desktop:'voice',patrol:'voice',hologram:'voice',memory:'memory',personality:'memory',character:'memory','local-ai':'local-ai',models:'local-ai',local:'local-ai',features:'features',workstation:'features',browser:'features',tools:'features',faq:'faq'};
  const canonical = {help:'help',voice:'voice',memory:'memory','local-ai':'local-ai',features:'features',faq:'faq'};
  let faqItems=[],faqCategory='all',releaseData=null;
  function safeUrl(raw) {
    if(typeof raw!=='string'||!raw.trim())return null;
    try {const u=new URL(raw,root); return u.protocol==='https:' || (u.protocol==='http:'&&u.origin===location.origin) ? u.href : null;} catch{return null;}
  }
  function link(label,raw) {const addr=safeUrl(raw);if(!addr)return null;const e=node('a',label);e.href=/(?:[.](?:exe|deb|msi|appimage|rpm|tar[.]gz)|[.]zip)(?:[?#]|$)/i.test(addr)&&!/(?:evidence|proof|tests)[^/]*[.]zip(?:[?#]|$)/i.test(addr)?"../archive/#acceptArchive":addr;return e;}
  function evidence(parent,entry) {
    const list=asArray(entry?.evidence||entry?.source||entry?.links);const box=node('div',null,'evidence');const seen=new Set();
    for (const l of list) {const href=safeUrl(l?.url||l?.href);if(!href||seen.has(href))continue;seen.add(href);const e=link(l.label||'Источник ↗',href);if(e)box.append(e);}
    if(box.children.length)parent.append(box);
  }
  function badge(entry) {const s=entry?.status||'';const b=node('span',entry?.statusLabel||entry?.status_label||labels[s]||s||'См. ограничения','badge');b.dataset.status=s;return b;}
  function fold(title,subtitle,entry,kind) {
    const d=node('details',null,'fold'+(kind?' '+kind:''));const summary=node('summary');const main=node('span',null,'summary-main');main.append(node('span',title));if(subtitle)main.append(node('small',subtitle));summary.append(main);if(entry?.status)summary.append(badge(entry));d.append(summary);const content=node('div',null,'fold-content');d.append(content);return {d,summary,main,content};
  }
  function list(parent,values) {const ul=node('ul');for(const v of asArray(values))if(typeof v==='string'&&v.trim())ul.append(node('li',v));if(ul.children.length)parent.append(ul);}
  function paragraph(parent,text) {if(typeof text==='string'&&text.trim())parent.append(node('p',text));}
  function failure(parent,what) {parent.replaceChildren();const m=node('div',null,'notice');m.append(node('strong',what+' временно недоступны. '));m.append(link('Открыть полную прежнюю страницу ↗','site-v2.html#docs'),document.createTextNode(' · '),link('Архив ↗','legacy.html'));parent.append(m);}
  function choose(hash,{write=false,focus=false}={}) {
    const key=String(hash||'').replace(/^#/,'').toLowerCase();const selected=Object.hasOwn(aliases,key)?aliases[key]:'help';
    for(const b of $('tabs').querySelectorAll('[data-topic]')){const on=b.dataset.topic===selected;b.setAttribute('aria-selected',String(on));b.tabIndex=on?0:-1;const p=$('panel-'+b.dataset.topic);p.hidden=!on;if(on&&focus)b.focus();}
    if(write){const wanted='#'+canonical[selected];if(location.hash!==wanted)history.pushState(null,'',wanted);}
    return selected;
  }
  const buttons=[...$('tabs').querySelectorAll('[data-topic]')];
  buttons.forEach((b,i)=>{b.addEventListener('click',()=>choose(b.dataset.topic,{write:true}));b.addEventListener('keydown',e=>{let k=null;if(e.key==='ArrowRight'||e.key==='ArrowDown')k=(i+1)%buttons.length;if(e.key==='ArrowLeft'||e.key==='ArrowUp')k=(i+buttons.length-1)%buttons.length;if(e.key==='Home')k=0;if(e.key==='End')k=buttons.length-1;if(k!==null){e.preventDefault();choose(buttons[k].dataset.topic,{write:true,focus:true});}});});
  window.addEventListener('hashchange',()=>choose(location.hash));window.addEventListener('popstate',()=>choose(location.hash));choose(location.hash);
  async function load(name) {const r=await fetch(new URL('data/'+name+'.json',root),{credentials:'same-origin',cache:'no-cache'});if(!r.ok)throw Error('HTTP '+r.status);return r.json();}
  function featureCard(x) {
    const {d,content}=fold(x.title||'Возможность',x.summary||x.description,x);d.dataset.featureId=x.id||'';
    if(x.platform)paragraph(content,'Платформа: '+(Array.isArray(x.platform)?x.platform.join(' · '):x.platform));
    list(content,x.details);
    if(x.image){const a=link('Открыть исходное изображение ↗',x.image);if(a)content.append(a);}
    evidence(content,x);return d;
  }
  function renderFeatures(data) {
    const groups={installation:'features-help',voice:'features-voice',hologram:'features-voice',persona:'features-memory',memory:'features-memory','local-mode':'features-models','core-skills':'features-models',providers:'features-models'};
    const containers=['features-help','features-voice','features-memory','features-models','features-list'];containers.forEach(c=>$(c).replaceChildren());
    for(const x of records(data))$(groups[x.id]||'features-list').append(featureCard(x));
  }
  function renderModels(data) {
    const target=$('model-summary');target.replaceChildren();
    for(const x of records(data)){
      const {d,content,main}=fold(x.title||'Модель',x.description||x.summary,x,'model-card');d.dataset.modelId=x.id||'';
      const meta=node('span',null,'model-ram');const ram=x.ram||{};
      for(const [text,cls] of [[x.mode,'chip'],[x.size,'chip'],[(ram.min||x.minRam)?'ОЗУ: '+(ram.min||x.minRam):'','chip ram'],[(ram.comfortable||x.recommendedRam)?'Комфорт: '+(ram.comfortable||x.recommendedRam):'','chip ram']])if(text)meta.append(node('span',text,cls));main.append(meta);
      if(x.params)paragraph(content,'Параметры: '+x.params);if(x.platform)paragraph(content,'Платформа: '+x.platform);
      list(content,x.details);if(asArray(x.requirements).length){content.append(node('h3','Рекомендуемые условия'));list(content,x.requirements);}
      if(x.sha256&&/^[a-f0-9]{64}$/i.test(x.sha256)){content.append(node('p','SHA-256 весов:'),node('code',x.sha256,'command'));}
      evidence(content,x);target.append(d);
    }
  }
  function current(platform){return asArray(releaseData?.releases).find(x=>x.current===true&&String(x.platform).toLowerCase()===platform.toLowerCase()&&['published','beta','available'].includes(x.status));}
  function safeFilename(r,ext){const f=r?.download?.filename;return typeof f==='string'&&/^[A-Za-z0-9_.~\-]{2,110}$/.test(f)&&f.toLowerCase().endsWith(ext)?f:null;}
  function releaseInfo(parent,r){if(!r)return;paragraph(parent,`Опубликованная версия: ${r.version||'см. релиз'} · ${r.os||r.platform||''}.`);list(parent,r.notes);if(r.download?.sha256_url){const a=link('Официальная контрольная сумма SHA-256 ↗',r.download.sha256_url);if(a)parent.append(a);}evidence(parent,r);}
  function installCards() {
    const target=$('install-list');target.replaceChildren();
    const win=current('Windows'),linux=current('Linux');
    const w=fold('Windows x64: установка и обновление',win?.version||'Смотри актуальную сборку на главной',win);w.d.dataset.install='windows';
    paragraph(w.content,'Скачай установщик только через официальный раздел загрузок, проверь источник и контрольную сумму. Может понадобиться Microsoft Edge WebView2. Если в Windows уже установлена Астра, закрой приложение, запусти файл и следуй инструкции установщика; прежняя beta предлагает «Обновить», если версия найдена.');
    if(win?.status==='beta')paragraph(w.content,'В опубликованной Windows beta установщик не имеет цифровой подписи. Проверка Linux не является сертификацией Windows. Пробуждение и команды, в том числе с Llama 3.2 1B, требуют отдельного теста.');
    const wf=safeFilename(win,'.exe');if(wf)w.content.append(node('p','Проверка хеша в PowerShell в папке загрузки:'),node('code',`Get-FileHash -Algorithm SHA256 -LiteralPath '.\\${wf}'`,'command'));
    paragraph(w.content,'Выбери локальную GGUF-модель в «Модели ИИ» или подключи свой облачный ключ. В локальном режиме ключ не требуется после загрузки модели.');releaseInfo(w.content,win);w.content.append(link('К актуальной загрузке ↗','./#download'));target.append(w.d);
    const l=fold('Ubuntu 24.04: установка Linux amd64',linux?.version||'Смотри актуальную сборку на главной',linux);l.d.dataset.install='linux';
    paragraph(l.content,'Проверь, что система Ubuntu 24.04 amd64, графическая сессия X11 и системная связка ключей доступны. Для пакета требуются нужные системные зависимости и Universe. Скачай DEB из официального раздела, сверь SHA-256.');
    const lf=safeFilename(linux,'.deb');if(lf){l.content.append(node('p','В терминале в папке загрузки:'),node('code',`sha256sum "${lf}"`,'command'),node('code',`sudo apt install "./${lf}"`,'command'));}else paragraph(l.content,'Открой актуальную карточку Linux на главной, скачай проверенную версию и устанавливай только этот пакет. Точная команда временно недоступна.');
    paragraph(l.content,'Запусти Астру, выбери Qwen3 или совместимую локальную GGUF. Дождись загрузки/проверки. Для локального чата облачный API-ключ не нужен.');releaseInfo(l.content,linux);l.content.append(link('К актуальной загрузке ↗','./#download'));target.append(l.d);
    const other=fold('Исходники, прежние сборки и дополнительные компоненты','Архивные версии не являются актуальным выпуском');paragraph(other.content,'Исторические DEB, EXE, ZIP исходников, SHA-256 и отдельный экспериментальный пакет Stockfish сохранены. Для скачивания с сайта используй диалог согласия на главной или в архиве.');evidence(other.content,{evidence:[{label:'GitHub Releases ↗',url:'https://github.com/Nikolay123d/astra-os/releases'},{label:'Архив загрузок ↗',url:'legacy.html#download'},{label:'Отчёты и ограничения ↗',url:'tests/'}]});target.append(other.d);
  }
  function normalized(s){return String(s??'').toLocaleLowerCase('ru').replace(/ё/g,'е');}
  function faqCards(){
    const query=normalized($('faq-search').value.trim());$('clear-search').hidden=!query;const target=$('faq-list');target.replaceChildren();
    const words=query.split(/\s+/).filter(Boolean);const found=faqItems.filter(x=>(faqCategory==='all'||x.category===faqCategory)&&words.every(w=>normalized([x.title,x.question,x.answer,x.description,x.categoryLabel].join(' ')).includes(w)));
    $('faq-count').textContent=`Найдено: ${found.length} из ${faqItems.length}`;
    for(const x of found){const {d,content}=fold(x.question||x.title,null,null);d.dataset.faqId=x.id||'';
      if(x.id==='install-linux'){
        const r=current('Linux'),file=safeFilename(r,'.deb');paragraph(content,'Проверь опубликованную Linux сборку на главной. Полная актуальная инструкция находится во вкладке «Первый запуск».');if(file)content.append(node('code',`sudo apt install "./${file}"`,'command'));evidence(content,r);
        const a=link('Первый запуск ↗','docs/#help');if(a)content.append(a);
      } else if(x.id==='install-win'){paragraph(content,x.answer||x.description);const r=current('Windows');if(r)releaseInfo(content,r);const a=link('Первый запуск ↗','docs/#help');if(a)content.append(a);}
      else paragraph(content,x.answer||x.description);
      if(x.id==='install-linux'){evidence(content,{evidence:[{label:'Открыть актуальные загрузки ↗',url:'./#download'},{label:'Ранняя инструкция RC8 (архив) ↗',url:'legacy.html#help'}]});}else evidence(content,x);target.append(d);
    }
    if(!found.length)target.append(node('p','Ничего не найдено. Попробуй другой запрос или выбери «Все».','loading'));
  }
  function renderFaq(data){
    faqItems=records(data);const cats=new Map([['all','Все']]);for(const x of faqItems)if(x.category)cats.set(x.category,x.categoryLabel||labels[x.category]||x.category);
    const target=$('faq-categories');target.replaceChildren();for(const [id,title] of cats){const b=node('button',title);b.type='button';b.dataset.cat=id;b.setAttribute('aria-pressed',String(id===faqCategory));b.addEventListener('click',()=>{faqCategory=id;for(const c of target.children)c.setAttribute('aria-pressed',String(c.dataset.cat===id));faqCards();});target.append(b);}faqCards();
  }
  $('faq-search').addEventListener('input',faqCards);$('clear-search').addEventListener('click',()=>{$('faq-search').value='';faqCards();$('faq-search').focus();});
  Promise.allSettled([load('features'),load('models'),load('releases'),load('faq')]).then(([features,models,releases,faq])=>{
    if(releases.status==='fulfilled')releaseData=releases.value;installCards();
    if(features.status==='fulfilled')renderFeatures(features.value);else for(const id of ['features-help','features-voice','features-memory','features-models','features-list'])failure($(id),'Данные возможностей');
    if(models.status==='fulfilled')renderModels(models.value);else failure($('model-summary'),'Данные моделей');
    if(faq.status==='fulfilled')renderFaq(faq.value);else failure($('faq-list'),'Ответы FAQ');
    document.documentElement.dataset.docsReady='true';
  });
})();
