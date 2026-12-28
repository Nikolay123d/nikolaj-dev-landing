"use strict";
(()=>{
 const endpoint="";
 const form=document.querySelector("#stats"),status=document.querySelector("#status");
 if(!endpoint){
  if(form)status.textContent="Счётчик пока не подключён. Данных о посетителях и скачиваниях нет.";
  return;
 }
 if(form){
  form.hidden=false;
  status.textContent="Введите ключ статистики.";
  form.addEventListener("submit",async e=>{
   e.preventDefault();
   const token=document.getElementById("token");
   const headers={Authorization:"Bearer "+token.value};token.value="";
   for(const id of ["visit","download"])document.getElementById(id).textContent="—";
   try{
    const r=await fetch(endpoint+"/stats",{method:"POST",headers,cache:"no-store",redirect:"error",credentials:"omit"});
    if(!r.ok){status.textContent=r.status===401?"Проверьте ключ.":"Ошибка сервиса "+r.status;return}
    const data=await r.json();
    for(const id of ["visit","download"])document.getElementById(id).textContent=data.counts[id]??0;
    status.textContent=data.day+" · с начала суток по Праге";
   }catch{status.textContent="Не удалось связаться со счётчиком."}
  });
 }else{
  if(navigator.globalPrivacyControl||navigator.doNotTrack==="1")return;
  const ping=kind=>fetch(endpoint+"/"+kind,{method:"POST",credentials:"omit",referrerPolicy:"no-referrer",keepalive:true}).catch(()=>{});
  ping("visit");document.querySelectorAll("a[data-os]").forEach(a=>a.addEventListener("click",()=>ping("download")));
 }
})();
