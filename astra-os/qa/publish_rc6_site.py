import pathlib,sys,hashlib,shutil,json,statistics
root=pathlib.Path(sys.argv[1]); ev=pathlib.Path(sys.argv[2]); site=root/"astra-os"; p=site/"index.html"; s=p.read_text()
assert "LINUX 1.1.0 RC5" in s and "qa-voice-rc5.json" in s and "Официальный GitHub · Astra OS" in s
assert s.count("downloads/astra-os_1.1.0~rc5_amd64.deb")==3
baseline=json.loads((ev/"voice-rc5-ab.json").read_text()); voice=json.loads((ev/"voice-rc6.json").read_text()); browser=json.loads((ev/"browser-qa.json").read_text())
assert baseline["passed"]==36 and baseline["total"]==42 and baseline["positive_passed"]==27 and baseline["negative_passed"]==9
assert voice["passed"]==voice["total"]==42 and voice["positive_passed"]==33 and voice["negative_passed"]==9 and voice["wake_passed"]==3
assert browser["passed"] and len(browser["commands"])==46 and len(browser["models"])==2 and all(m["llm_calls_for_browser"]==0 and m["commands"]==23 for m in browser["models"])
assert sum(x["ok"] for x in browser["commands"])==42
mapping={"astra-os_1.1.0~rc6_amd64.deb":"3974ff053b1cb8f46765fb3e424c23f1f9137309a4e806007eb40e72194f06c0","AstraOS-Dot-Linux-1.1.0-rc6.zip":"80dc071cd803b21d7228c764eca2225901ed7adf5b40c5e4ce383448dc19e61e"}
for f,sha in mapping.items():
 assert hashlib.file_digest((ev/f).open("rb"),"sha256").hexdigest()==sha
 shutil.copyfile(ev/f,site/"downloads"/f);shutil.copyfile(ev/(f+".sha256"),site/"downloads"/(f+".sha256"))
