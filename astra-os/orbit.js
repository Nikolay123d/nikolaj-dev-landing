"use strict";
const shots={
 "linux-desktop":["Отдельная голограмма Astra OS поверх рабочего стола Ubuntu","Astra OS 1.0.2 beta 3 на Ubuntu 24.04 (X11). Отдельное 3D-окно поверх браузера, основное окно чата свёрнуто. Проверка выполнена в тестовом профиле.",1600,1000],
 "linux-chat":["Реальный чат Astra OS в Ubuntu 24.04","Astra OS 1.0.2 beta 3 на Ubuntu 24.04. Подлинный снимок установленного приложения: тестовый ответ имитирован, реальный API-ключ не использован.",1280,800],
 "linux-gate":["Первый запуск Astra OS в Linux","Первый запуск Ubuntu: интерфейс подключения ключа. Реальных секретов на снимке нет.",1280,800],
 "linux-working":["Астра за компьютером в Linux","Подлинная анимация 3D-модели во время тестового запроса: Астра садится за монитор, затем возвращается в положение стоя.",1280,800],
 "linux-browser":["Отдельное окно браузера Astra OS в Linux","Отдельное окно браузера в тесте beta 3: открыта публичная страница Example Domain.",1120,780],
 "chat":["Astra OS в Windows. Чат и 3D-голограмма","Windows 1.0.3 в тестовом профиле. Ответ и задержка смоделированы для проверки интерфейса.",1920,975],
 "gate":["Первое подключение провайдера в Windows","Первый запуск в Windows 1.0.3. Выберите провайдера и проверьте ключ.",1920,975]
};
const buttons=document.querySelectorAll("[data-page]");
const caption=document.querySelector("#caption"),shot=document.querySelector("#shot"),zoom=document.querySelector("#zoom");
buttons.forEach(b=>b.onclick=()=>{
 const entry=shots[b.dataset.page];if(!entry)return;
 buttons.forEach(el=>el.setAttribute("aria-pressed",String(el===b)));
 shot.width=entry[2];shot.height=entry[3];shot.alt=entry[0];
 zoom.href=b.dataset.page+".png?v=1031";shot.src=zoom.href;
 caption.textContent=entry[1];
});

function tabs(id,select){
 const all=document.querySelectorAll('#'+id+' button');
 all.forEach((button,index)=>button.onclick=()=>{
  all.forEach(el=>el.setAttribute('aria-pressed',String(el===button)));
  select(index);
 });
}
tabs('preview',i=>{
 const real=document.querySelector('#real'), img=real.querySelector('img');
 real.hidden=!i;document.querySelector('#demo').hidden=!!i;
 if(i){
  const key=i===1?'linux-gate':'linux-browser';
  real.href=img.src=key+'.png?v=1023';img.alt=shots[key][0];
 }
 document.querySelectorAll('.dots i').forEach((el,j)=>el.classList.toggle('on',i===j));
 document.querySelector('#gallery summary').textContent=(i?'Ubuntu · ':'Макет чата · ')+'Открыть снимки приложения';
});
document.querySelector('.dots i').classList.add('on');
tabs('os',i=>{
 document.querySelector('#windows').hidden=!!i;
 document.querySelector('#ubuntu').hidden=!i;
});
document.querySelector('#instructions').onclick=()=>document.querySelector('#os button:last-child').click();
