import pathlib,sys,hashlib,shutil,json,statistics,zipfile,struct,html,re
root=pathlib.Path(sys.argv[1]); ev=pathlib.Path(sys.argv[2]); run=sys.argv[3]
assert run=='52504713266'
site=root/'astra-os'; p=site/'index.html'; s=p.read_text()
assert 'LINUX 1.1.0 RC6' in s and s.count('data-astra-download="downloads/astra-os_1.1.0~rc6_amd64.deb"')==2
def j(file):return json.loads((ev/file).read_text())
b=j('browser-qa.json'); h=j('handoff-qa.json'); r=j('research-qa.json'); w=j('rc8-workspace.json'); l=j('rc7-layout.json'); o=j('rc8-onboarding.json'); v=j('voice-rc8.json')
assert b['passed'] and len(b['commands'])==48 and len(b['models'])==2 and all(m['commands']==24 and m['llm_calls_for_browser']==0 for m in b['models']) and sum(c['ok'] for c in b['commands'])==42
assert h['passed'] and h['count']==31
assert r['passed'] and all(x['status']=='PASS' for x in r['fixture_results']) and len(r['fixture_results'])==6
assert r['public_smoke']['status']=='PASS' and r['public_smoke']['route']=='official_direct' and r['public_smoke']['independent_match'] and not r['public_smoke']['search_results_read']
assert len(l['checks'])==5 and l['real_3d_scene_loaded'];assert len(w['checks'])>=12
assert o['complete'] and o['live_weather']=='PASS' and all(x['status']=='PASS' for x in o['checks'])
assert (v['passed'],v['total'],v['positive_passed'],v['negative_passed'],v['wake_passed'])==(42,42,33,9,3)
files={'astra-os_1.1.0~rc8_amd64.deb':'cd164de4d6cf9551b66632b03d7c3dd199e4a98a0f7a11c3265455708e568e06','AstraOS-Dot-Linux-1.1.0-rc8.zip':'ea8119b4c8f0224d8723afae32f6191cbcf1d92f9b6baadde7c933e361d265fe'}
for f,sha in files.items():
 assert hashlib.file_digest((ev/f).open('rb'),'sha256').hexdigest()==sha==(ev/(f+'.sha256')).read_text().split()[0]
 shutil.copyfile(ev/f,site/'downloads'/f);shutil.copyfile(ev/(f+'.sha256'),site/'downloads'/(f+'.sha256'))
with zipfile.ZipFile(ev/'AstraOS-Dot-Linux-1.1.0-rc8.zip') as z:
 assert z.testzip() is None
 m=json.loads(z.read('Astra-Dot/inputs.json')); assert len(m)==136 and all(hashlib.sha256(z.read('Astra-Dot/'+k)).hexdigest()==value for k,value in m.items())
mapping={'browser-qa.json':'qa-browser-rc8.json','handoff-qa.json':'qa-handoff-rc8.json','research-qa.json':'qa-research-rc8.json','rc8-workspace.json':'qa-workspace-rc8.json','rc7-layout.json':'qa-layout-rc8.json','rc8-onboarding.json':'qa-onboarding-rc8.json','voice-rc8.json':'qa-voice-rc8.json','parser.json':'qa-browser-parser-rc8.json'}
for a,f in mapping.items():shutil.copyfile(ev/a,site/f)
shots={'rc8-chat.png':'Чат','rc8-models.png':'Модели ИИ','rc8-persona.png':'Характер','rc8-memory.png':'Память','rc8-browser.png':'Браузер','rc8-native-browser.png':'Окно WebKit','public-research-smoke.png':'Публичный источник'}
buttons=[]
for f,label in shots.items():
 raw=(ev/f).read_bytes();assert raw[:8]==b'\x89PNG\r\n\x1a\n';width,height=struct.unpack('>II',raw[16:24]);assert width>300 and height>300
 shutil.copyfile(ev/f,site/f)
 buttons.append(f'<button data-page="{f}" data-caption="Реальный снимок установленной Linux RC8; синтетический профиль или публичный тест." data-label="Ubuntu RC8 · {label}" data-width="{width}" data-height="{height}" aria-pressed="false"><span>Ubuntu RC8</span>{label}</button>')