for a,b in [("browser-qa.json","qa-browser-rc6.json"),("voice-rc5-ab.json","qa-voice-rc5-ab.json"),("voice-rc6.json","qa-voice-rc6.json"),("parser.json","qa-browser-parser-rc6.json"),("Qwen3-1.7B-Q8_0-browser.png","rc6-browser.png"),("Qwen3-1.7B-Q8_0-fullscreen.png","rc6-fullscreen.png")]:shutil.copyfile(ev/a,site/b)
s=s.replace("WINDOWS 1.1.0 β　 /　 LINUX 1.1.0 RC5","WINDOWS 1.1.0 β　 /　 LINUX 1.1.0 RC6")
s=s.replace("Ubuntu 1.1.0 RC5: после загрузки","Ubuntu 1.1.0 RC6: после загрузки")
s=s.replace("ASTRA CORE · LINUX 1.1.0 RC5 ·","ASTRA CORE · LINUX 1.1.0 RC6 ·")
s=s.replace("downloads/astra-os_1.1.0~rc5_amd64.deb","downloads/astra-os_1.1.0~rc6_amd64.deb").replace("DEB · 64,4 МБ · 1.1.0 RC5","DEB · 64,4 МБ · 1.1.0 RC6")
s=s.replace("downloads/AstraOS-Dot-Linux-1.1.0-rc5.zip","downloads/AstraOS-Dot-Linux-1.1.0-rc6.zip").replace("Полные исходники Linux RC5 · ZIP","Полные исходники Linux RC6 · ZIP")
s=s.replace("sudo apt install ./astra-os_1.1.0~rc5_amd64.deb","sudo apt install ./astra-os_1.1.0~rc6_amd64.deb")
s=s.replace("Ubuntu 24.04 amd64 RC5 поддерживает","Ubuntu 24.04 amd64 RC6 поддерживает")
s=s.replace("В Linux RC5","В Linux RC6").replace("в Linux RC5.","в Linux RC6.")
s=s.replace("Ubuntu 1.1.0 RC5 нажмите","Ubuntu 1.1.0 RC6 нажмите")
s=s.replace("В RC5 встроенный браузер исполняет","В RC6 встроенный браузер исполняет")
s=s.replace('<a href="https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc5">Linux RC5 ↗</a>', '<a href="https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc6">Linux RC6 ↗</a> · <a href="https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc5">Архив RC5 ↗</a>')
s=s.replace("<h3>Новые испытания браузера · RC5</h3>","<h3>Предыдущие испытания браузера · RC5</h3>")
median=statistics.median(c["wall_ms"] for c in browser["commands"]); core=statistics.median(c["ms"] for c in browser["commands"])
m=browser["models"]
new=f'''<div class="panel"><h3>Новая сборка RC6 · голос и браузер</h3><p><strong>42/42 ожидаемых исходов голосового A/B-теста</strong> против 36/42 у RC5 при одинаковых 42 фразах, трёх синтетических русских голосах RHVoice, реальном Vosk и виртуальном микрофоне PulseAudio. Положительные команды: 33/33 против 27/33; безопасные отказы отрицательных команд: 9/9 в обеих версиях. Активация: 3/3 против 1/3. Медиана успешной голосовой операции с учётом воспроизведения тестовой речи: 3,79 с против 3,879 с. 21 дополнительная проверка защитных правил прошла. Реальные люди, физический микрофон, шум и разные акценты пока не проверены.</p><p><strong>46/46 ожидаемых исходов</strong> подтверждены повторно в установленной RC6 на Qwen3 1.7B и Qwen3 8B: 42 выполненных действия и 4 корректных безопасных отказа. Медиана выполнения ядром {core:g} мс, полный путь текстовой команды {median:g} мс, 0 вызовов LLM для действий браузера. Фактическая память процесса {m[0]["rss_mib"]:g} и {m[1]["rss_mib"]:g} МиБ; один обычный ответ моделей занял {m[0]["llm_ms"]} и {m[1]["llm_ms"]} мс соответственно. Это отдельные контрольные запросы и не оценка интеллекта. Проверено на локальном HTTPS-стенде; внешние сайты, DRM, сторонние браузеры, физический микрофон, Wayland и Groq 120B по API не проверены.</p><p><a href="qa-voice-rc6.json">Голос RC6 · 42 результата</a> · <a href="qa-voice-rc5-ab.json">Сравнение RC5 · 42 результата</a> · <a href="qa-browser-rc6.json">Браузер RC6 · 46 результатов</a> · <a href="https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/52434412546">Голосовой CI</a> · <a href="https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/52436342304">Финальный CI</a> · <a href="https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc6">Релиз RC6 на GitHub</a></p></div>'''
needle='<div class="panel"><h3>Что нужно для комфортной работы</h3>'
assert s.count(needle)==1;s=s.replace(needle,new+needle)
s=s.replace('role="group" aria-label="Снимки приложения">','role="group" aria-label="Снимки приложения"><button data-page="rc6-browser.png" data-caption="Реальное окно WebKit, установленная Linux RC6, контролируемый тестовый HTTPS-стенд." data-label="Ubuntu RC6 · Управление браузером" data-width="1120" data-height="780" aria-pressed="false"><span>Ubuntu RC6</span>Управление браузером</button><button data-page="rc6-fullscreen.png" data-caption="Реальный полноэкранный режим тестового HTML5-видео в Linux RC6." data-label="Ubuntu RC6 · Полноэкранное видео" data-width="1440" data-height="960" aria-pressed="false"><span>Ubuntu RC6</span>Видео на весь экран</button>',1)
assert s.count('data-astra-download="downloads/AstraOS-1.1.0-Windows-x64.exe"')==2
assert s.count('data-astra-download="downloads/astra-os_1.1.0~rc6_amd64.deb"')==2
assert "qa-voice-rc5.json" in s and "qa-browser-rc5.json" in s and "terms.html" in s and "legal.js" in s
p.write_text(s)
