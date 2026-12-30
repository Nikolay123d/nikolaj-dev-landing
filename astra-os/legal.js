"use strict";
(()=>{
 const modal=document.querySelector("#downloadDialog"), form=document.querySelector("#agreement");
 const box=document.querySelector("#allowStats"), choice=document.querySelector("#statsChoice");
 const notice=document.querySelector("#readTotals");
 const terms=document.querySelector("#acceptTerms"), build=document.querySelector("#chosenBuild"), info=document.querySelector('#gateInfo');const standardInfo=info?.textContent||'Примите условия перед скачиванием.';
 function privateMode(){return navigator.globalPrivacyControl||navigator.doNotTrack==="1"||window.doNotTrack==="1"}
 const explanation=choice.querySelector("p"),privacy=explanation.querySelector("a");
 const submit=form.querySelector('button[type="submit"]');
 let link,actual,eligible,ticket;
 function sync(){submit.disabled=!terms.checked||!notice.checked}
 function reset(){form.reset();terms.checked=notice.checked=box.checked=false;box.disabled=false;ticket=null;sync()}
 terms.onchange=notice.onchange=box.onchange=sync;
 modal.onclose=()=>{link=null;reset()};
 reset();
 function open(a){
   if(modal.open||document.querySelector('a[data-astra-download][aria-busy="true"]'))return;
   reset();link=a;actual=a.dataset.astraDownload;
   const file=actual.split("/").pop();
   const preview=a.dataset.experimental==="true";
   const rc=file==="AstraOS-1.1.1-rc12.1-Windows-x64.exe"?"12":file.match(/-rc([0-9]+)-Windows-x64[.]exe$/i)?.[1];
   const request=(actual==="https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc7/AstraOS-1.1.1-rc7-Windows-x64.exe"||actual==="https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc8/AstraOS-1.1.1-rc8-Windows-x64.exe"||actual==="https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc9/AstraOS-1.1.1-rc9-Windows-x64.exe"||actual==="https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc10/AstraOS-1.1.1-rc10-Windows-x64.exe"||actual==="https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc11/AstraOS-1.1.1-rc11-Windows-x64.exe"||actual==="https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc12.1/AstraOS-1.1.1-rc12.1-Windows-x64.exe") && a.dataset.os==="win" && preview;
   const receipt=!preview&&a.dataset.directOnly!=="true"&&["win","linux"].includes(a.dataset.os)&&
     new URL(actual,document.baseURI).origin===location.origin&&!!URL.createObjectURL&&!!window.ReadableStream;
   eligible=(request||receipt)&&!privateMode()&&!!window.fetch;
   build.textContent=preview?"Windows 1.1.1 RC"+(rc==="12"?"12.1":rc)+" · EXE · тест":({win:"Windows x64 · EXE",linux:"Ubuntu · DEB"})[a.dataset.os]||file;
   if(info)info.textContent=preview?"Предварительная версия без цифровой подписи. Silero CC BY-NC 4.0 допускает только некоммерческое тестирование. Живой микрофон, чистая установка и длительная стабильность не подтверждены."+
     (rc==="6"?" У RC6 известен сбой слишком тёмной 3D при нагрузке.":"")+(rc==="9"||rc==="10"||rc==="11"||rc==="12"?" До первого входа нужно разрешить поиск в интернете и управление ПК. Согласие запоминается. Права можно отключить отдельно после входа. Для входа без этих разрешений выберите RC7. " + (rc==="12"?"В RC11 Opera проверялась на тестовой странице. Для RC12.1 проверка Opera не подтверждена":rc==="11"?"Opera проверялась на тестовой странице":"Реальная Opera не проверена") + ". Учёт разных IP по желанию.":"")+(rc==="8"?" Первый вход в сам RC8 требует оба разрешения (поиск и управление ПК), отключение по отдельности после входа. Без этого выберите RC7. Реальная Opera не проверена. Учёт разных IP по желанию.":""):standardInfo;
   choice.hidden=false;box.disabled=!eligible;
   const details=privateMode()?"Браузер запрещает отслеживание. Сайт не отправит статистику. Скачивание доступно напрямую.":
    !eligible?"Отдельный учёт разных IP недоступен. Ссылки вне сайта работают по правилам соответствующей платформы.":
    request?"Автор учитывает в Cloudflare запросы на скачивание RC"+rc+". Переход на GitHub не подтверждает получение файла.":
    "После получения и проверки файла браузером сайт отправит в Cloudflare событие загрузки. Установка не проверяется.";
   explanation.replaceChildren(document.createTextNode(details+(eligible?" Только с этой отметкой в отдельной таблице сохраняется суточная метка без открытого IP. Общий счётчик запросов работает и без отметки. ":" ")),privacy);
   modal.showModal();terms.focus();
 }
 window.consumeDownload117=detail=>{
   if(!ticket||ticket!==detail||!terms.checked||!notice.checked)return false;
   ticket=null;return true;
 };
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
   if(!link||!terms.checked||!notice.checked||submit.disabled||!modal.open||link.dataset.astraDownload!==actual)return;
   const detail=Object.freeze({link,stats:box.checked&&!box.disabled&&eligible&&!privateMode()});
   link=null;submit.disabled=true;
   ticket=detail;
   try{document.dispatchEvent(new CustomEvent("astra-download",{detail}))}
   finally{ticket=null;modal.close();reset()}
 };
 window.addEventListener("pagehide",()=>{modal.close();link=null;reset()});
})();
