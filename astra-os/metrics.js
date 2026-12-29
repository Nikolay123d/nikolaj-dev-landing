"use strict";
(()=>{
 const endpoint="https://astra-os-metrics.nikolay123d-astra.workers.dev";
 const form=document.querySelector("#stats"),status=document.querySelector("#status");
 const keys=["visit","unique","win","linux","winTotal","linuxTotal"];
 if(form){
  form.hidden=false;
  status.textContent="Для просмотра введите ключ администратора.";
  form.addEventListener("submit",async e=>{
   e.preventDefault();
   const token=document.getElementById("token");
   const headers={Authorization:"Bearer "+token.value.trim()};token.value="";
   for(const id of keys)document.getElementById(id).textContent="—";
   try{
    const r=await fetch(endpoint+"/stats",{method:"POST",headers,cache:"no-store",redirect:"error",credentials:"omit",referrerPolicy:"no-referrer"});
    if(!r.ok){status.textContent=r.status===401?"Проверьте ключ.":"Ошибка сервиса "+r.status;return}
    const data=await r.json();
    if(!keys.every(k=>Number.isSafeInteger(data.counts[k])))throw Error();
    for(const id of keys)document.getElementById(id).textContent=data.counts[id].toLocaleString("ru-RU");
    status.textContent=data.day+" · с начала суток по Праге";
   }catch{status.textContent="Не удалось получить данные со счётчика."}
  });
  return;
 }
 const allowed=()=>window.astraLegal?.analyticsAllowed()===true;
 const ping=kind=>{if(allowed())return fetch(endpoint+"/"+kind,{method:"POST",credentials:"omit",referrerPolicy:"no-referrer",keepalive:true,redirect:"error"}).catch(()=>{});};
 let visitSent=false;
 const maybeVisit=()=>{if(!visitSent&&allowed()&&!document.prerendering){visitSent=true;ping("visit");}};
 document.addEventListener("astra-analytics-change",maybeVisit);
 document.addEventListener("prerenderingchange",maybeVisit,{once:true});
 maybeVisit();
 // Only count a complete file fetched by this page. Direct links still work without JS.
 for(const a of document.querySelectorAll("a[data-os]")){
  const kind=a.dataset.os;
  if(!["win","linux"].includes(kind)||!a.hasAttribute("download")||!window.fetch||!URL.createObjectURL)continue;
  a.addEventListener("click",async ev=>{
   if(window.astraLegal?.downloadAllowed()!==true){ev.preventDefault();return;}
   if(ev.button||ev.altKey||ev.ctrlKey||ev.shiftKey||ev.metaKey)return;
   ev.preventDefault();
   if(a.getAttribute("aria-busy")==="true")return;
   const old=a.innerHTML;
   a.setAttribute("aria-busy","true");a.textContent="Загружаю…";
   try{
    const r=await fetch(a.href,{credentials:"omit",redirect:"error"});
    if(r.status!==200)throw Error();
    const size=Number(r.headers.get("content-length"));
    let stream=r;
    if(size&&r.body&&window.TransformStream&&!r.headers.has("content-encoding")){
     let received=0,last=0;
     stream=new Response(r.body.pipeThrough(new TransformStream({transform(chunk,out){
      received+=chunk.byteLength;
      const percent=Math.min(99,Math.floor(100*received/size));
      if(percent>last){last=percent;a.textContent="Загружаю "+percent+"%"}
      out.enqueue(chunk);
     }})));
    }
    const blob=await stream.blob();
    const signature=new Uint8Array(await blob.slice(0,2).arrayBuffer());
    if(blob.size<100000||signature[0]!== (kind==="win"?77:33)||signature[1]!== (kind==="win"?90:60))throw Error();
    if(size&&!r.headers.has("content-encoding")&&size!==blob.size)throw Error();
    const link=document.createElement("a");
    link.href=URL.createObjectURL(blob);link.download=new URL(a.href).pathname.split("/").pop();
    document.body.append(link);link.click();link.remove();
    setTimeout(()=>URL.revokeObjectURL(link.href),90000);ping(kind);
   }catch{location.assign(a.href)}
   finally{a.removeAttribute("aria-busy");a.innerHTML=old}
  });
 }
})();
