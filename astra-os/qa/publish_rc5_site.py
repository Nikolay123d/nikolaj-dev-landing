"""Promote verified RC5 artifacts without replacing old source or legal settings."""
from pathlib import Path
import json,sys,hashlib,shutil,re
root=Path(sys.argv[1]); ev=Path(sys.argv[2]); site=root/"astra-os"
p=site/"index.html";s=p.read_text()
assert s.count("downloads/astra-os_1.1.0~rc4_amd64.deb")==3
assert "LINUX 1.1.0 RC4" in s and "downloads/AstraOS-1.1.0-Windows-x64.exe" in s
r=json.loads((ev/"browser-qa.json").read_text())
assert r["passed"] and len(r["models"])==2 and len(r["commands"])==46 and all(m["llm_calls_for_browser"]==0 and m["commands"]==23 for m in r["models"])
assert sum(x["ok"] for x in r["commands"])==42
mapping={"astra-os_1.1.0~rc5_amd64.deb":"bc26afe061535e6f6f231deb7754e32518ee3d70b08f81d0c82214139f4b7f8a","AstraOS-Dot-Linux-1.1.0-rc5.zip":"51836a53fc77c7429657f7095ee9b68e33e13c76533c9cf80485f40037b530b9"}
for f,sha in mapping.items():
 assert hashlib.file_digest((ev/f).open("rb"),"sha256").hexdigest()==sha
 shutil.copyfile(ev/f,site/"downloads"/f)
 shutil.copyfile(ev/(f+".sha256"),site/"downloads"/(f+".sha256"))
