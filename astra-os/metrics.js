"use strict";
(()=>{
 const endpoint="https://astra-os-metrics.nikolay123d-astra.workers.dev";
 const form=document.querySelector("#stats"),status=document.querySelector("#status");
 const builds=["win-rc12","win-rc11","win-rc10","win-rc9", "win-rc8", "win-rc7", "win-beta", "linux-rc20"];
 const keys=["win","linux","winTotal","linuxTotal","rc7Requests","rc7Unique"];
 if(form){
  form.hidden=false;
  status.textContent="Для просмотра введите ключ администратора.";
  const byId=id=>document.getElementById(id);
  const submit=form.querySelector("button");
  const show=(text,state)=>{status.textContent=text;status.dataset.state=state};
  function clear(){
   for(const id of [...keys,...builds,"rc12Requests","rc12Unique","rc11Requests","rc11Unique","rc10Requests","rc10Unique","rc9Requests","rc9Unique","rc8Requests","rc8Unique","winRepeat","linuxRepeat"])byId(id).textContent="—";
   for(const os of ["win","linux"])byId(os+"Bar").hidden=true;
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
    const {day,counts,totals}=await r.json();
    if(pending!==request)return;
    if(!/^\d{4}-\d{2}-\d{2}$/.test(day)||!keys.every(k=>Number.isSafeInteger(counts[k])&&counts[k]>=0)||
       counts.win>counts.winTotal||counts.linux>counts.linuxTotal||counts.rc7Unique>counts.rc7Requests)throw Error();
    if(totals!==undefined){
     if(!totals||!builds.every(k=>((k==="win-rc10"||k==="win-rc11"||k==="win-rc12")&&!(k in totals))||(Number.isSafeInteger(totals[k])&&totals[k]>=0)))throw Error();
     for(const id of builds)if(id in totals)byId(id).textContent=totals[id].toLocaleString("ru-RU");
    }
    if("rc8Requests" in counts||"rc8Unique" in counts){
     if(!Number.isSafeInteger(counts.rc8Requests)||!Number.isSafeInteger(counts.rc8Unique)||
        counts.rc8Unique<0||counts.rc8Requests<counts.rc8Unique)throw Error();
     for(const id of ["rc8Requests","rc8Unique"])byId(id).textContent=counts[id].toLocaleString("ru-RU");
    }
    if("rc9Requests" in counts||"rc9Unique" in counts){
     if(!Number.isSafeInteger(counts.rc9Requests)||!Number.isSafeInteger(counts.rc9Unique)||
        counts.rc9Unique<0||counts.rc9Requests<counts.rc9Unique)throw Error();
     for(const id of ["rc9Requests","rc9Unique"])byId(id).textContent=counts[id].toLocaleString("ru-RU");
    }
    if("rc10Requests" in counts||"rc10Unique" in counts){
     if(!Number.isSafeInteger(counts.rc10Requests)||!Number.isSafeInteger(counts.rc10Unique)||
        counts.rc10Unique<0||counts.rc10Requests<counts.rc10Unique)throw Error();
     for(const id of ["rc10Requests","rc10Unique"])byId(id).textContent=counts[id].toLocaleString("ru-RU");
    }
    if("rc11Requests" in counts||"rc11Unique" in counts){
     if(!Number.isSafeInteger(counts.rc11Requests)||!Number.isSafeInteger(counts.rc11Unique)||
        counts.rc11Unique<0||counts.rc11Requests<counts.rc11Unique)throw Error();
     for(const id of ["rc11Requests","rc11Unique"])byId(id).textContent=counts[id].toLocaleString("ru-RU");
    }
    if("rc12Requests" in counts||"rc12Unique" in counts){
     if(!Number.isSafeInteger(counts.rc12Requests)||!Number.isSafeInteger(counts.rc12Unique)||
        counts.rc12Unique<0||counts.rc12Requests<counts.rc12Unique)throw Error();
     for(const id of ["rc12Requests","rc12Unique"])byId(id).textContent=counts[id].toLocaleString("ru-RU");
    }
    for(const id of keys)byId(id).textContent=counts[id].toLocaleString("ru-RU");
    for(const os of ["win","linux"]){
     const bar=byId(os+"Bar"),total=counts[os+"Total"];
     bar.max=total||1;bar.value=counts[os];bar.hidden=!total;
     byId(os+"Repeat").textContent=(total-counts[os]).toLocaleString("ru-RU");
    }
    const now=new Date().toLocaleTimeString("ru-RU",{timeZone:"Europe/Prague",hour:"2-digit",minute:"2-digit"});
    show(day.split("-").reverse().join(".")+" · обновлено в "+now+" по Праге","ok");
   }catch{if(pending===request)show(request.signal.aborted?"Счётчик не ответил за 15 секунд.":"Не удалось получить данные со счётчика.","error")}
   finally{clearTimeout(timer);if(pending===request){pending=null;submit.disabled=false}}
  });
  return;
 }
 // Native downloads start immediately. Buffered mode is a separate
 // transaction that counts only a validated, fully received installer.
 const panel=document.createElement("section");panel.id="astraDownloadStatus";panel.hidden=true;
 panel.setAttribute("aria-label","Скачивание");panel.className="astra-download-status";
 const title=document.createElement("h2");title.textContent="Скачивание Astra OS";
 const message=document.createElement("p");message.setAttribute("role","status");message.setAttribute("aria-live","polite");message.setAttribute("aria-atomic","true");
 const progress=document.createElement("progress");progress.max=100;progress.hidden=true;progress.setAttribute("aria-label","Получение файла");
 const actions=document.createElement("div");actions.className="astra-download-actions";
 function button(label){const b=document.createElement("button");b.type="button";b.textContent=label;return b}
 const fast=button("Скачать напрямую без метки IP"),cancel=button("Отменить"),close=button("Закрыть");
 actions.append(fast,cancel,close);panel.append(title,message,progress,actions);document.body.append(panel);
 let pending=null;
 function privateMode(){return navigator.globalPrivacyControl||navigator.doNotTrack==="1"||window.doNotTrack==="1"}
 function update(text,{loading=false,value=null,offer=false}={}){
  panel.hidden=false;message.textContent=text;progress.hidden=!loading;
  if(value===null)progress.removeAttribute("value");else progress.value=value;
  fast.hidden=!offer;cancel.hidden=!loading;close.hidden=loading;
 }
 function nativeDownload(request){
  const link=document.createElement("a");link.href=request.url;link.download="";link.rel="noreferrer";
  document.body.append(link);link.click();link.remove();
  finish(request);
  update("Файл передан браузеру. Ход загрузки смотрите в разделе «Загрузки» браузера.");
 }
 function finish(request){
  if(pending!==request)return false;
  clearTimeout(request.idleTimer);clearTimeout(request.totalTimer);
  request.link.removeAttribute("aria-busy");pending=null;return true;
 }
 function stop(request){
  if(pending!==request)return false;
  request.controller?.abort();return finish(request);
 }
 const mb=n=>(n/1000000).toLocaleString("ru-RU",{maximumFractionDigits:1})+" МБ";
 function touch(request){clearTimeout(request.idleTimer);request.idleTimer=setTimeout(()=>request.controller.abort(),30000)}
 let failed=null;
 fast.onclick=()=>{
  const request=pending||failed;
  if(!request)return;
  if(pending&&!stop(request))return;
  failed=null;
  nativeDownload(request);
 };
 cancel.onclick=()=>{if(pending&&stop(pending)){failed=null;update("Скачивание отменено. Файл не передан браузеру.")}};
 close.onclick=()=>{failed=null;panel.hidden=true};
 window.addEventListener("pagehide",()=>{if(pending)stop(pending);failed=null;panel.hidden=true});
 document.addEventListener("astra-download",async ev=>{
  if(pending)return;
  if(!window.consumeDownload117?.(ev.detail))return;
  const {link:a,stats}=ev.detail;
  const url=new URL(a.dataset.astraDownload,document.baseURI).href,kind=a.dataset.os;
  failed=null;
  const request={link:a,url,kind};
  // Only successful submission of both required boxes reaches this handler.
  // Count a request once, even if a buffered download falls back to native.
  const build=new Map([["https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc12.1/AstraOS-1.1.1-rc12.1-Windows-x64.exe", "win-rc12"], ["https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc11/AstraOS-1.1.1-rc11-Windows-x64.exe", "win-rc11"], ["https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc10/AstraOS-1.1.1-rc10-Windows-x64.exe", "win-rc10"], ["https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc9/AstraOS-1.1.1-rc9-Windows-x64.exe", "win-rc9"], ["https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc8/AstraOS-1.1.1-rc8-Windows-x64.exe", "win-rc8"], ["https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc7/AstraOS-1.1.1-rc7-Windows-x64.exe", "win-rc7"], ["downloads/AstraOS-1.1.0-Windows-x64.exe", "win-beta"], ["downloads/astra-os_1.1.0~rc20_amd64.deb", "linux-rc20"]]).get(a.dataset.astraDownload);
  if(build&&!privateMode()&&window.fetch){
   fetch(endpoint+"/totals/"+build,{method:"POST",credentials:"omit",referrerPolicy:"no-referrer",keepalive:true,redirect:"error",cache:"no-store"}).catch(()=>{});
  }
  if(url==="https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc7/AstraOS-1.1.1-rc7-Windows-x64.exe"||url==="https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc8/AstraOS-1.1.1-rc8-Windows-x64.exe"||url==="https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc9/AstraOS-1.1.1-rc9-Windows-x64.exe"||url==="https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc10/AstraOS-1.1.1-rc10-Windows-x64.exe"||url==="https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc11/AstraOS-1.1.1-rc11-Windows-x64.exe"||url==="https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc12.1/AstraOS-1.1.1-rc12.1-Windows-x64.exe"){
   nativeDownload(request);
   if(stats===true&&kind==="win"&&a.dataset.experimental==="true"&&!privateMode()&&window.fetch){
    fetch(endpoint+(url==="https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc12.1/AstraOS-1.1.1-rc12.1-Windows-x64.exe"?"/win-rc12-request?optin=1":url==="https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc11/AstraOS-1.1.1-rc11-Windows-x64.exe"?"/win-rc11-request?optin=1":url==="https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc10/AstraOS-1.1.1-rc10-Windows-x64.exe"?"/win-rc10-request?optin=1":url==="https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc9/AstraOS-1.1.1-rc9-Windows-x64.exe"?"/win-rc9-request?optin=1":url==="https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc8/AstraOS-1.1.1-rc8-Windows-x64.exe"?"/win-rc8-request?optin=1":"/win-rc7-request?optin=1"),{method:"POST",credentials:"omit",referrerPolicy:"no-referrer",keepalive:true,redirect:"error",cache:"no-store"}).catch(()=>{});
   }
   return;
  }
  if(a.dataset.directOnly==="true"){nativeDownload(request);return}
  if(!stats||privateMode()||!["win","linux"].includes(kind)||!window.fetch||!URL.createObjectURL||!window.ReadableStream){
   nativeDownload(request);return;
  }
  pending=request;request.controller=new AbortController();
  a.setAttribute("aria-busy","true");touch(request);
  request.totalTimer=setTimeout(()=>request.controller.abort(),10*60*1000);
  update("Подключаемся к серверу. Получаю установщик…",{loading:true,offer:true});
  try{
   const r=await fetch(url,{credentials:"omit",redirect:"error",signal:request.controller.signal,referrerPolicy:"no-referrer"});
   if(pending!==request)return;
   if(r.status!==200||!r.body)throw Error();
   const length=Number(r.headers.get("content-length")),maxSize=256*1024*1024;
   const size=Number.isSafeInteger(length)&&length>0&&!r.headers.has("content-encoding")?length:null;
   if(size!==null&&size>maxSize)throw Error();
   const reader=r.body.getReader(),chunks=[];
   let received=0,lastPaint=0;touch(request);
   while(true){
    const {done,value}=await reader.read();
    if(pending!==request)return;
    if(done)break;
    received+=value.byteLength;touch(request);
    if(received>maxSize||(size!==null&&received>size))throw Error();
    chunks.push(value);
    const now=performance.now();
    if(now-lastPaint>=400){
     const percent=size!==null?Math.min(100,Math.floor(100*received/size)):null;
     update("Получено "+mb(received)+(size!==null?" из "+mb(size)+" · "+percent+"%":" · размер ответа неизвестен"),{loading:true,value:percent,offer:true});
     lastPaint=now;
    }
   }
   const blob=new Blob(chunks);
   const signature=new Uint8Array(await blob.slice(0,2).arrayBuffer());
   if(pending!==request)return;
   if(blob.size<100000||signature[0]!==(kind==="win"?77:33)||signature[1]!==(kind==="win"?90:60))throw Error();
   if(size!==null&&size!==blob.size)throw Error();
   const link=document.createElement("a"),objectURL=URL.createObjectURL(blob);
   link.href=objectURL;link.download=new URL(url).pathname.split("/").pop();
   document.body.append(link);link.click();link.remove();
   setTimeout(()=>URL.revokeObjectURL(objectURL),90000);
   finish(request);
   update("Файл получен ("+mb(blob.size)+") и передан браузеру. Сохранение смотрите в разделе «Загрузки».");
   // Exactly one POST after consent, never on a cancelled, direct or failed transfer.
   if(!privateMode())fetch(endpoint+"/"+kind,{method:"POST",credentials:"omit",referrerPolicy:"no-referrer",keepalive:true,redirect:"error"}).catch(()=>{});
  }catch{
   if(pending!==request)return;
   const timedOut=request.controller.signal.aborted;stop(request);failed=request;
   update(timedOut?"Получение файла не завершилось вовремя. Можно скачать напрямую без метки IP.":"Не удалось получить или проверить файл. Можно скачать напрямую без метки IP.",{offer:true});
  }
 });
})();
