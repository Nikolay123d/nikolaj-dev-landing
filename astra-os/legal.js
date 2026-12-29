"use strict";
(()=>{
 const modal=document.querySelector("#downloadDialog"), form=document.querySelector("#agreement");
 const box=document.querySelector("#allowStats"), choice=document.querySelector("#statsChoice");
 const terms=document.querySelector("#acceptTerms"), build=document.querySelector("#chosenBuild"), info=document.querySelector('#gateInfo');const standardInfo=info?.textContent||'Примите условия перед скачиванием.';
 function privateMode(){return navigator.globalPrivacyControl||navigator.doNotTrack==="1"||window.doNotTrack==="1"}
 const explanation=choice.querySelector("p"),privacy=explanation?.querySelector("a");
 if(explanation&&privacy)explanation.replaceChildren(document.createTextNode("Быстрая загрузка через браузер включена по умолчанию. Если поставить галочку, сайт сначала получает и проверяет весь файл (это может занять время), затем передаёт его браузеру и учитывает получение. В любой момент можно перейти к прямой загрузке без статистики. "),privacy);
 let link;
 function open(a){
   if(modal.open||document.querySelector('a[data-astra-download][aria-busy="true"]'))return;
   link=a;form.reset();terms.checked=false;box.checked=false;
   const file=a.dataset.astraDownload.split("/").pop();
   const preview=a.dataset.experimental==="true";
   const rc=file==="AstraOS-1.1.1-rc7-Windows-x64.exe"?"RC7":file==="AstraOS-1.1.1-rc6-Windows-x64.exe"?"RC6":file==="AstraOS-1.1.1-rc5-Windows-x64.exe"?"RC5":file==="AstraOS-1.1.1-rc2-Windows-x64.exe"?"RC2":"RC1";
   build.textContent=preview?'Windows 1.1.1 '+rc+' · EXE · тест':({win:"Windows x64 · EXE",linux:"Ubuntu 24.04 · DEB"})[a.dataset.os]||
     (file.endsWith(".deb")?"Ubuntu · RC3 для Dot":file.includes("Chess")?"Шахматы · ZIP":"Исходники Linux · ZIP");
   if(info)info.textContent=preview?'Windows '+rc+' — предварительная версия без цифровой подписи. Silero CC BY-NC 4.0: только некоммерческое тестирование. Физический микрофон, чистая установка и длительная стабильность не подтверждены. Файл загружается напрямую с GitHub без отправки события в счётчик сайта.'+(rc==='RC7'?' Дословное распознавание 16/20 синтетических фраз; реальное окно Opera, физический микрофон, полный переход с профилем и чистая установка не проверены. --verify не является установкой.':rc==='RC6'?' Проверка установщика --verify не заменяет чистую установку или обновление. Известен отдельный сбой слишком тёмной 3D при нагрузке.':''):standardInfo;choice.hidden=preview||a.dataset.directOnly==='true'||!a.dataset.os||!!privateMode()||!window.fetch||!URL.createObjectURL||!window.ReadableStream;
   modal.showModal();terms.focus();
 }
 // Delegate so release cards loaded from a manifest use the same gate.
 document.addEventListener("click",ev=>{
   const a=ev.target.closest?.("a[data-astra-download]");
   if(a){ev.preventDefault();open(a)}
 });
 document.addEventListener("keydown",ev=>{
   const a=ev.target.closest?.("a[data-astra-download]");
   if(a&&(ev.key==="Enter"||ev.key===" ")){ev.preventDefault();open(a)}
 });
 document.querySelector("#closeGate").onclick=()=>modal.close();
 form.onsubmit=ev=>{
   ev.preventDefault();
   if(!link||!terms.checked||!modal.open)return;
   const detail={link,stats:!choice.hidden&&box.checked&&!privateMode()};
   modal.close();
   document.dispatchEvent(new CustomEvent("astra-download",{detail}));
 };
 window.addEventListener("pagehide",()=>{modal.close();form.reset()});
})();
