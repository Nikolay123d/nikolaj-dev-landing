"use strict";
const buttons=document.querySelectorAll("[data-page]");
const caption=document.querySelector("#caption"), text=caption.textContent;
const shot=document.querySelector("#shot");
buttons.forEach(b=>b.onclick=()=>{
 const chat=b.dataset.page==="chat";
 buttons.forEach(el=>el.setAttribute("aria-pressed",String(el===b)));
 shot.src=document.querySelector("#zoom").href=b.dataset.page+".png?v=102";
 shot.alt=chat?"Astra OS в Windows. Чат и 3D-голограмма":"Первое подключение провайдера";
 caption.textContent=chat?text:"Первый запуск в Windows. Выберите провайдера и проверьте ключ.";
});
