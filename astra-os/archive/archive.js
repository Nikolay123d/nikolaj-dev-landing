"use strict";
(()=>{
const $=s=>document.querySelector(s),list=$("#releaseList"),legacy=$("#legacyList"),count=$("#archiveCount"),accept=$("#acceptArchive");
let data,platform="all";
const acknowledged=$("#statsArchive");
const ready=()=>accept.checked&&acknowledged.checked;
function sync(){for(const b of document.querySelectorAll("button[data-download]"))b.disabled=!ready()}
function reset(){accept.checked=acknowledged.checked=false;sync()}
function pointToConsent(){
 const missing=!accept.checked?accept:acknowledged;
 missing.focus({preventScroll:true});missing.scrollIntoView({block:"center"});
}
function transfer(url){if(!ready()){pointToConsent();return}reset();location.assign(url)}
function focusDisabled(e){
 if(!ready()&&e.target.closest?.("button[data-download]:disabled")){e.preventDefault();pointToConsent()}
}
document.addEventListener("pointerdown",focusDisabled,true);
document.addEventListener("click",focusDisabled,true);
window.addEventListener("hashchange",()=>{if(location.hash==="#acceptArchive"&&!ready())pointToConsent()});
function gated(label,url){
 const b=make("button","",label);b.type="button";b.disabled=!ready();b.dataset.download=url;
 b.addEventListener("click",()=>transfer(url));return b
}

const make=(tag,cls,value)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(value!=null)n.textContent=String(value);return n};
function url(s){if(typeof s!=="string")return null;if(/^https:\/\/github\.com\/Nikolay123d\/(?:astra-os|nikolaj-dev-landing)\//i.test(s))return s;return /^(?:downloads\/|qa-|win|rc)[A-Za-z0-9._~\/-]+$/.test(s)&&!s.includes("..")?"../"+s:null}
function anchor(label,target){const u=url(target);if(!u)return null;if(/[.](exe|deb|zip|msi|appimage|rpm|tar[.]gz)([?#]|$)/i.test(u))return gated(label,u);const a=make("a","",label);a.href=u;if(u.startsWith("https:"))a.rel="noopener noreferrer";return a}
function put(p,n){if(n)p.append(n)}
function assetCard(a,label,allow=true){if(!a||!a.filename)return null;const d=make("div","asset"),sha=String(a.sha256||"");d.append(make("strong","",label+" · "+a.filename),make("small","",Number.isFinite(a.size_bytes)?(a.size_bytes/1000000).toLocaleString("ru-RU",{maximumFractionDigits:2})+" МБ":"Размер не подтверждён"));
d.append(make("code","",/^[0-9a-f]{64}$/i.test(sha)?"SHA-256: "+sha:"SHA-256 не подтверждён"));
const links=make("div","links"),dest=url(a.url||a.github_url);if(dest&&allow){const b=make("button","","Скачать файл");b.type="button";b.disabled=!ready();b.dataset.download=dest;b.addEventListener("click",()=>{transfer(dest)});links.append(b)}
put(links,anchor("Файл SHA-256",a.sha256_url));if(allow&&a.github_url&&a.github_url!==a.url){const b=make("button","","Загрузить с GitHub");b.type="button";b.disabled=!ready();const gh=url(a.github_url);if(gh){b.dataset.download=gh;b.addEventListener("click",()=>{transfer(gh)});links.append(b)}}d.append(links);return d}
function accordion(title,sub,label,cls){const details=make("details","release"),summary=make("summary"),heading=make("span","release-title");heading.append(make("strong","",title),make("small","",sub));summary.append(heading,make("span","badge "+cls,label));const body=make("div","release-body");details.append(summary,body);return{details,body}}
function release(r){const states={published:"Опубликованная RC",beta:"Опубликованная beta",archived:"Архив",experimental:"Экспериментальная",not_published:"Не опубликовано"};const st=Object.hasOwn(states,r.status)?r.status:"unknown";const a=accordion(r.version,r.platform+(r.arch?" · "+r.arch:""),states[st]||"Статус не подтверждён",st);if(r.current)a.body.append(make("p","","Текущая доступная предварительная сборка для "+r.platform+"."));if(r.os||r.published_at)a.body.append(make("p","",[r.os,r.published_at?.slice(0,10)].filter(Boolean).join(" · ")));if(Array.isArray(r.notes)){const ul=make("ul");r.notes.forEach(n=>ul.append(make("li","",n)));a.body.append(ul)}
if(st!=="not_published"&&st!=="unknown"){const allow=st!=="experimental"&&r.id!=="windows-rc1-111";put(a.body,assetCard(r.download,"Установщик",allow));put(a.body,assetCard(r.source,"Исходники",allow));for(const e of r.extras||[])put(a.body,assetCard(e,"Дополнительный материал",allow));if(!allow&&r.download)a.body.append(make("p","","Экспериментальный файл доступен через официальную страницу релиза, не является рекомендованной сборкой."))}if(!r.download)a.body.append(make("p","","Готовая сборка для загрузки не подтверждена."));const links=make("div","links");for(const e of r.evidence||[])put(links,anchor(e.label,e.url));if(links.childElementCount)a.body.append(links);return a.details}
function legacyInfo(f){const p=/Windows|Chess/i.test(f.filename)?"Windows":"Linux",v=f.filename.match(/1\.0\.\d+/)?.[0]||"Ранние версии без номера";return{p,v}}
function render(){list.replaceChildren();legacy.replaceChildren();const rs=data.releases.filter(r=>platform==="all"||r.platform===platform),assets=data.legacy_assets.filter(a=>platform==="all"||legacyInfo(a).p===platform);for(const r of rs)list.append(release(r));if(!rs.length)list.append(make("p","empty","Нет выпусков для этой платформы."));const groups=new Map;for(const asset of assets){const {p,v}=legacyInfo(asset),k=p+"|"+v;if(!groups.has(k))groups.set(k,{p,v,assets:[]});groups.get(k).assets.push(asset)}for(const {p,v,assets:group} of [...groups.values()].sort((a,b)=>a.p.localeCompare(b.p)||b.v.localeCompare(a.v,"ru",{numeric:true}))){const a=accordion(v,p+" · "+group.length+" файл(ов)","Архив","archived");for(const asset of group){const entry=assetCard(asset,/\.zip$/i.test(asset.filename)&&!asset.filename.includes("Chess")?"Исходники":"Файл");if(entry){const gh="https://github.com/Nikolay123d/nikolaj-dev-landing/blob/main/astra-os/downloads/"+encodeURIComponent(asset.filename);put(entry.querySelector(".links"),anchor("Архив на GitHub",gh));a.body.append(entry)}}legacy.append(a.details)}if(!assets.length)legacy.append(make("p","empty","Ранних файлов для этой платформы нет."));count.textContent=rs.length+" выпусков · "+assets.length+" ранних файлов";}
for(const b of document.querySelectorAll("[data-platform]"))b.addEventListener("click",()=>{platform=b.dataset.platform;for(const y of document.querySelectorAll("[data-platform]"))y.setAttribute("aria-pressed",String(y===b));if(data)render()});
accept.onchange=acknowledged.onchange=sync;
window.addEventListener("pageshow",()=>{reset();if(location.hash==="#acceptArchive")pointToConsent()});reset();
fetch("../data/releases.json",{cache:"no-cache"}).then(r=>{if(!r.ok)throw Error("HTTP");return r.json()}).then(d=>{if(!Array.isArray(d.releases)||!Array.isArray(d.legacy_assets))throw Error("schema");data=d;render()}).catch(()=>{count.textContent="Не удалось загрузить список. Откройте реестр выпусков ниже или GitHub Releases."});
})();