s=s.replace('role="group" aria-label="Снимки приложения">','role="group" aria-label="Снимки приложения">'+''.join(buttons),1)
raw=(ev/'rc8-chat.png').read_bytes();width,height=struct.unpack('>II',raw[16:24])
s=re.sub(r'(<button data-page="win110-chat.png"[^>]*aria-pressed=)"true"',r'\1"false"',s,count=1)
s=re.sub(r'(<button data-page="rc8-chat.png"[^>]*aria-pressed=)"false"',r'\1"true"',s,count=1)
s=s.replace('<a id="zoom" href="win110-chat.png" target="_blank" rel="noopener"><img loading="lazy" id="shot" src="win110-chat.png" alt="Windows 1.1.0 · Чат" width="1920" height="975"></a>',f'<a id="zoom" href="rc8-chat.png" target="_blank" rel="noopener"><img loading="lazy" id="shot" src="rc8-chat.png" alt="Ubuntu RC8 · Чат" width="{width}" height="{height}"></a>')
s=s.replace('<strong id="screenLabel">Windows 1.1.0 · Чат</strong><span id="caption">Астра отвечает в локальном режиме. Диалог и 3D-персонаж видны в одном окне.</span>','<strong id="screenLabel">Ubuntu RC8 · Чат</strong><span id="caption">Реальный установленный Linux RC8; синтетический профиль.</span>').replace('id="enlarge" href="win110-chat.png"','id="enlarge" href="rc8-chat.png"')
s=s.replace('WINDOWS 1.1.0 β　 /　 LINUX 1.1.0 RC6','WINDOWS 1.1.0 β　 /　 LINUX 1.1.0 RC8').replace('Ubuntu 1.1.0 RC6: после загрузки','Ubuntu 1.1.0 RC8: после загрузки').replace('ASTRA CORE · LINUX 1.1.0 RC6 ·','ASTRA CORE · LINUX 1.1.0 RC8 ·')
s=s.replace('downloads/astra-os_1.1.0~rc6_amd64.deb','downloads/astra-os_1.1.0~rc8_amd64.deb').replace('DEB · 64,4 МБ · 1.1.0 RC6','DEB · 64,4 МБ · 1.1.0 RC8').replace('downloads/AstraOS-Dot-Linux-1.1.0-rc6.zip','downloads/AstraOS-Dot-Linux-1.1.0-rc8.zip').replace('Полные исходники Linux RC6 · ZIP','Полные исходники Linux RC8 · ZIP').replace('sudo apt install ./astra-os_1.1.0~rc6_amd64.deb','sudo apt install ./astra-os_1.1.0~rc8_amd64.deb')
s=s.replace('Ubuntu 24.04 amd64 RC6 поддерживает','Ubuntu 24.04 amd64 RC8 поддерживает').replace('Ubuntu 1.1.0 RC6 нажмите','Ubuntu 1.1.0 RC8 нажмите').replace('В RC6 встроенный браузер исполняет','В RC8 встроенный браузер исполняет').replace('HTML5-видео в Linux RC6.','HTML5-видео в Linux RC8.').replace('<h3>Новая сборка RC6 · голос и браузер</h3>','<h3>Предыдущие испытания RC6 · голос и браузер</h3>')
med=statistics.median(c['wall_ms'] for c in b['commands']);core=statistics.median(c['ms'] for c in b['commands'])
pv=html.escape(r['public_smoke']['independent_expected_version']);pd=html.escape(r['public_smoke']['independent_expected_date'])
new=f'''<div class="panel"><h3>Новая RC8 · интерфейс, голос, браузер и погода</h3><p><strong>48/48 ожидаемых исходов</strong> на двух локальных Qwen3 1.7B и 8B: 42 действия, 6 безопасных отказов. Медиана ядра {core:g} мс; весь измеренный текстовый путь {med:g} мс, без вызова LLM. 31 проверка безопасного ручного входа с синтетическим аккаунтом в том же окне; автоматизация и микрофон выключаются на время входа. Защищённая сессия после возврата допускает только ограниченные действия.</p><p>Проверено чтение фактической страницы Python.org после согласия, с независимой сверкой ({pv}, дата в индексе {pd}, момент испытания). На обеих моделях прочитан случайный факт с тестового HTTPS-источника. Это не доказательство доступа ко всем сайтам; общий поиск может быть недоступен. <strong>42/42</strong> голосовых проверок через реальный Vosk и синтетические голоса, 3/3 активаций. Физический микрофон не проверен.</p><p>Новый интерфейс с 3D-голограммой справа, реальные разделы чата, моделей, характера, памяти и браузера. Приветствие с учётом отключённого звука, добровольный режим охоты и ограниченное движение к курсору на X11 без скриншотов. Прогноз на сегодня и завтра: настоящий запрос Open-Meteo прошёл, только явно указанный город и согласие; личное некоммерческое использование. Город в профиль не сохраняется.</p><p>Windows beta — отдельная прежняя сборка. Opera, Chrome, Firefox вне встроенного WebKit, Wayland, DRM, реальные сторонние аккаунты и Groq 120B по API этим тестом не покрыты. </p><p>'''+ ' · '.join(f'<a href="{f}">{title}</a>' for f,title in [('qa-browser-rc8.json','Браузер'),('qa-handoff-rc8.json','Ручной вход'),('qa-research-rc8.json','Публичный источник'),('qa-workspace-rc8.json','Интерфейс'),('qa-layout-rc8.json','Размеры'),('qa-onboarding-rc8.json','Погода и охота'),('qa-voice-rc8.json','Голос')])+f' · <a href="https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/{run}">CI</a> · <a href="https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc8">GitHub Release</a></p></div>'
needle='<div class="panel"><h3>Что нужно для комфортной работы</h3>';assert s.count(needle)==1;s=s.replace(needle,new+needle)
assert s.count('data-astra-download="downloads/AstraOS-1.1.0-Windows-x64.exe"')==2 and s.count('data-astra-download="downloads/astra-os_1.1.0~rc8_amd64.deb"')==2
assert 'qa-voice-rc6.json' in s and 'qa-browser-rc6.json' in s and 'terms.html' in s and 'legal.js' in s
p.write_text(s)
