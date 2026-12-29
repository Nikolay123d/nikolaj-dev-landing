"use strict";
(()=>{
  const boxes=[...document.querySelectorAll("[data-astra-terms]")];
  const links=[...document.querySelectorAll("a[data-astra-download]")];
  let agreed=false;
  const blockedByBrowser=()=>navigator.globalPrivacyControl===true||navigator.doNotTrack==="1"||window.doNotTrack==="1";
  const backendReady=document.documentElement.dataset.astraAnalytics==="enabled";
  let analytics=false;
  function updateAgreement(checked){
    agreed=checked;
    for(const box of boxes)box.checked=agreed;
    for(const link of links){
      if(agreed){link.href=link.dataset.astraDownload;link.setAttribute("aria-disabled","false");link.removeAttribute("role");}
      else{link.removeAttribute("href");link.setAttribute("role","link");link.setAttribute("aria-disabled","true");}
    }
    if(agreed)document.querySelectorAll(".astra-gate-status").forEach(el=>{el.textContent="";el.classList.remove("astra-gate-error");});
  }
  function warn(link,event){
    if(agreed)return;
    event.preventDefault();event.stopImmediatePropagation();
    const panel=link.closest("section")?.querySelector("[data-astra-terms-panel]")||document.querySelector("#terms-download");
    if(panel){const status=panel.querySelector(".astra-gate-status");status.textContent="Сначала прочитайте и примите пользовательское соглашение.";status.classList.add("astra-gate-error");panel.querySelector("[data-astra-terms]")?.focus();panel.scrollIntoView({block:"center",behavior:"auto"});}
  }
  for(const box of boxes){box.disabled=false;box.addEventListener("change",()=>updateAgreement(box.checked));}
  updateAgreement(false);
  document.addEventListener("click",event=>{const link=event.target.closest?.("[data-astra-download]");if(link)warn(link,event);},true);
  document.addEventListener("keydown",event=>{const link=event.target.closest?.("[data-astra-download]");if(link&&["Enter"," "].includes(event.key))warn(link,event);},true);
  // Deliberately page-session only. No cookie, localStorage or consent telemetry.
  const mode=()=>backendReady&&!blockedByBrowser()&&analytics;
  const accept=document.querySelector("#astra-analytics-accept"),reject=document.querySelector("#astra-analytics-reject"),status=document.querySelector("#astra-analytics-status");
  function show(){if(!status)return;const dnt=blockedByBrowser();if(accept){accept.disabled=!backendReady||dnt;accept.setAttribute("aria-pressed",String(mode()));}if(reject)reject.setAttribute("aria-pressed",String(!mode()));status.textContent=!backendReady?"Дополнительная статистика сейчас приостановлена.":dnt?"Настройки приватности вашего браузера запрещают статистику.":mode()?"Вы разрешили статистику на этой странице.":"Дополнительная статистика отключена.";}
  function setAnalytics(allow){analytics=!!allow&&backendReady&&!blockedByBrowser();show();document.dispatchEvent(new Event("astra-analytics-change"));}
  if(accept)accept.addEventListener("click",()=>setAnalytics(true));
  if(reject)reject.addEventListener("click",()=>setAnalytics(false));
  window.astraLegal=Object.freeze({downloadAllowed:()=>agreed,analyticsAllowed:mode});
  show();
})();
