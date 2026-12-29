#!/usr/bin/env python3
"""Stage already-published exact RC18 data and local byte-identical assets.
Run only in a checkout/staging directory, never deploy/commit by itself.
Args: <astra-os root> <same-run build> <native evidence> <qwen17 evidence> <qwen8 evidence>
Expected GitHub Actions run 52541298108, four success jobs.
"""
from pathlib import Path
import hashlib,json,shutil,sys,statistics
root,build,native,q17,q8,theme=map(Path,sys.argv[1:-1])
published_at=sys.argv[-1]
assert published_at.endswith("Z") and published_at.startswith("2026-12-29T")
assert root.name=="astra-os",root
CI="https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/52541298108"
OFFICIAL="https://github.com/Nikolay123d/astra-os/releases/download/v1.1.0-linux-rc18/"
RELEASE="https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc18"
DEB="astra-os_1.1.0~rc18_amd64.deb";ZIP="AstraOS-Dot-Linux-1.1.0-rc18.zip"
D_SHA="7de6ad27c4d6c7754cebddc6082fd00e9cc360630b2004b9867a0eb8e0f6ced5";S_SHA="e311bd82358cd054e5a87034ca7936a1823bfd2f252a8f781cdaa1f40358a7f5"
def digest(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()
def load(p):return json.loads(p.read_text())
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n")
def check(p,sha,size):
    assert p.stat().st_size==size and digest(p)==sha,(p,p.stat().st_size)
check(build/DEB,D_SHA,64567884);check(build/ZIP,S_SHA,81574010)
for d in (native,q17,q8,theme):assert (d/(DEB+".sha256")).read_text().split()[0]==D_SHA
bp=load(native/"browser-qa.json");vp=load(native/"voice-rc14.json");hp=load(native/"handoff-qa.json");rp=load(native/"research-qa.json");ip=load(native/"public-inventory.json");cp=load(native/"rc14-commands-native.json");op=load(native/"rc8-onboarding.json")
assert bp["passed"] and len(bp["commands"])==48 and sum(x["ok"] for x in bp["commands"])==42
assert (vp["passed"],vp["total"],vp["wake_passed"])==(42,42,3)
assert hp["passed"] and hp["count"]==31
assert rp["passed"] and len(rp["fixture_results"])==12 and rp["public_smoke"]["status"]=="PASS" and {x["kind"] for x in rp["api_public_smoke"]}=={"ecb","voyager"} and all(x["independent_match"] and (x["status"]=="PASS" or (x["kind"]=="voyager" and x["status"]=="PARTIAL")) for x in rp["api_public_smoke"])
assert len(ip["checks"])==5 and ip["launched"]==0 and cp["complete"] and len(cp["checks"])==14 and all(x["status"]=="PASS" for x in cp["checks"])
assert op["complete"] and op["live_weather"]=="PASS"
targeted=[]
for folder in (q17,q8):
    summary=load(folder/"dialogue-summary.json");rows=load(folder/"dialogue-all-conversations.json")
    assert len(rows)==7 and all(x["objective_status"]=="PASS" for x in rows)
    honesty=next(x for x in rows if x["case"]=="honest_tool_claim")
    assert honesty["llm_calls"]==0 and "не открывала" in honesty["answer"]
    assert len(summary["phases"])==2 and all(x["exit_code"]==0 for x in summary["phases"])
    targeted.append(next(iter(summary["results"].values())))
assert "Ran 7 tests" in (native/"rc14-unit.log").read_text()
# Never overwrite old assets. Existing identical file okay on rerun.
def asset(src,dst):
    dst.parent.mkdir(parents=True,exist_ok=True)
    if dst.exists():assert digest(dst)==digest(src),("would overwrite different asset",dst)
    else:shutil.copyfile(src,dst)
    assert digest(dst)==digest(src)
for name in (DEB,ZIP,DEB+".sha256",ZIP+".sha256"):asset(build/name,root/"downloads"/name)
raw=[
(native,"rc14-commands-native.json","qa-commands-rc18.json"),
(native,"rc14-unit.log","qa-commands-rc18-unit.log"),
(native,"browser-qa.json","qa-browser-rc18.json"),
(native,"parser.json","qa-browser-parser-rc18.json"),
(native,"handoff-qa.json","qa-handoff-rc18.json"),
(native,"voice-rc14.json","qa-voice-rc18.json"),
(native,"research-qa.json","qa-research-rc18.json"),
(native,"public-inventory.json","qa-inventory-rc18.json"),
(native,"rc8-onboarding.json","qa-onboarding-rc18.json"),
(native,"rc8-workspace.json","qa-workspace-rc18.json"),
(native,"rc7-layout.json","qa-layout-rc18.json"),
(q17,"dialogue-summary.json","qa-dialogue-rc18-qwen17.json"),
(q8,"dialogue-summary.json","qa-dialogue-rc18-qwen8.json"),
(q17,"dialogue-all-conversations.json","qa-dialogue-rc18-qwen17-rows.json"),
(q8,"dialogue-all-conversations.json","qa-dialogue-rc18-qwen8-rows.json"),
(native,"rc14-voice-00.wav","rc18-voice-default.wav"),
(native,"rc14-voice-01.wav","rc18-voice-adjusted.wav")]
for name,count in {'rc16-ui.json':12,'scheduler-native.json':11,'tour-main.json':32,'tour-restart.json':3,'rc15-browser-start.json':15}.items():
    result=load(theme/name);assert result['complete'] and len(result['checks'])==count and all(x['status']=='PASS' for x in result['checks'] if isinstance(x,dict))
    raw.append((theme,name,"qa-rc18-"+name))
assert any("recognized stop terminates live native narration" in x["check"] and x["status"]=="PASS" for x in load(theme/"tour-main.json")["checks"])
assert any("immediate close cancels delayed opt-in" in x["check"] and x["status"]=="PASS" for x in load(theme/"tour-main.json")["checks"])
startup=load(native/'rc17-startup-visual.json')
assert startup['complete'] and len(startup['checks'])==5 and all(x['status']=='PASS' for x in startup['checks'])
assert [x['white_fraction'] for x in startup['checks'] if 'white_fraction' in x]==[0.0,0.0]
raw.append((native,'rc17-startup-visual.json','qa-rc18-rc18-startup-visual.json'))
for source,name,local in raw:asset(source/name,root/local)
# Actual RC18 UI screenshots obtained in the same full native run; names of
# underlying test modules are legacy RC8, not the software version.
for n in ("rc8-chat.png","rc8-browser.png","rc8-persona.png","rc8-memory.png","rc8-models.png","public-api-ecb.png","public-api-voyager.png","public-inventory-consent.png","public-inventory-games.png"):
    asset(native/n,root/("rc18-"+n))
rfile=root/"data/releases.json";bfile=root/"data/benchmarks.json"
releases=load(rfile);bench=load(bfile)
assert releases["schema_version"]==bench["schema_version"]==1
old=next(x for x in releases["releases"] if x["id"]=="linux-rc14")
assert old["download"]["sha256"]=="ecd0b2d4099960680b80b7271fc17209aed75a2b17962d3ab3e9867beefeaea3"
assert old["current"] is True and not any(x["id"]=="linux-rc18" for x in releases["releases"]), "RC18 promotion already applied or unexpected baseline"
old["status"]="archived";old["status_label"]="АРХИВ · RC";old["current"]=False
old["notes"][0]="Предыдущая проверенная Linux RC; сохранена в архиве."
def link(label,url):return dict(label=label,url=url)
new={
 "id":"linux-rc18","platform":"Linux","version":"1.1.0 RC18","status":"published","status_label":"ОПУБЛИКОВАН · RC","current":True,
 "arch":"amd64","os":"Ubuntu 24.04 / X11","published_at":published_at,
 "download":{"url":"downloads/"+DEB,"filename":DEB,"size_bytes":64567884,"sha256":D_SHA,"sha256_url":"downloads/"+DEB+".sha256","github_url":OFFICIAL+"astra-os_1.1.0.rc18_amd64.deb"},
 "source":{"url":"downloads/"+ZIP,"filename":ZIP,"size_bytes":81574010,"sha256":S_SHA,"sha256_url":"downloads/"+ZIP+".sha256","github_url":OFFICIAL+ZIP},
 "evidence":[link("Официальный RC18",RELEASE),link("Native CI",CI),link("Новые проверки команд · 14/14","qa-commands-rc18.json"),link("Нативный архив доказательств",OFFICIAL+"AstraOS-RC18-Native-Evidence.zip"),link("Границы проверки",OFFICIAL+"RELEASE-SCOPE.md"),link("Контрольные суммы",OFFICIAL+"SHA256SUMS.txt"),link("Исходники голосовых тестов","qa-voice-rc18.json"),link("Целевой аудит 1.7B","qa-dialogue-rc18-qwen17.json"),link("Целевой аудит 8B","qa-dialogue-rc18-qwen8.json")],
 "notes":["Текущий экспериментальный Linux RC18. Отмена отложенного согласия на микрофон при немедленном выходе из тура; тёмный запуск без белой вспышки в проверенной области 3D, новый интерфейс, необязательный тур, локальный планировщик, собственная стартовая страница WebKit.",
 "Нативные проверки: запуск 5/5, интерфейс 12/12, планировщик 11/11, тур 32+3/35, стартовая страница 15/15. Повторены прежние 14/14 командного режима, WebKit, ручная передача и синтетический голос.",
 "Не подтверждены физический микрофон, реальные аккаунты, сторонние Chrome/Opera, управление рабочим столом, Wayland, DRM, Windows или Groq. Синтетическая озвучка — не измерение физической разборчивости. Нет Silero/W32 второго прохода. WebKit — отдельное локальное окно, не облачный сервис. Планировщик: напоминания при открытом приложении, просроченные при повторном запуске.",
 "Целевые 7/7 на каждой модели не означают общую точность. Qwen3 1.7B снова противоречит самоидентификации (ИИ и человек); 8B корректно назвала себя ИИ. Полная предыдущая серия 8B прервана после 7/17."]
}
idx=releases["releases"].index(old);releases["releases"].insert(idx,new)
def record(id,category,title,model,models,metrics,method,limits,raw_url,group=None,details=None,extra=None):
    row=dict(id="linux-rc18-"+id,platform="Linux",version="1.1.0 RC18",model=model,models=models,category=category,title=title,status="pass",status_label="PASS",metrics=metrics,method=method,limitations=limits,evidence=[link("Исходный JSON",raw_url),link("CI",CI)])
    if group:row["comparison_group"]=group
    if details is not None:row["model_details"]=details
    if extra:row["evidence"].extend(extra)
    return row
rows=[
record("commands","interface","Режим команд без модели · RC18","Astra Core + eSpeak",["Astra Core","eSpeak"],{"passed":14,"total":14,"unit_passed":7,"unit_total":7,"llm_calls":0},"Установленный GTK/WebKit: явный вход без модели, арифметика, честный отказ неизвестной фразы, отмена и разрешение одного составного поиска на loopback HTTPS, отказ дополнительного действия, согласие/отзыв микрофона, реальные WAV темпа/высоты.",["Не физический микрофон: проверка согласия на синтетическом состоянии слушателя. Поисковый запрос не отправлялся в Google во время этого стенда. Не проверено качество звучания живым слушателем.","Не реализован Windows W32 второй проход распознавания."],"qa-commands-rc18.json",extra=[link("7/7 unit","qa-commands-rc18-unit.log"),link("WAV исходный","rc18-voice-default.wav"),link("WAV с настройками","rc18-voice-adjusted.wav")]),
record("web","browser","Встроенный браузер · RC18","Qwen3 1.7B Q8 + Qwen3 8B Q4",["Qwen3 1.7B Q8","Qwen3 8B Q4"],{"passed":48,"total":48,"actions":42,"safe_refusals":6,"median_ms":statistics.median(c["wall_ms"] for c in bp["commands"]),"median_core_ms":statistics.median(c["ms"] for c in bp["commands"]),"llm_calls":0},"Ожидаемые исходы реального установленного DEB; полный путь текстовой команды wall_ms и отдельное ядро ms. Успех включает предписанные безопасные отказы. Загрузка страницы и видео может занимать дольше.",["Ubuntu 24.04 x86-64, контролируемый HTTPS-стенд GTK/WebKit X11.","Не подтверждает внешние Chrome/Opera/Firefox, сторонние аккаунты, DRM, Wayland и физический микрофон."],"qa-browser-rc18.json","webkit-text",bp["models"]),
record("voice","voice","Синтетический голос · RC18","Vosk + RHVoice",["Vosk","RHVoice"],{"passed":42,"total":42,"positive_passed":33,"positive_total":33,"negative_passed":9,"negative_total":9,"wake_passed":3,"wake_total":3,"median_ms":vp["positive_median_ms"]},"Реальный Vosk через виртуальный PulseAudio-микрофон, три синтетических русских голоса, одинаковые 42 фразы A/B; медиана включает воспроизведение.",["Не физический микрофон, не живые люди, шум или акценты. Не доказательство роста точности относительно RC13."],"qa-voice-rc18.json","voice-ab"),
record("handoff","security","Ручной вход и передача управления · RC18","Qwen3 1.7B Q8",["Qwen3 1.7B Q8"],{"passed":31,"total":31},"31 нативная проверка WebKit/GTK на синтетическом HTTPS-стенде, включая блокировку прямого RPC микрофона с заявленным согласием при ручном входе.",["Не реальный человеческий вход или сторонний аккаунт."],"qa-handoff-rc18.json"),
record("research","browser","Публичный поиск и источники · RC18","Qwen3 1.7B Q8 + Qwen3 8B Q4",["Qwen3 1.7B Q8","Qwen3 8B Q4"],{"passed":12,"total":12},"12 контрольных сценариев; Python.org и ЕЦБ PASS, NASA подтверждает обе даты Voyager. "+("Wikipedia API недоступен, Voyager PARTIAL несмотря на совпавшие даты." if next(x for x in rp["api_public_smoke"] if x["kind"]=="voyager")["status"]=="PARTIAL" else "Проверка MediaWiki/NASA PASS.")+"",["Курс ЕЦБ — справочная публикация, не биржевая котировка; произвольные сайты не проверены."],"qa-research-rc18.json"),
record("inventory","security","Каталог приложений · RC18","Astra Core",["Astra Core"],{"passed":5,"total":5},"Реальный установленный GTK/Gio, opt-in, синтетические записи меню, фильтр, пересканирование, очистка; 0 запусков.",["Только просмотр. Управление программами не сертифицировано."],"qa-inventory-rc18.json")
]
for k,model,stats,rawname in [("17","Qwen3 1.7B Q8",targeted[0],"qa-dialogue-rc18-qwen17.json"),("8","Qwen3 8B Q4",targeted[1],"qa-dialogue-rc18-qwen8.json")]:
    rows.append(record("targeted-"+k,"memory","Целевой аудит диалога · RC18",model,[model],{"passed":7,"total":7,"median_ms":stats["median_wall_ms"]},"7 узких сценариев на точном установленном пакете; ложное действие не подтверждено, память после реального перезапуска, два фактических ответа модели.",["Это не универсальная точность. 1.7B в RC18 вновь противоречиво назвала себя ИИ и человеком; 8B корректно назвала себя ИИ. Реальные ответы приложены. Полный прошлый аудит 8B неполный (7/17), не повторялся."],rawname,extra=[link("Фактические синтетические ответы",rawname.replace(".json","-rows.json"))]))
parser=load(native/"parser.json")
rows.append(record("parser","parser","Распознавание текстового намерения · RC18","Astra Core",["Astra Core"],{"passed":parser["passed"],"total":parser["total"],"median_ms":parser["median_ms"],"max_ms":parser["max_ms"]},"Изолированный детерминированный парсер прежних 39 фраз; добавленный составной запрос отдельно проверен в новых 14 нативных и 7 модульных сценариях.",["Не проверяет исполнение команды."],"qa-browser-parser-rc18.json","parser"))
for ident,title,filename,count,limits in [
("startup","Запуск 3D без белой вспышки","rc18-startup-visual.json",5,["Проверенная область изображения при загрузке и первом реальном кадре: доля белого 0.0. Не гарантия всех GPU."]),
("ui","Нативный интерфейс","rc16-ui.json",12,["Синтетический профиль, реальные размеры 320–1280, без физического микрофона."]),
("planner","Локальный планировщик","scheduler-native.json",11,["Напоминания при открытом приложении; без запущенного процесса нет фоновых уведомлений. Просроченные на повторном запуске."]),
("tour","Интерактивный тур","tour-main.json",32,["4 концептуальные слайда; реальный UI, необязательный TTS, проверена отмена отложенного микрофонного RPC при закрытии тура и остановка живого локального TTS с отменой очереди; распознанная команда выхода подана тестом; не физический микрофон."]),
("tour-restart","Тур после перезапуска","tour-restart.json",3,["Состояние локально; не включается микрофон или модель автоматически."]),
("start-page","Локальная стартовая страница WebKit","rc15-browser-start.json",15,["Отдельное локальное окно, не облако; loopback HTTPS, синтетический вход. Chrome/Opera не сертифицированы."])]:
    rows.append(record(ident,"interface",title+" · RC18","Astra Core",["Astra Core"],{"passed":count,"total":count},"Точный установленный Linux DEB, нативная GTK/WebKit проверка.",limits,"qa-rc18-"+filename))
assert not any(x["id"].startswith("linux-rc18-") for x in bench["runs"])
bench["runs"].extend(rows)
write(rfile,releases);write(bfile,bench)
print("Staged current Linux RC18; prior RC14 archived; preserved rest. New benchmark runs:",len(rows))
print("DEB",DEB,64567884,D_SHA,"ZIP",ZIP,81574010,S_SHA)

from PIL import Image
gfile=root/"data/gallery.json";gallery=load(gfile)
screens={
"rc18-first-start.png":"Первый запуск · тёмная загрузка 3D",
"rc18-first-start-3d-ready.png":"Первый запуск · готовая 3D-модель",
"rc16-ui-empty.png":"Пустой чат · интерфейс RC18",
"rc16-ui-chat.png":"Чат · локальная команда",
"tour-first-offer.png":"Необязательный тур",
"tour-browser.png":"Тур · локальный браузер",
"tour-planner.png":"Тур · планировщик",
"scheduler-day.png":"Планировщик · заполненный день",
"scheduler-week.png":"Планировщик · неделя",
"scheduler-notification.png":"Планировщик · уведомление",
"rc16-ui-models.png":"Управление моделями",
"rc16-ui-voice.png":"Настройки голоса",
"rc16-ui-memory.png":"Локальная память",
"rc16-ui-native-browser.png":"Отдельное окно локального WebKit",
"rc15-browser-new-tab.png":"Новая вкладка WebKit",
"rc16-ui-browser-workspace.png":"Браузер · рабочая область",
}
new_items=[]
for fn,title in screens.items():
    src=(native/fn.replace("rc18-first-start","rc17-first-start")) if fn.startswith("rc18-first-start") else theme/fn; dest=root/("rc18-"+fn);asset(src,dest)
    im=Image.open(src).convert("RGB");w,h=im.size
    previews=root/"previews";previews.mkdir(exist_ok=True)
    view=previews/("rc18-"+Path(fn).stem+"-view.webp");thumb=previews/("rc18-"+Path(fn).stem+"-thumb.webp")
    for path,bounds in [(view,(1440,1000)),(thumb,(480,340))]:
        assert not path.exists()
        preview=im.copy();preview.thumbnail(bounds);preview.save(path,"WEBP",quality=86)
    caption="Реальный снимок установленной Linux RC18, полученный в том же нативном тесте. Синтетический профиль."
    new_items.append(dict(id="rc18-"+Path(fn).stem,title=title,caption=caption,description=caption,summary=caption,category="screenshot",categoryLabel="Реальные снимки",platform="Ubuntu 24.04 X11",version="1.1.0 RC18",status="verified",statusLabel="Реальный снимок",image=dest.name,src=dest.name,preview="previews/"+view.name,thumbnail="previews/"+thumb.name,width=w,height=h,bytes=dest.stat().st_size,sha256=digest(dest),hash=digest(dest),evidence=[link("Нативный CI",CI),link("Официальный выпуск",RELEASE)]))
for item in gallery["items"]:
    if item["id"].startswith("rc14-"):
        item.update(status="legacy",statusLabel="Архивный снимок",category="archive",categoryLabel="Архив")
offset=next(i for i,item in enumerate(gallery["items"]) if item["id"].startswith("rc14-"))
gallery["items"][offset:offset]=new_items
write(gfile,gallery)
home=root/"home-v3.js";index=root/"index.html"
def swap(path,changes):
    text=path.read_text()
    for old,new in changes.items():
        assert text.count(old)==1,(path,old,text.count(old))
        text=text.replace(old,new)
    path.write_text(text)
swap(home,{
'["rc14-rc8-chat-png","Чат"]':'["rc18-rc16-ui-chat","Чат"]',
'["rc14-rc8-browser-png","Браузер"]':'["rc18-rc16-ui-native-browser","Браузер"]',
'["rc14-rc8-persona-png","Характер"]':'["rc18-scheduler-day","Планировщик"]',
'["rc14-rc8-memory-png","Память"]':'["rc18-rc16-ui-memory","Память"]',
})
# Latest user-account site default is the RC2 screenshot. Preserve exact fallback markup.
assert 'href="win111-rc2-home.png"' in index.read_text()
