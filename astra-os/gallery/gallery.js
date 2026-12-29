"use strict";
(()=>{
 const PAGE=3;
 const types={all:"Все материалы",screenshot:"Снимки приложения",archive:"Архив",concept:"Концепты и графика",video:"Видео"};
 const platforms={all:"Все платформы",linux:"Linux",win:"Windows",design:"Дизайн сайта",unknown:"Не определена / архив"};
 function typeOf(row){return row.category==="video"?"video":row.category==="concept"?"concept":row.category==="archive"||["archive","legacy"].includes(row.status)?"archive":"screenshot"}
 function platformOf(row){const s=String(row.platform||"");return /Ubuntu|Linux/i.test(s)?"linux":/Windows/i.test(s)?"win":/Дизайн/i.test(s)?"design":"unknown"}
 function subjectOf(row){
   const t=String(row.title||"").toLocaleLowerCase("ru-RU");
   if(/браузер|webkit|browser|источник|вкладк/.test(t))return "browser";
   if(/модел|model|qwen/.test(t))return "models";
   if(/памят|memory/.test(t))return "memory";
   if(/чат|chat|диалог|разговор/.test(t))return "chat";
   return "other";
 }
 function matches(row,platform,category,subject="all"){return (platform==="all"||platformOf(row)===platform)&&(category==="all"||typeOf(row)===category)&&(subject==="all"||subjectOf(row)===subject)}
 // The manifest is trusted project content, but keep navigation bounded to the
 // Astra subtree or explicit HTTPS links. Same-origin relative URLs are resolved
 // against /astra-os/, not the gallery subdirectory.
 function safeUrl(raw,base){
   if(typeof raw!=="string"||!raw.trim()||/^[\s/]*\/\//.test(raw)||raw.includes("\\")||/[\u0000-\u001f]/.test(raw))return null;
   try{const b=new URL(base),u=new URL(raw,b);
     if(u.username||u.password||!["http:","https:"].includes(u.protocol))return null;
     if(u.origin===b.origin)return u.pathname.startsWith(b.pathname)?u.href:null;
     return u.protocol==="https:"&&/^https:\/\//i.test(raw)?u.href:null;
   }catch{return null}
 }
 function evidenceOf(row,base){
   const out=[],seen=new Set();
   for(const e of [...(Array.isArray(row.evidence)?row.evidence:[]),...(Array.isArray(row.source)?row.source:[])]){
    if(!e||typeof e!=="object")continue;const href=safeUrl(e.url,base);if(!href||seen.has(href))continue;
    seen.add(href);out.push({href,label:String(e.label||"Источник")});
   }
   return out;
 }
 if(typeof document==="undefined"){if(typeof module!=="undefined")module.exports={PAGE,types,platforms,typeOf,platformOf,subjectOf,matches,safeUrl,evidenceOf};return}
 const $=id=>document.getElementById(id);
 const base=new URL("../",location.href).href;
 const el=(tag,text)=>{const a=document.createElement(tag);if(text!=null)a.textContent=text;return a};
 let data=[],rows=[],index=0,renderedPage=-1,mediaToken=0,touch=null,loadToken=0,subject="chat";
 const img=$("shot"),video=$("video"),media=$("media"),viewer=$("viewer");
 function resetMedia(){mediaToken++;video.pause();video.removeAttribute("src");video.load();video.hidden=true;img.hidden=true;img.removeAttribute("src");$("mediaError").hidden=true;}
 function showMedia(row){
   resetMedia();const token=mediaToken,original=safeUrl(row.original||row.image||row.src||row.video||(typeof row.source==="string"?row.source:""),base),isVideo=typeOf(row)==="video";
   if(!original){$("mediaError").hidden=false;return}
   if(isVideo){video.hidden=false;video.onerror=()=>{if(mediaToken===token){video.hidden=true;$("mediaError").hidden=false}};video.src=original;return}
   img.hidden=false;img.alt=String(row.title||"Снимок Astra OS");let src=safeUrl(row.preview||row.view,base)||original;
   img.onerror=()=>{if(mediaToken!==token)return;if(src!==original){src=original;img.src=src;return}img.hidden=true;$("mediaError").hidden=false};
   img.src=src;
 }
 function showProof(row){
   const box=$("proofContent");box.replaceChildren();$("proof").open=false;
   if(row.width&&row.height)box.append(el("p",row.width+" × "+row.height+" px"));
   if(Number.isFinite(row.bytes)&&row.bytes>0)box.append(el("p","Размер оригинала: "+(row.bytes/1000000).toLocaleString("ru-RU",{maximumFractionDigits:2})+" МБ"));
   if(row.sha256||row.hash)box.append(el("code","SHA-256: "+String(row.sha256||row.hash)));
   if(row.gitBlobSha)box.append(el("code","Git blob: "+String(row.gitBlobSha)));
   for(const e of evidenceOf(row,base)){const a=el("a",e.label+" ↗");a.href=e.href;a.target="_blank";a.rel="noopener noreferrer";box.append(a)}
   if(!box.children.length)box.append(el("p","Дополнительные доказательства для этого материала не опубликованы."));
 }
 function select(i,focusControl=false){
  if(!rows.length)return;index=(i+rows.length)%rows.length;
  const row=rows[index],kind=typeOf(row),page=Math.floor(index/PAGE),orig=safeUrl(row.original||row.image||row.src||row.video||(typeof row.source==="string"?row.source:""),base);
  $("counter").textContent=(index+1)+" / "+rows.length;
  $("prev").disabled=$("next").disabled=rows.length<2;
  $("statusBadge").textContent=row.statusLabel||types[kind];$("statusBadge").dataset.type=kind;
  $("shotTitle").textContent=row.title||"Материал Astra OS";
  $("shotVersion").textContent=[row.platform,row.version].filter(Boolean).join(" · ");
  $("caption").textContent=row.caption||row.description||row.summary||"";
  $("original").hidden=!orig;$("fullscreen").disabled=!orig;if(orig)$("original").href=orig;else $("original").removeAttribute("href");
  showMedia(row);showProof(row);
  if(renderedPage!==page)renderPage(page);
  for(const control of [...$("thumbs").children,...$("dots").children])control.setAttribute("aria-pressed",String(Number(control.dataset.index)===index));
  if(focusControl)$("thumbs").querySelector('[data-index="'+index+'"]')?.focus({preventScroll:true});
 }
 function renderPage(page){
  renderedPage=page;$("thumbs").replaceChildren();$("dots").replaceChildren();
  rows.slice(page*PAGE,(page+1)*PAGE).forEach((row,k)=>{
    const i=page*PAGE+k,title=String(row.title||"Материал Astra OS");
    const thumb=el("button");thumb.type="button";thumb.dataset.index=i;thumb.title=title;thumb.setAttribute("aria-label",title+" · "+(row.statusLabel||types[typeOf(row)]));
    if(typeOf(row)==="video"){const placeholder=el("span","▶ Видео");placeholder.className="thumb-video";thumb.append(placeholder)}
    else{const im=el("img");im.alt="";im.loading="lazy";im.decoding="async";const original=safeUrl(row.original||row.image||row.src||(typeof row.source==="string"?row.source:""),base);const derivative=safeUrl(row.thumbnail||row.thumb,base)||safeUrl(row.preview||row.view,base)||original;if(derivative)im.src=derivative;im.onerror=()=>{if(original&&im.src!==original)im.src=original;else im.hidden=true};thumb.append(im)}
    const label=el("span",title);label.className="label";thumb.append(label);thumb.onclick=()=>select(i);$("thumbs").append(thumb);
    const dot=el("button");dot.type="button";dot.dataset.index=i;dot.setAttribute("aria-label","Материал "+(i+1)+": "+title);dot.onclick=()=>select(i);$("dots").append(dot);
  });
  const pages=Math.ceil(rows.length/PAGE);$("pageCount").textContent="Страница "+(page+1)+" из "+pages;
  $("pagePrev").disabled=page===0;$("pageNext").disabled=page+1>=pages;
 }
 function syncFilters(){
  const platform=$("platform").value,category=$("category").value;
  const quick=platform==="all"&&category==="archive"?"archive":category==="all"&&["all","win","linux"].includes(platform)?platform:null;
  for(const b of $("platformSegments").querySelectorAll("button"))b.setAttribute("aria-pressed",String(b.dataset.platform===quick));
  for(const b of $("subjects").querySelectorAll("button"))b.setAttribute("aria-pressed",String(b.dataset.subject===subject));
  $("allSubjects").setAttribute("aria-pressed",String(subject==="all"));
 }
 function filter(){
  syncFilters();
  rows=data.filter(row=>matches(row,$("platform").value,$("category").value,subject));
  const counts=Object.entries(types).filter(([k])=>k!=="all").map(([k,label])=>label+": "+data.filter(r=>typeOf(r)===k).length).join(" · ");
  $("galleryTotal").textContent="Показано "+rows.length+" из "+data.length+" · "+counts;
  $("empty").hidden=!!rows.length;viewer.hidden=!rows.length;
  if(!rows.length){resetMedia();$("thumbs").replaceChildren();$("dots").replaceChildren();renderedPage=-1;$("empty").textContent=$("category").value==="video"&&!data.some(r=>typeOf(r)==="video")?"В опубликованном каталоге пока нет видео.":"По выбранным фильтрам нет материалов.";return}
  renderedPage=-1;select(0);
 }
 function makeOptions(select,choices){select.replaceChildren(...Object.entries(choices).map(([v,label])=>{const opt=el("option",label);opt.value=v;return opt}));select.disabled=false}
 async function load(){
   const token=++loadToken;$("error").hidden=true;$("galleryTotal").textContent="Загружаем галерею…";$("platform").disabled=$("category").disabled=true;
   try{
    const r=await fetch(new URL("data/gallery.json",base),{credentials:"omit",cache:"no-cache"});if(!r.ok)throw Error();
    const d=await r.json();if(!Array.isArray(d.items))throw Error();if(token!==loadToken)return;
    data=d.items.filter(x=>x&&typeof x==="object");
    makeOptions($("platform"),platforms);makeOptions($("category"),types);
    if(!data.some(row=>subjectOf(row)==="chat"))subject="all";
    for(const b of [...$("platformSegments").querySelectorAll("button"),...$("subjects").querySelectorAll("button"),$("allSubjects")])b.disabled=false;filter();
   }catch{if(token!==loadToken)return;viewer.hidden=true;$("empty").hidden=true;$("error").hidden=false;$("galleryTotal").textContent="Каталог недоступен."}
 }
 $("platform").onchange=$("category").onchange=()=>{subject="all";filter()};$("retry").onclick=load;
 for(const b of $("platformSegments").querySelectorAll("button"))b.onclick=()=>{
  const v=b.dataset.platform;
  $("platform").value=v==="archive"?"all":v;$("category").value=v==="archive"?"archive":"all";
  filter();
 };
 for(const b of $("subjects").querySelectorAll("button"))b.onclick=()=>{
   subject=subject===b.dataset.subject?"all":b.dataset.subject;
   filter();
 };
 $("allSubjects").onclick=()=>{subject="all";$("platform").value="all";$("category").value="all";filter()};
 $("fullscreen").onclick=()=>{
  const row=rows[index],url=safeUrl(row?.original||row?.image||row?.src||row?.video||(typeof row?.source==="string"?row.source:""),base);
  if(!url)return;
  const modal=$("fullDialog"),original=$("fullOriginal"),full=$("fullImage");
  if(typeOf(row)==="video"||typeof modal.showModal!=="function"){window.open(url,"_blank","noopener,noreferrer");return}
  $("fullTitle").textContent=row.title||"Оригинал";$("fullError").hidden=true;original.href=url;
  full.hidden=false;full.alt=String(row.title||"Оригинал");full.onerror=()=>{full.hidden=true;$("fullError").hidden=false};full.src=url;
  modal.showModal();$("fullClose").focus();
 };
 $("fullClose").onclick=()=>$("fullDialog").close();
 $("fullDialog").addEventListener("close",()=>{$("fullImage").removeAttribute("src");$("fullscreen").focus({preventScroll:true})});
 $("prev").onclick=()=>select(index-1);$("next").onclick=()=>select(index+1);
 $("pagePrev").onclick=()=>select(Math.max(0,(Math.floor(index/PAGE)-1)*PAGE));
 $("pageNext").onclick=()=>select(Math.min(rows.length-1,(Math.floor(index/PAGE)+1)*PAGE));
 $("gallery").addEventListener("keydown",ev=>{
   if(!rows.length||ev.target.closest("video,select,input,textarea"))return;
   if(["ArrowLeft","ArrowRight"].includes(ev.key)){ev.preventDefault();select(index+(ev.key==="ArrowRight"?1:-1),ev.target.closest("#thumbs")!=null)}
 });
 media.addEventListener("touchstart",ev=>{if(ev.target.closest("video")||ev.touches.length!==1){touch=null;return}const t=ev.touches[0];touch={x:t.clientX,y:t.clientY}},{passive:true});
 media.addEventListener("touchcancel",()=>touch=null,{passive:true});
 media.addEventListener("touchend",ev=>{if(!touch)return;const t=ev.changedTouches[0],dx=t.clientX-touch.x,dy=t.clientY-touch.y;touch=null;if(Math.abs(dx)>48&&Math.abs(dx)>Math.abs(dy)*1.3)select(index+(dx<0?1:-1))},{passive:true});
 function menu(open){$("menu").dataset.open=String(open);$("menuToggle").setAttribute("aria-expanded",String(open));$("menuToggle").setAttribute("aria-label",open?"Закрыть меню":"Открыть меню")}
 $("menuToggle").onclick=()=>menu($("menuToggle").getAttribute("aria-expanded")!=="true");
 document.addEventListener("keydown",ev=>{if(ev.key==="Escape")menu(false)});
 load();
})();