shutil.copyfile(ev/"browser-qa.json",site/"qa-browser-rc5.json")
shutil.copyfile(ev/"parser.json",site/"qa-browser-parser-rc5.json")
shutil.copyfile(ev/"Qwen3-1.7B-Q8_0-browser.png",site/"rc5-browser.png")
shutil.copyfile(ev/"Qwen3-1.7B-Q8_0-fullscreen.png",site/"rc5-fullscreen.png")
s=s.replace("WINDOWS 1.1.0 β　 /　 LINUX 1.1.0 RC4","WINDOWS 1.1.0 β　 /　 LINUX 1.1.0 RC5")
s=s.replace("Ubuntu 1.1.0 RC4: после загрузки","Ubuntu 1.1.0 RC5: после загрузки")
s=s.replace("ASTRA CORE · LINUX 1.1.0 RC4 ·","ASTRA CORE · LINUX 1.1.0 RC5 ·")
s=s.replace("downloads/astra-os_1.1.0~rc4_amd64.deb","downloads/astra-os_1.1.0~rc5_amd64.deb").replace("DEB · 64,4 МБ · 1.1.0 RC4","DEB · 64,4 МБ · 1.1.0 RC5")
s=s.replace("downloads/AstraOS-Dot-Linux-1.1.0-rc4.zip","downloads/AstraOS-Dot-Linux-1.1.0-rc5.zip").replace("Полные исходники Linux RC4 · ZIP","Полные исходники Linux RC5 · ZIP")
s=s.replace("sudo apt install ./astra-os_1.1.0~rc4_amd64.deb","sudo apt install ./astra-os_1.1.0~rc5_amd64.deb")
s=s.replace("Ubuntu 24.04 amd64 RC4 поддерживает","Ubuntu 24.04 amd64 RC5 поддерживает")
s=s.replace("Ubuntu 1.1.0 RC4 нажмите","Ubuntu 1.1.0 RC5 нажмите")
s=s.replace("Внешний поиск и облачные модели — отдельные функции.","Внешний поиск и облачные модели — отдельные функции. В RC5 встроенный браузер исполняет распознанные команды напрямую через Astra Core без обращения к языковой модели.")
s=s.replace("Дата и время, расчёты, напоминания, управление собственными окнами и явно разрешёнными приложениями.","Дата и время, расчёты, напоминания, отдельные вкладки браузера, поиск текста и кнопок, управление HTML5-видео. Модель не принимает решения вместо пользователя.")
s=s.replace("<h3>Результаты измерений</h3>","<h3>Результаты измерений · RC4</h3>")
insert='''<div class="panel"><h3>Новые испытания браузера · RC5</h3><p><strong>46 из 46 ожидаемых исходов</strong> в установленном Linux DEB, Ubuntu 24.04, GTK/WebKit X11. По 23 команды с каждой реальной локальной моделью: 42 выполненных действия и 4 корректных безопасных отказа (две одинаковые зелёные кнопки, кнопка Delete). <strong>0 обращений к LLM</strong> для этих команд. Распознавание текста команд: 39/39; 93 прежних проверки намерений и регрессии также прошли.</p><p>В проверяемом HTTPS-стенде Астра открыла браузер и две вкладки, ввела «фильм ужасов», нашла строку поиска, выбрала синюю кнопку и кнопку по названию, включила видео, выставила 70%, 90%, 80% громкости, переключила звук, паузу и полноэкранный режим. Медиана действия ядра 5 мс на обеих моделях; медиана полного измеренного пути команды 82 мс. Загрузка страницы и видео дольше. Реальные сторонние видеосервисы, их авторизация, DRM, окна других браузеров и физический микрофон этим испытанием не покрыты.</p><p>Одно контрольное обычное обращение к каждой модели: Qwen3 1.7B — 0,875 с, Qwen3 8B — 3,118 с. Это не сравнение общего интеллекта. Замеры RSS процесса моделей соответственно 4,21 и 9,48 ГиБ? <strong>Фактические единицы: 4209,7 и 9477,0 МиБ</strong> (примерно 4,11 и 9,25 ГиБ); расход зависит от контекста и способа учёта. Groq GPT-OSS 120B по API пока не проверена на RC5.</p><p><a href="qa-browser-rc5.json">Полный протокол 46 команд и замеры</a> · <a href="qa-browser-parser-rc5.json">Проверка распознавания</a> · <a href="https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/52432057308">Журнал CI</a> · <a href="https://github.com/Nikolay123d/nikolaj-dev-landing/releases/tag/v1.1.0-linux-rc5">GitHub Release RC5</a></p></div>
<div class="panel"><h3>Что нужно для комфортной работы</h3><p>Ниже — инженерные рекомендации, не результаты теста на каждом перечисленном ПК. Linux: Ubuntu 24.04 x86-64, графическая сессия X11, 64-разрядный процессор, SSD и микрофон для голосового режима. Windows: отдельная бета, WebView2; новые команды RC5 проверены только на Linux.</p><p><strong>Облачный режим:</strong> 4 ГБ ОЗУ как оценочный нижний предел для лёгкой сессии, 8 ГБ предпочтительно; 4-ядерный CPU, 4 ГБ свободного SSD, стабильный интернет и собственный API-ключ. GPU не обязателен. <strong>Локальная Qwen3 1.7B Q8:</strong> 8 ГБ ОЗУ минимум для практического использования, лучше 12–16 ГБ; современный 4-ядерный x64 CPU, от 6 ГБ свободного SSD (веса 1,83 ГБ). <strong>Qwen3 8B Q4:</strong> 16 ГБ ОЗУ минимум, 24–32 ГБ предпочтительно; 6–8 ядер x64, от 12 ГБ свободного SSD (веса 5,03 ГБ). Дискретная графика необязательна: текущий встроенный Linux-движок использует CPU. Держите запас свободной памяти под систему, 3D и браузер.</p></div>'''
insert=insert.replace("4,21 и 9,48 ГиБ? <strong>Фактические единицы: ","<strong>").replace(" (примерно 4,11 и 9,25 ГиБ)"," (примерно 4,11 и 9,25 ГиБ)")
# Place new results just inside local-ai section, before its closing tag.
needle='</div></section><section id="download">'
assert s.count(needle)==1
s=s.replace(needle,'</div>'+insert+'</section><section id="download">')
s=s.replace('role="group" aria-label="Снимки приложения">','role="group" aria-label="Снимки приложения"><button data-page="rc5-browser.png" data-caption="Реальная проверка браузера RC5 на контролируемой HTTPS-странице с тестовым видео, двумя вкладками и поисковым полем." data-label="Ubuntu RC5 · Управление браузером" data-width="1120" data-height="780" aria-pressed="false"><span>Ubuntu RC5</span>Управление браузером</button><button data-page="rc5-fullscreen.png" data-caption="Реальный полноэкранный режим тестового HTML5-видео на Ubuntu X11." data-label="Ubuntu RC5 · Полноэкранное видео" data-width="1440" data-height="960" aria-pressed="false"><span>Ubuntu RC5</span>Видео на весь экран</button>',1)
s=s.replace("Открывайте сайты в браузере Астры.<br>Вход в аккаунты остаётся за вами.","Открывайте сайты, переключайте вкладки, ищите кнопки по тексту и цвету, управляйте HTML5-видео в Linux RC5.<br>Вход в аккаунты остаётся за вами.")
s=s.replace("Для локального режима с Qwen3 1.7B рекомендуем не менее 8 ГБ оперативной памяти. Для более крупной 8B предпочтительно 16 ГБ или больше; фактическое потребление зависит от модели и контекста. При нехватке свободной памяти первый ответ может занять больше минуты. Для установки с нуля оставьте 4 ГБ на диске. При загрузке Qwen понадобится 2,2 ГБ свободного места.","Для локальной Qwen3 1.7B рекомендуем 8 ГБ ОЗУ минимум, комфортнее 12–16 ГБ; для 8B — 16 ГБ минимум, комфортнее 24–32 ГБ. Для облака, 4 ГБ оценочный минимум и 8 ГБ предпочтительно. <a href='#local-ai'>Полные требования и замеры</a>. При нехватке свободной памяти запуск и ответы могут занять больше времени.")
s=s.replace("Linux RC4: 88 из 100","Linux RC4: 88 из 100")
s=s.replace('<a href="qa-rc4.json">Полный протокол</a>.</p></details>','<a href="qa-rc4.json">Полный протокол</a>.</p><p>Linux RC5: 46/46 ожидаемых исходов на двух локальных моделях, без обращений к LLM при выполнении браузерных команд. <a href="qa-browser-rc5.json">Протокол RC5</a>.</p></details>')
assert s.count('data-astra-download="downloads/AstraOS-1.1.0-Windows-x64.exe"')==2
assert s.count('data-astra-download="downloads/astra-os_1.1.0~rc5_amd64.deb"')==2
assert "qa-rc4.json" in s and "terms.html" in s and "legal.js" in s
p.write_text(s)
