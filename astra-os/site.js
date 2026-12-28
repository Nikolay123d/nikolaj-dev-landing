"use strict";
const shots={
 "linux-desktop":["Отдельная голограмма Astra OS поверх рабочего стола Ubuntu","Astra OS 1.0.2 beta 3 на Ubuntu 24.04 (X11). Отдельное 3D-окно поверх браузера, основное окно чата свёрнуто. Проверка выполнена в тестовом профиле.",1600,1000],
 "linux-chat":["Реальный чат Astra OS в Ubuntu 24.04","Astra OS 1.0.2 beta 3 на Ubuntu 24.04. Подлинный снимок установленного приложения: тестовый ответ имитирован, реальный API-ключ не использован.",1280,800],
 "linux-gate":["Первый запуск Astra OS в Linux","Первый запуск Ubuntu: интерфейс подключения ключа. Реальных секретов на снимке нет.",1280,800],
 "linux-working":["Астра за компьютером в Linux","Подлинная анимация 3D-модели во время тестового запроса: Астра садится за монитор, затем возвращается в положение стоя.",1280,800],
 "linux-browser":["Отдельное окно браузера Astra OS в Linux","Отдельное окно браузера в тесте beta 3: открыта публичная страница Example Domain.",1120,780],
 "chat":["Astra OS в Windows. Чат и 3D-голограмма","Окно Windows в тестовом профиле. Ответ и задержка смоделированы для проверки интерфейса.",1920,975],
 "gate":["Первое подключение провайдера в Windows","Первый запуск в Windows. Выберите провайдера и проверьте ключ.",1920,975]
};
const buttons=document.querySelectorAll("[data-page]");
const caption=document.querySelector("#caption"),shot=document.querySelector("#shot"),zoom=document.querySelector("#zoom");
buttons.forEach(b=>b.onclick=()=>{
 const entry=shots[b.dataset.page];if(!entry)return;
 buttons.forEach(el=>el.setAttribute("aria-pressed",String(el===b)));
 shot.width=entry[2];shot.height=entry[3];shot.alt=entry[0];
 zoom.href=b.dataset.page+".png?v=1023";shot.src=zoom.href;
 caption.textContent=entry[1];
});
