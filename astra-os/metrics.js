"use strict";
(()=>{
 const endpoint="https://astra-os-metrics.nikolay123d-astra.workers.dev";
 const form=document.querySelector("#stats"),status=document.querySelector("#status");
 const keys=["win","linux","winTotal","linuxTotal"];
 if(form){
  form.hidden=false;
  status.textContent="Для просмотра введите ключ администратора.";
  const byId=id=>document.getElementById(id);
  const submit=form.querySelector("button");
  const show=(text,state)=>{status.textContent=text;status.dataset.state=state};
  function clear(){
   for(const id of [...keys,"winRepeat","linuxRepeat"])byId(id).textContent="—";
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
    const {day,counts}=await r.json();
    if(pending!==request)return;
    if(!/^\d{4}-\d{2}-\d{2}$/.test(day)||!keys.every(k=>Number.isSafeInteger(counts[k])&&counts[k]>=0)||
       counts.win>counts.winTotal||counts.linux>counts.linuxTotal)throw Error();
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
 document.addEventListener("astra-download",async ev=>{
   const {link:a,stats}=ev.detail;
   const url=new URL(a.dataset.astraDownload,document.baseURI).href, kind=a.dataset.os;
   function direct(){
    const directLink=document.createElement("a");
    directLink.href=url;directLink.download="";directLink.rel="noreferrer";
    document.body.append(directLink);directLink.click();directLink.remove();
   }
   if(!stats||!["win","linux"].includes(kind)||!window.fetch||!URL.createObjectURL){
     direct();return;
   }
   if(a.getAttribute("aria-busy")==="true")return;
   const old=a.innerHTML;
   a.setAttribute("aria-busy","true");a.textContent="Загружаю…";
   try{
    const r=await fetch(url,{credentials:"omit",redirect:"error"});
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
    link.href=URL.createObjectURL(blob);link.download=new URL(url).pathname.split("/").pop();
    document.body.append(link);link.click();link.remove();
    setTimeout(()=>URL.revokeObjectURL(link.href),90000);fetch(endpoint+"/"+kind,{method:"POST",credentials:"omit",referrerPolicy:"no-referrer",keepalive:true,redirect:"error"}).catch(()=>{});
   }catch{direct()}
   finally{a.removeAttribute("aria-busy");a.innerHTML=old}
  });
})();
