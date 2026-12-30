"use strict";
(()=>{
 const endpoint="https://astra-os-metrics.nikolay123d-astra.workers.dev";
 const form=document.querySelector("#stats"),status=document.querySelector("#status");
 const builds=["win-rc12","win-rc11","win-rc10","win-rc9", "win-rc8", "win-rc7", "win-beta", "linux-rc20"];
 if(form){
  form.hidden=false;
  status.textContent="Для просмотра введите ключ администратора.";
  const byId=id=>document.getElementById(id);
  const submit=form.querySelector("button");
  const show=(text,state)=>{status.textContent=text;status.dataset.state=state};
  function clear(){
   for(const id of [...builds,"winTotal","linuxTotal"])byId(id).textContent="—";
  }
  let pending=null;
  window.addEventListener("pagehide",()=>{
   pending?.abort();pending=null;clear();byId("token").value="";submit.disabled=false;
   show("Для просмотра введите ключ администратора.","");
  });
  form.addEventListener("submit",async e=>{
   e.preventDefault();
   if(pending)return;
   const token=byId("token"),key=token.value.trim();token.value="";
   clear();
   if(!key){show("Введите ключ администратора.","error");return}
   const request=pending=new AbortController(),timer=setTimeout(()=>request.abort(),15000);
   submit.disabled=true;
   show("Получаю статистику…","loading");
   try{
    const r=await fetch(endpoint+"/stats",{method:"POST",headers:{Authorization:"Bearer "+key},signal:request.signal,cache:"no-store",redirect:"error",credentials:"omit",referrerPolicy:"no-referrer"});
    if(!r.ok){show(r.status===401?"Проверьте ключ администратора.":"Ошибка сервиса "+r.status,"error");return}
    const {day,totals}=await r.json();
    if(pending!==request)return;
    if(!/^\d{4}-\d{2}-\d{2}$/.test(day)||!totals||typeof totals!=="object"||Array.isArray(totals))throw Error();
    const present=k=>Object.prototype.hasOwnProperty.call(totals,k);
    if(!builds.every(k=>!present(k)||(Number.isSafeInteger(totals[k])&&totals[k]>=0)))throw Error();
    for(const id of builds)if(present(id))byId(id).textContent=totals[id].toLocaleString("ru-RU");
    for(const os of ["win","linux"]){const ids=builds.filter(k=>k.startsWith(os+"-"));if(ids.every(present)){const n=ids.reduce((sum,k)=>sum+totals[k],0);if(Number.isSafeInteger(n))byId(os+"Total").textContent=n.toLocaleString("ru-RU")}}
    const now=new Date().toLocaleTimeString("ru-RU",{timeZone:"Europe/Prague",hour:"2-digit",minute:"2-digit"});
    show(day.split("-").reverse().join(".")+" · обновлено в "+now+" по Праге","ok");
   }catch{if(pending===request)show(request.signal.aborted?"Счётчик не ответил за 15 секунд.":"Не удалось получить данные со счётчика.","error")}
   finally{clearTimeout(timer);if(pending===request){pending=null;submit.disabled=false}}
  });
  return;
 }
 // Native download starts immediately; do not collect visitor identifiers.
 const panel=document.createElement("section");panel.id="astraDownloadStatus";panel.hidden=true;panel.setAttribute("aria-label","Скачивание");panel.className="astra-download-status";
 const title=document.createElement("h2");title.textContent="Скачивание Astra OS";
 const message=document.createElement("p");message.setAttribute("role","status");message.setAttribute("aria-live","polite");
 const actions=document.createElement("div");actions.className="astra-download-actions";
 const close=document.createElement("button");close.type="button";close.textContent="Закрыть";close.onclick=()=>{panel.hidden=true};actions.append(close);panel.append(title,message,actions);document.body.append(panel);
 function privateMode(){return navigator.globalPrivacyControl||navigator.doNotTrack==="1"||window.doNotTrack==="1"}
 window.addEventListener("pagehide",()=>{panel.hidden=true});
 document.addEventListener("astra-download",ev=>{
  if(!window.consumeDownload117?.(ev.detail))return;
  const {link:a}=ev.detail;
  const url=new URL(a.dataset.astraDownload,document.baseURI).href;
  const build=new Map([["https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc12.1/AstraOS-1.1.1-rc12.1-Windows-x64.exe", "win-rc12"], ["https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc11/AstraOS-1.1.1-rc11-Windows-x64.exe", "win-rc11"], ["https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc10/AstraOS-1.1.1-rc10-Windows-x64.exe", "win-rc10"], ["https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc9/AstraOS-1.1.1-rc9-Windows-x64.exe", "win-rc9"], ["https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc8/AstraOS-1.1.1-rc8-Windows-x64.exe", "win-rc8"], ["https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc7/AstraOS-1.1.1-rc7-Windows-x64.exe", "win-rc7"], ["downloads/AstraOS-1.1.0-Windows-x64.exe", "win-beta"], ["downloads/astra-os_1.1.0~rc20_amd64.deb", "linux-rc20"]]).get(a.dataset.astraDownload);
  if(build&&!privateMode()&&window.fetch){
   fetch(endpoint+"/totals/"+build,{method:"POST",credentials:"omit",referrerPolicy:"no-referrer",keepalive:true,redirect:"error",cache:"no-store"}).catch(()=>{});
  }
  const link=document.createElement("a");link.href=url;link.download="";link.rel="noreferrer";document.body.append(link);link.click();link.remove();
  message.textContent="Файл передан браузеру. Ход загрузки смотрите в разделе «Загрузки» браузера.";panel.hidden=false;
 });
})();
