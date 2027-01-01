"use strict";
(()=>{
const $=s=>document.querySelector(s),el=(tag,cls,text)=>{const a=document.createElement(tag);if(cls)a.className=cls;if(text!==undefined)a.textContent=String(text);return a};
const arr=x=>Array.isArray(x)?x:[];
const svg=id=>{const s=document.createElementNS("http://www.w3.org/2000/svg","svg"),use=document.createElementNS("http://www.w3.org/2000/svg","use");s.setAttribute("aria-hidden","true");use.setAttribute("href","#"+id);s.append(use);return s};
const local=u=>{if(typeof u!=="string"||!u)return null;try{const p=new URL(u,location.href);return p.origin===location.origin&&p.pathname.startsWith(new URL("./",location.href).pathname)?p.href:null}catch{return null}};
const fetchData=async file=>{const r=await fetch("data/"+file+".json",{credentials:"same-origin",cache:"no-cache",priority:file==="releases"?"auto":"low"});if(!r.ok)throw Error("Data unavailable");return r.json()};
const menu=$("#menu"),toggle=$("#menuToggle");
function setMenu(open){toggle.setAttribute("aria-expanded",String(open));toggle.setAttribute("aria-label",open?"Закрыть меню":"Открыть меню");menu.dataset.open=String(open)}
toggle.onclick=()=>setMenu(toggle.getAttribute("aria-expanded")!=="true");menu.addEventListener("click",e=>{if(e.target.closest("a"))setMenu(false)});document.addEventListener("keydown",e=>{if(e.key==="Escape")setMenu(false)});
let gallery=[],index=0,touch=0;
const slideIds=[["rc20-aurora-chat","Чат"],["rc20-aurora-browser-start-real","Браузер"],["rc20-aurora-planner","Планировщик"],["rc20-aurora-memory","Память"],["win111-rc1-chat-png","Windows RC1 · Чат"],["win111-rc1-wizard-png","Windows RC1 · Мастер голоса"]];
function showSlide(i){if(!gallery.length)return;index=(i+gallery.length)%gallery.length;const x=gallery[index];$("#shot").src=x.preview||x.image;$("#shot").alt=x.label+" — реальный интерфейс";$("#shotFull").href=x.image;$("#shotTitle").textContent=x.label;$("#shotVersion").textContent=x.version||x.platform||"Реальный интерфейс";$("#slideCount").textContent=String(index+1).padStart(2,"0")+" / "+String(gallery.length).padStart(2,"0");[...$("#dots").children].forEach((b,j)=>b.setAttribute("aria-pressed",String(j===index)))}
function renderGallery(d){
const recent=arr(d.items).filter(x=>x.version==="1.1.1 RC12"&&x.category==="screenshot"&&x.status==="verified"&&x.platform?.startsWith("Windows")&&x.id?.startsWith("win111-rc12-")&&local(x.image)&&local(x.preview||x.image)).slice(0,4);
const slides=recent.length?[...recent.map(x=>[x.id,x.title]),...slideIds.slice(0,4)]:slideIds;
gallery=slides.map(([id,label])=>{const x=arr(d.items).find(r=>r.id===id);if(!x||!local(x.image)||!local(x.preview||x.image))return null;return {...x,label}}).filter(Boolean);if(!gallery.length)return;const dots=$("#dots");dots.replaceChildren();gallery.forEach((g,i)=>{const b=el("button");b.type="button";b.setAttribute("aria-label","Снимок "+(i+1)+": "+g.label);b.onclick=()=>showSlide(i);dots.append(b)});showSlide(0)}
$("#prev").onclick=()=>showSlide(index-1);$("#next").onclick=()=>showSlide(index+1);const showcase=$(".showcase");showcase.addEventListener("keydown",e=>{if(e.key==="ArrowLeft"||e.key==="ArrowRight"){e.preventDefault();showSlide(index+(e.key==="ArrowRight"?1:-1))}});showcase.addEventListener("touchstart",e=>{touch=e.changedTouches[0].screenX},{passive:true});showcase.addEventListener("touchend",e=>{const dx=e.changedTouches[0].screenX-touch;if(Math.abs(dx)>45)showSlide(index+(dx<0?1:-1))},{passive:true});
let models=[];
function showMode(mode){for(const b of document.querySelectorAll("[data-mode]"))b.setAttribute("aria-pressed",String(b.dataset.mode===mode));const m=models.find(x=>x.id===(mode==="local"?"qwen17":"cloud"));$("#modeTitle").textContent=mode==="local"?"Чат без интернета":"Облачный ИИ";$("#modeText").textContent=mode==="local"?"После загрузки модели.":"Нужны интернет и собственный API-ключ.";$("#modelName").textContent=mode==="local"?"Qwen3 1.7B":"Облачный API";$("#modelSize").textContent=m?.size||"Сведения уточняются";const req=$("#requirements");req.replaceChildren();for(const id of mode==="local"?["qwen17","qwen8"]:["cloud"]){const x=models.find(v=>v.id===id);if(!x)continue;const row=el("div","requirement");row.append(el("strong",null,id==="qwen17"?"Qwen3 1.7B":id==="qwen8"?"Qwen3 8B":"Облачный API"),el("span",null,"ОЗУ: "+(x.ram?.min||"—")));req.append(row);const good=el("div","requirement");good.append(el("span",null,"Рекомендуется"),el("span",null,x.ram?.comfortable||"—"));req.append(good)}}
for(const b of document.querySelectorAll("[data-mode]"))b.onclick=()=>showMode(b.dataset.mode);
function renderModels(d){models=arr(d.items);showMode("local")}
function activateDownload(a,os,url){if(!local(url))return;a.removeAttribute("href");a.setAttribute("role","button");a.setAttribute("tabindex","0");a.setAttribute("aria-haspopup","dialog");a.dataset.astraDownload=url;a.dataset.os=os}
function appendCandidate(card,d){
 const release=arr(d.releases).find(x=>x.id==="windows-rc12-111"&&x.current===false&&x.status==="experimental");
 const dl=release?.download;
 if(dl?.url!=="https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc12.7/AstraOS-1.1.1-rc12.7-Windows-x64.exe"||
    dl.size_bytes!==370952404||dl.sha256!=="6d5e91fb198d19b319b8b985173abf05228731a561167a384c0cf780f76a2cc6")return;
 const build="1.1.1 RC12.7",heading=el("div","win-rc-heading");
 const panel=el("section","win-rc");
 panel.id="windows-rc12";
 panel.setAttribute("aria-label","Тестовая версия Windows");
 heading.append(el("strong",null,build),el("span",null,"Тестовая версия"));
 const action=el("a","btn win-rc-button");
 action.append(svg("win"),document.createTextNode("Скачать Windows RC12.7"),el("span","download-arrow","↓"));
 action.dataset.astraDownload=dl.url;
 action.dataset.os="win";action.dataset.directOnly="true";action.dataset.experimental="true";
 action.setAttribute("role","button");action.setAttribute("tabindex","0");action.setAttribute("aria-haspopup","dialog");
 const size=(dl.size_bytes/1000000).toLocaleString("ru-RU",{maximumFractionDigits:1})+" МБ";
 const info=el("p",null,"Первый вход требует оба доступа (поиск и ПК). Не согласны — RC7. Только некоммерческое тестирование.");
 const notes=el("details","release-notes");notes.append(el("summary",null,"Что нового"),el("p",null,"Для генерации в Cloudflare Астра переводит описание через выбранную модель и показывает итоговый запрос. Pollinations можно подключить отдельно со своим ключом и доступными кредитами."),el("p",null,"Для поиска прайсов и источников можно подключить Exa и Serper. Перед экспортом Астра проверяет структуру документа и строки таблиц. Цены стоит сверить с сайтом поставщика."),el("p",null,"По умолчанию выбран патруль. Охоту можно включить отдельно. Повторный вызов «Привет, Астра» проверяли на тестовых записях. Во встроенном браузере WebView2 доработали управление видео во вложенном фрейме с того же сайта."),el("p",null,"В чате можно подключить свой ключ для поиска, генерации картинок или резервной модели. Выберите сервисы в нужном порядке и нажмите «Проверить и сохранить». После успешной проверки Астра продолжит незавершённый запрос. Квоты и тарифы зависят от сервиса. Астра сверяет данные таблиц с прочитанными страницами и показывает очередь генерации изображений в AI Horde. Отправляйте в публичную очередь только несекретные запросы. В RC12.7 можно продолжить сохранённые главы после прерывания и найти фото по теме прямо в чате. Если поиск недоступен, ответ модели помечен как неподтверждённый. У сохранённых источников указана дата. Раздел «Модели» можно открыть во время ответа. Черновик сообщения сохраняется. Астра отличает новый запрос от продолжения документа и проверяет больше источников перед подготовкой ответа. Снимки интерфейса относятся к RC12. Задайте структуру документа и проверьте полноту перед экспортом. Астра проверяет доступность источников до подготовки ответа. Сверьте источники по ссылкам. Для озвучки ответов в чате нажмите «Озвучить». В RC11 Opera и Chrome проверялись на тестовой странице. Для RC12.7 проверка браузеров и физического микрофона не подтверждена. Silero — некоммерческое тестирование."));
 const row=el("div","release-proof-row"),proof=el("details","fold"),summary=el("summary",null,"SHA-256");
 summary.append(el("span",null,"+"));
 proof.append(summary,el("code",null,dl.sha256));
 const report=el("a",null,"О выпуске ↗");
 report.href="https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc12.7";
 row.append(proof,report);
 // Promote the verified candidate only. Keep the existing beta button, consent
 // and its aggregate-counted download intact in a separate rollback section.
 if(release.featured===true&&release.id==="windows-rc12-111"){
  const hero=$("#heroWin"),body=card.querySelector(".platform-info");
  const secondary=card.querySelector(".btn"),secondaryProof=card.querySelector(".release-proof-row");
  const rollback=el("details","win-rollback"),prev=body.querySelector(".status-badge");
  rollback.append(el("summary",null,"Ранее · "+prev.textContent),
    el("small",null,body.querySelector("small").textContent+" · без цифровой подписи"));
  secondary.replaceChildren(svg("win"),document.createTextNode("Скачать Windows beta"));
  rollback.append(secondary,secondaryProof);
  body.querySelector("small").textContent="EXE · "+size;
  prev.className="status-badge rc6";prev.textContent=build+" · тестовая";
  body.querySelector(".warning").textContent="Без цифровой подписи";
  card.id=panel.id;card.classList.add("featured-win");
  action.className="btn primary";
  info.className="rc6-note";
  const prior=el("details","win-rollback previous-rcs");
  prior.append(el("summary",null,"Предыдущие версии · RC11, RC10, RC9, RC8 и RC7"));
  for(const [id,build,size,sha,url] of [
   ["windows-rc11-111","RC11",370746816,"b56fc5090b786b9b9a96d6bc510c21b3bcde6747155aa371e0ce4cf1b2d4664b","https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc11/AstraOS-1.1.1-rc11-Windows-x64.exe"],
   ["windows-rc10-111","RC10",368907738,"8c826b5e2f1138475fe13f762e21faa8efd3c34fb02bf50e7a49434af9fd32f2","https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc10/AstraOS-1.1.1-rc10-Windows-x64.exe"],
   ["windows-rc9-111","RC9",368896251,"e0764916afc63ad5ab5b4ffbd3e36fbe4dbf91625e90715c29415b59f1b20815","https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc9/AstraOS-1.1.1-rc9-Windows-x64.exe"],
   ["windows-rc8-111","RC8",368853746,"2172d8a40d6e75623d4fab265fab85b14db091a66cef581f4277310f2e388167","https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc8/AstraOS-1.1.1-rc8-Windows-x64.exe"],
   ["windows-rc7-111","RC7",368832694,"850c0d038cfa7ed985f26164909d97ed962682d3792437748694c9807dc1b6e0","https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc7/AstraOS-1.1.1-rc7-Windows-x64.exe"]]){
   const older=arr(d.releases).find(x=>x.id===id&&x.current===false&&x.status==="experimental"&&x.featured!==true)?.download;
   if(older?.size_bytes!==size||older.sha256!==sha||older.url!==url)continue;
   const back=action.cloneNode(false);back.className="btn primary";back.dataset.astraDownload=url;back.dataset.rollback=build;
   back.append(svg("win"),document.createTextNode("Скачать Windows "+build));
   const copy=row.cloneNode(true);copy.querySelector("code").textContent=sha;copy.querySelector("a").href="https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-"+build.toLowerCase();
   prior.append(el("small",null,"1.1.1 "+build+" · EXE · "+(size/1000000).toFixed(1)+" МБ · без цифровой подписи"),back,copy);
  }
  report.replaceWith(notes);notes.append(report);
  const changed=el("time","rc6-note","Обновлено 01.01.2027 в 03:52:06 · Прага");changed.dateTime="2027-01-01T02:52:06Z";card.append(action,changed,info,row,prior,rollback);
  Object.assign(hero.dataset,action.dataset);
  hero.replaceChildren(svg("win"),document.createTextNode("Windows RC12.7"),el("span","download-arrow","↓"));
  hero.setAttribute("aria-label","Скачать Windows 1.1.1 RC12.7, тестовая версия");
  const label=el("a","hero-win-preview","Тестовая версия Windows · подробнее");
  label.href="#"+card.id;hero.parentElement.after(label);
  return;
 }
 report.replaceWith(notes);notes.append(report);
 panel.append(heading,action,info,row);
 card.append(panel);
 const intro=el("a","hero-win-preview","Попробовать Windows 1.1.1 RC12.7 ↓");
 intro.href="#windows-rc12";$("#heroWin").parentElement.after(intro);
}
function renderReleases(d){const grid=$("#releaseGrid");const active=arr(d.releases).filter(r=>r.current&&["published","beta"].includes(r.status)&&local(r.download?.url));grid.replaceChildren();for(const os of ["win","linux"]){const x=active.find(r=>String(r.platform).toLowerCase().includes(os==="win"?"win":"linux"));if(!x)continue;const dl=x.download,card=el("article","download-card "+os),head=el("div","platform-head"),logo=el("span","os-logo "+os);const art=el("img");art.src="art/"+(os==="win"?"windows-reference":"ubuntu-reference")+".webp";art.alt="";art.width=160;art.height=120;art.loading="lazy";logo.append(art);const info=el("div","platform-info");info.append(el("h3",null,os==="win"?"Windows x64":"Ubuntu 24.04"),el("small",null,(os==="win"?"EXE":"DEB")+" · "+(dl.size_bytes/1000000).toFixed(1)+" МБ"));const ver=el("span","status-badge "+(x.status==="beta"?"beta":""),x.version.replace("β","Beta"));info.append(ver,el("p","warning",os==="win"?"Установщик без цифровой подписи":"Экспериментальная сборка"));head.append(logo,info);const a=el("a","btn primary");a.append(svg(os==="win"?"win":"ubuntu"),document.createTextNode(os==="win"?"Скачать для Windows":"Скачать для Linux"),el("span","download-arrow","↓"));activateDownload(a,os,dl.url);card.append(head,a);const proof=el("details","fold");const title=el("summary",null,"SHA-256");title.append(el("span",null,"+"));proof.append(title,el("code",null,dl.sha256));if(local(dl.sha256_url)){const l=el("a",null,"Скачать контрольную сумму ↗");l.href=dl.sha256_url;proof.append(l)}const proofRow=el("div","release-proof-row");proofRow.append(proof);try{const u=new URL(dl.github_url);const parts=u.pathname.split("/");if(u.hostname==="github.com"&&parts[1]==="Nikolay123d"&&parts[2]==="astra-os"&&parts[3]==="releases"&&parts[4]==="download"&&parts[5]){const gh=el("a",null,"GitHub ↗");gh.href="https://github.com/Nikolay123d/astra-os/releases/tag/"+encodeURIComponent(parts[5]);proofRow.append(gh)}}catch{}card.append(proofRow);activateDownload(os==="win"?$("#heroWin"):$("#heroLinux"),os,dl.url);if(os==="win")appendCandidate(card,d);grid.append(card)}
if(!grid.children.length)showError()}
function showError(){const grid=$("#releaseGrid");grid.replaceChildren(el("p","download-error","Сведения о сборках временно недоступны."));const a=el("a","next-link","Официальные релизы GitHub ↗");a.href="https://github.com/Nikolay123d/astra-os/releases";grid.append(a)}
fetchData("gallery").then(renderGallery).catch(()=>{$("#slideCount").textContent="01 / 01"});
fetchData("models").then(renderModels).catch(()=>{$("#requirements").append(el("p",null,"Сведения о требованиях временно недоступны."))});
fetchData("releases").then(renderReleases).catch(showError);
})();
