#!/usr/bin/env python3
"""Stage already-published exact RC19 data and local byte-identical assets.
Run only in a checkout/staging directory, never deploy/commit by itself.
Args: <astra-os root> <same-run build> <native evidence> <qwen17 evidence> <qwen8 evidence>
Expected GitHub Actions run 52560284047, five success jobs, including both combined model/global jobs.
"""
from pathlib import Path
import hashlib,json,shutil,sys,statistics
root,build,native,q17,q8,theme,chromium,global17,global8=map(Path,sys.argv[1:-1])
published_at=sys.argv[-1]
assert published_at.endswith("Z") and published_at.startswith("2026-12-29T")
assert root.name=="astra-os",root
CI="https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/52560284047"
OFFICIAL="https://github.com/Nikolay123d/astra-os/releases/download/v1.1.0-linux-rc19/"
RELEASE="https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc19"
DEB="astra-os_1.1.0~rc19_amd64.deb";ZIP="AstraOS-Dot-Linux-1.1.0-rc19.zip"
D_SHA="d8a4207768b41b4d0130fa36efe4d8882af150d61352e459757d3e5c4d5cc44b";S_SHA="3c48b2251f31bff73a91b3604e01f0fe0d368015088695db17fecc9eb3745ed1"
def digest(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()
def load(p):return json.loads(p.read_text())
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n")
def check(p,sha,size):
    assert p.stat().st_size==size and digest(p)==sha,(p,p.stat().st_size)
check(build/DEB,D_SHA,65304336);check(build/ZIP,S_SHA,82365771)
for d in (native,q17,q8,theme,global17,global8):
    assert (d/(DEB+".sha256")).read_text().split()[0]==D_SHA
    assert (d/(ZIP+".sha256")).read_text().split()[0]==S_SHA
bp=load(native/"browser-qa.json");vp=load(native/"voice-rc14.json");hp=load(native/"handoff-qa.json");rp=load(native/"research-qa.json");ip=load(native/"public-inventory.json");cp=load(native/"rc14-commands-native.json");op=load(native/"rc8-onboarding.json")
assert bp["passed"] and len(bp["commands"])==48 and sum(x["ok"] for x in bp["commands"])==42
assert (vp["passed"],vp["total"],vp["wake_passed"])==(42,42,3)
stop=load(native/"voice-stop-aurora.json");assert stop["passed"]==stop["total"]==15 and all(x["passed"] for x in stop["tests"])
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
    stats=next(iter(summary["results"].values()));assert stats["manual_review_pending"]==3
    identity=next(x for x in rows if x["case"]=="persona_identity")["answer"]
    assert ("Я человек" in identity if folder==q17 else "Я не человек" in identity),identity
    targeted.append(stats)
assert "Ran 7 tests" in (native/"rc14-unit.log").read_text()
# Never overwrite old assets. Existing identical file okay on rerun.
def asset(src,dst):
    dst.parent.mkdir(parents=True,exist_ok=True)
    if dst.exists():assert digest(dst)==digest(src),("would overwrite different asset",dst)
    else:shutil.copyfile(src,dst)
    assert digest(dst)==digest(src)
for name in (DEB,ZIP,DEB+".sha256",ZIP+".sha256"):asset(build/name,root/"downloads"/name)
raw=[
(native,"rc14-commands-native.json","qa-commands-rc19.json"),
(native,"rc14-unit.log","qa-commands-rc19-unit.log"),
(native,"browser-qa.json","qa-browser-rc19.json"),
(native,"parser.json","qa-browser-parser-rc19.json"),
(native,"handoff-qa.json","qa-handoff-rc19.json"),
(native,"voice-rc14.json","qa-voice-rc19.json"),
(native,"voice-stop-aurora.json","qa-voice-stop-rc19.json"),
(native,"research-qa.json","qa-research-rc19.json"),
(native,"public-inventory.json","qa-inventory-rc19.json"),
(native,"rc8-onboarding.json","qa-onboarding-rc19.json"),
(native,"rc8-workspace.json","qa-workspace-rc19.json"),
(native,"rc7-layout.json","qa-layout-rc19.json"),
(q17,"dialogue-summary.json","qa-dialogue-rc19-qwen17.json"),
(q8,"dialogue-summary.json","qa-dialogue-rc19-qwen8.json"),
(q17,"dialogue-all-conversations.json","qa-dialogue-rc19-qwen17-rows.json"),
(q8,"dialogue-all-conversations.json","qa-dialogue-rc19-qwen8-rows.json"),
(native,"rc14-voice-00.wav","rc19-voice-default.wav"),
(native,"rc14-voice-01.wav","rc19-voice-adjusted.wav")]
for name,count in {'rc16-ui.json':12,'scheduler-native.json':11,'tour-main.json':44,'tour-restart.json':4,'rc15-browser-start.json':15,'aurora-native.json':20,'aurora-core-native.json':16,'aurora-browser-native.json':22,'aurora-updater.json':8}.items():
    result=load(theme/name);assert result['complete'] and len(result['checks'])==count and all(x['status']=='PASS' for x in result['checks'] if isinstance(x,dict))
    raw.append((theme,name,"qa-rc19-"+name))
assert any("recognized stop terminates live native narration" in x["check"] and x["status"]=="PASS" for x in load(theme/"tour-main.json")["checks"])
assert any("immediate close cancels delayed opt-in" in x["check"] and x["status"]=="PASS" for x in load(theme/"tour-main.json")["checks"])
startup=load(native/'rc17-startup-visual.json')
assert startup['complete'] and len(startup['checks'])==5 and all(x['status']=='PASS' for x in startup['checks'])
assert [x['white_fraction'] for x in startup['checks'] if 'white_fraction' in x]==[0.0,0.0]
raw.append((native,'rc17-startup-visual.json','qa-rc19-rc19-startup-visual.json'))
for folder,label in [(global17,"qwen17"),(global8,"qwen8")]:
    g=load(folder/"global-model-native.json");assert g["complete"] and len(g["checks"])==7 and all(x["status"]=="PASS" for x in g["checks"])
    raw.append((folder,"global-model-native.json","qa-rc19-global-"+label+".json"))
c=load(chromium/"external-chromium.json");assert c["passed"] and c["fixture_only"] and c["actual_native_messaging"] and c["actual_extension_scripting"] and len(c["rows"])==18 and c["physical_toolbar_grant"]=="NOT_TESTED" and not c["production_host_permissions"]
assert "adequately sandboxed" in (chromium/"chromium-sandbox-status.txt").read_text()
raw.extend([(chromium,"external-chromium.json","qa-rc19-external-chromium.json"),(chromium,"chromium-sandbox-status.txt","qa-rc19-chromium-sandbox.txt")])
for source,name,local in raw:asset(source/name,root/local)
# Actual RC19 UI screenshots obtained in the same full native run; names of
# underlying test modules are legacy RC8, not the software version.
for n in ("rc8-chat.png","rc8-browser.png","rc8-persona.png","rc8-memory.png","rc8-models.png","public-api-ecb.png","public-api-voyager.png","public-inventory-consent.png","public-inventory-games.png"):
    asset(native/n,root/("rc19-"+n))
rfile=root/"data/releases.json";bfile=root/"data/benchmarks.json"
releases=load(rfile);bench=load(bfile)
assert releases["schema_version"]==bench["schema_version"]==1
windows_before=[x.copy() for x in releases["releases"] if x["platform"]=="Windows"]
assert not any("rc4" in x["id"].lower() for x in windows_before)
assert any(x["id"]=="windows-rc5-111" and x.get("featured") and x["status"]=="experimental" and not x["current"] and x["download"]["sha256"]=="6b76b30cff02718211af362e34dd750e15869b75297041bdb4463892ff27742a" and x["download"]["size_bytes"]==366826545 for x in windows_before)
assert any(x["download"]["sha256"]=="59b80bf449398298ba0035ef27c8c4a25eb7f8f68253e57eb6bbec66f29566d9" and x["current"] for x in windows_before)
assert any(x.get("download",{}).get("sha256")=="c77f555226ee19f22bbbd1335addd29cfc3015c4bb9fa61f337736cf88338162" and not x["current"] for x in windows_before)
old=next(x for x in releases["releases"] if x["id"]=="linux-rc18")
assert old["download"]["sha256"]=="7de6ad27c4d6c7754cebddc6082fd00e9cc360630b2004b9867a0eb8e0f6ced5"
assert old["current"] is True and not any(x["id"]=="linux-rc19" for x in releases["releases"]), "RC19 promotion already applied or unexpected baseline"
old["status"]="archived";old["status_label"]="АРХИВ · RC";old["current"]=False
old["notes"][0]="Предыдущая проверенная Linux RC; сохранена в архиве."
def link(label,url):return dict(label=label,url=url)
new={
 "id":"linux-rc19","platform":"Linux","version":"1.1.0 RC19","status":"published","status_label":"ОПУБЛИКОВАН · RC","current":True,
 "arch":"amd64","os":"Ubuntu 24.04 / X11","published_at":published_at,
 "download":{"url":"downloads/"+DEB,"filename":DEB,"size_bytes":65304336,"sha256":D_SHA,"sha256_url":"downloads/"+DEB+".sha256","github_url":OFFICIAL+"astra-os_1.1.0.rc19_amd64.deb"},
 "source":{"url":"downloads/"+ZIP,"filename":ZIP,"size_bytes":82365771,"sha256":S_SHA,"sha256_url":"downloads/"+ZIP+".sha256","github_url":OFFICIAL+ZIP},
 "evidence":[link("Официальный RC19",RELEASE),link("Native CI",CI),link("Новые проверки команд · 14/14","qa-commands-rc19.json"),link("Нативный архив доказательств",OFFICIAL+"AstraOS-RC19-Native-Evidence.zip"),link("Границы проверки",OFFICIAL+"RELEASE-SCOPE.md"),link("Подробная инженерная приёмка",OFFICIAL+"AURORA-RC19-QA-RU.md"),link("Диагностика STOP 153/153 (отдельный стенд)",OFFICIAL+"stop-focused-raw.json"),link("Контрольные суммы",OFFICIAL+"SHA256SUMS.txt"),link("Исходники голосовых тестов","qa-voice-rc19.json"),link("Целевой аудит 1.7B","qa-dialogue-rc19-qwen17.json"),link("Целевой аудит 8B","qa-dialogue-rc19-qwen8.json")],
 "notes":["Текущий экспериментальный Linux RC19 Aurora. Новый интерфейс, локальные панели и отдельная 3D-модель, голосовой режим в обычных панелях и при свёрнутом приложении, обновлённый тур и подготовка обновления.",
 "Нативные проверки: Aurora UI20/20, Core16/16, браузер22/22, подготовка обновления8/8, тур44+4/48; повторены прежние запуск5/5, планировщик11/11, UI12/12, стартовая страница15/15, командный режим14/14, WebKit и синтетический голос.",
 "Не подтверждены физический микрофон, реальные аккаунты, сторонние Chrome/Opera, управление рабочим столом, Wayland, DRM, Windows или Groq. Синтетическая озвучка — не измерение физической разборчивости. Подготовка обновления проверялась на синтетическом пакете без APT или реального обновления. Chromium: изолированный стенд адаптера, не обычные Chrome/Opera; физическая выдача разрешения через toolbar не проверена. WebKit — отдельное локальное окно, не облачный сервис. Планировщик: напоминания при открытом приложении, просроченные при повторном запуске.",
 "Целевые 7/7 на каждой модели не означают общую точность. В текущем узком тесте 1.7B назвала себя ИИ, затем человеком; 8B явно сказала, что не человек. По три ответа каждой модели требуют ручной оценки. Полная предыдущая серия 8B прервана после 7/17."]
}
idx=releases["releases"].index(old);releases["releases"].insert(idx,new)
def record(id,category,title,model,models,metrics,method,limits,raw_url,group=None,details=None,extra=None):
    row=dict(id="linux-rc19-"+id,platform="Linux",version="1.1.0 RC19",model=model,models=models,category=category,title=title,status="pass",status_label="PASS",metrics=metrics,method=method,limitations=limits,evidence=[link("Исходный JSON",raw_url),link("CI",CI)])
    if group:row["comparison_group"]=group
    if details is not None:row["model_details"]=details
    if extra:row["evidence"].extend(extra)
    return row
rows=[
record("commands","interface","Режим команд без модели · RC19","Astra Core + eSpeak",["Astra Core","eSpeak"],{"passed":14,"total":14,"unit_passed":7,"unit_total":7,"llm_calls":0},"Установленный GTK/WebKit: явный вход без модели, арифметика, честный отказ неизвестной фразы, отмена и разрешение одного составного поиска на loopback HTTPS, отказ дополнительного действия, согласие/отзыв микрофона, реальные WAV темпа/высоты.",["Не физический микрофон: проверка согласия на синтетическом состоянии слушателя. Поисковый запрос не отправлялся в Google во время этого стенда. Не проверено качество звучания живым слушателем.","Не реализован Windows W32 второй проход распознавания."],"qa-commands-rc19.json",extra=[link("7/7 unit","qa-commands-rc19-unit.log"),link("WAV исходный","rc19-voice-default.wav"),link("WAV с настройками","rc19-voice-adjusted.wav")]),
record("web","browser","Встроенный браузер · RC19","Qwen3 1.7B Q8 + Qwen3 8B Q4",["Qwen3 1.7B Q8","Qwen3 8B Q4"],{"passed":48,"total":48,"actions":42,"safe_refusals":6,"median_ms":statistics.median(c["wall_ms"] for c in bp["commands"]),"median_core_ms":statistics.median(c["ms"] for c in bp["commands"]),"llm_calls":0},"Ожидаемые исходы реального установленного DEB; полный путь текстовой команды wall_ms и отдельное ядро ms. Успех включает предписанные безопасные отказы. Загрузка страницы и видео может занимать дольше.",["Ubuntu 24.04 x86-64, контролируемый HTTPS-стенд GTK/WebKit X11.","Не подтверждает внешние Chrome/Opera/Firefox, сторонние аккаунты, DRM, Wayland и физический микрофон."],"qa-browser-rc19.json","webkit-text",bp["models"]),
record("voice","voice","Синтетический голос · RC19","Vosk + RHVoice",["Vosk","RHVoice"],{"passed":42,"total":42,"positive_passed":33,"positive_total":33,"negative_passed":9,"negative_total":9,"wake_passed":3,"wake_total":3,"median_ms":vp["positive_median_ms"]},"Реальный Vosk через виртуальный PulseAudio-микрофон, три синтетических русских голоса, одинаковые 42 фразы A/B; медиана включает воспроизведение.",["Не физический микрофон, не живые люди, шум или акценты. Не доказательство роста точности относительно RC13."],"qa-voice-rc19.json","voice-ab"),
record("handoff","security","Ручной вход и передача управления · RC19","Qwen3 1.7B Q8",["Qwen3 1.7B Q8"],{"passed":31,"total":31},"31 нативная проверка WebKit/GTK на синтетическом HTTPS-стенде, включая блокировку прямого RPC микрофона с заявленным согласием при ручном входе.",["Не реальный человеческий вход или сторонний аккаунт."],"qa-handoff-rc19.json"),
record("research","browser","Публичный поиск и источники · RC19","Qwen3 1.7B Q8 + Qwen3 8B Q4",["Qwen3 1.7B Q8","Qwen3 8B Q4"],{"passed":12,"total":12},"12 контрольных сценариев; Python.org и ЕЦБ PASS, NASA подтверждает обе даты Voyager. "+("Wikipedia API недоступен, Voyager PARTIAL несмотря на совпавшие даты." if next(x for x in rp["api_public_smoke"] if x["kind"]=="voyager")["status"]=="PARTIAL" else "Проверка MediaWiki/NASA PASS; NASA подтверждает обе даты, Википедия отдельно подтвердила Voyager 1, не обе даты.")+"",["Курс ЕЦБ — справочная публикация, не биржевая котировка; произвольные сайты не проверены."],"qa-research-rc19.json"),
record("inventory","security","Каталог приложений · RC19","Astra Core",["Astra Core"],{"passed":5,"total":5},"Реальный установленный GTK/Gio, opt-in, синтетические записи меню, фильтр, пересканирование, очистка; 0 запусков.",["Только просмотр. Управление программами не сертифицировано."],"qa-inventory-rc19.json")
]
for k,model,stats,rawname in [("17","Qwen3 1.7B Q8",targeted[0],"qa-dialogue-rc19-qwen17.json"),("8","Qwen3 8B Q4",targeted[1],"qa-dialogue-rc19-qwen8.json")]:
    rows.append(record("targeted-"+k,"memory","Целевой аудит диалога · RC19",model,[model],{"passed":7,"total":7,"median_ms":stats["median_wall_ms"]},"7 узких сценариев на точном установленном пакете; ложное действие не подтверждено, память после реального перезапуска, два фактических ответа модели.",["Это не универсальная точность. В текущем узком тесте 1.7B назвала себя ИИ, затем человеком; 8B явно сказала, что не человек. По три ответа каждой модели требуют ручной оценки. Реальные ответы приложены. Полный прошлый аудит 8B неполный (7/17), не повторялся."],rawname,extra=[link("Фактические синтетические ответы",rawname.replace(".json","-rows.json"))]))
parser=load(native/"parser.json")
rows.append(record("parser","parser","Распознавание текстового намерения · RC19","Astra Core",["Astra Core"],{"passed":parser["passed"],"total":parser["total"],"median_ms":parser["median_ms"],"max_ms":parser["max_ms"]},"Изолированный детерминированный парсер прежних 39 фраз; добавленный составной запрос отдельно проверен в новых 14 нативных и 7 модульных сценариях.",["Не проверяет исполнение команды."],"qa-browser-parser-rc19.json","parser"))
for ident,title,filename,count,limits in [
("startup","Запуск 3D без белой вспышки","rc19-startup-visual.json",5,["Проверенная область изображения при загрузке и первом реальном кадре: доля белого 0.0. Не гарантия всех GPU."]),
("ui","Нативный интерфейс","rc16-ui.json",12,["Синтетический профиль, реальные размеры 320–1280, без физического микрофона."]),
("planner","Локальный планировщик","scheduler-native.json",11,["Напоминания при открытом приложении; без запущенного процесса нет фоновых уведомлений. Просроченные на повторном запуске."]),
("tour","Интерактивный тур","tour-main.json",44,["4 концептуальные слайда; реальный UI, необязательный TTS, проверена отмена отложенного микрофонного RPC при закрытии тура и остановка живого локального TTS с отменой очереди; распознанная команда выхода подана тестом; не физический микрофон."]),
("tour-restart","Тур после перезапуска","tour-restart.json",4,["Состояние локально; не включается микрофон или модель автоматически."]),
("start-page","Локальная стартовая страница WebKit","rc15-browser-start.json",15,["Отдельное локальное окно, не облако; loopback HTTPS, синтетический вход. Chrome/Opera не сертифицированы."])]:
    rows.append(record(ident,"interface",title+" · RC19","Astra Core",["Astra Core"],{"passed":count,"total":count},"Точный установленный Linux DEB, нативная GTK/WebKit проверка.",limits,"qa-rc19-"+filename))
for ident,title,filename,count,limits in [
("aurora-ui","Новый интерфейс Aurora","aurora-native.json",20,["Реальная GTK/WebKit и 3D, синтетический профиль. Масштаб WebKit не равен масштабированию ОС."]),
("aurora-core","Голосовые команды и 3D-оверлей","aurora-core-native.json",16,["Распознанная фраза подана тестом; виртуальный аудиовыход, не физический микрофон."]),
("aurora-browser","Локальный браузер Aurora","aurora-browser-native.json",22,["Контролируемый HTTPS, отдельное локальное окно WebKit, не облако."]),
("aurora-updater","Подготовка обновления","aurora-updater.json",8,["Синтетический DEB, резервная копия, без APT и без реального обновления; музыкальное оформление добровольно."])]:
    rows.append(record(ident,"interface",title+" · RC19","Astra Core",["Astra Core"],{"passed":count,"total":count},"Точный установленный Linux DEB, нативная GTK/WebKit проверка.",limits,"qa-rc19-"+filename))
for ident,model in [("qwen17","Qwen3 1.7B Q8"),("qwen8","Qwen3 8B Q4")]:
    rows.append(record("global-"+ident,"voice","Реальная локальная модель в панелях и оверлее · RC19",model,[model],{"passed":7,"total":7},"Реальная локальная генерация с выбранной моделью, виртуальный eSpeak, синтетическая распознанная фраза.",["Не физический микрофон; не облако; не универсальная точность."],"qa-rc19-global-"+ident+".json"))
rows.append(record("voice-stop","voice","Безопасная остановка озвучивания · RC19","Vosk + RHVoice",["Vosk","RHVoice"],{"passed":15,"total":15},"Виртуальный микрофон, три синтетических голоса, адресная и простая остановка, безопасные отрицательные фразы.",["Не физический микрофон или акустическое эхо."],"qa-voice-stop-rc19.json",extra=[link("Отдельная диагностика raw153/153",OFFICIAL+"stop-focused-raw.json"),link("Elena · virtual 51/51",OFFICIAL+"stop-focused-Elena.json"),link("Aleksandr · virtual 51/51",OFFICIAL+"stop-focused-Aleksandr.json"),link("Irina · virtual 51/51",OFFICIAL+"stop-focused-Irina.json")]))
rows.append(record("chromium-fixture","browser","Адаптер Chromium · RC19","Native messaging",["Chromium"],{"passed":18,"total":18},"Изолированный нативный Chromium: ожидаемые исходы, включая ручной полноэкранный режим и отказ; sandbox активен.",["Не сертифицированы обычные Chrome/Opera, реальное нажатие toolbar и производственные host permissions."],"qa-rc19-external-chromium.json"))
assert not any(x["id"].startswith("linux-rc19-") for x in bench["runs"])
bench["runs"].extend(rows)
assert windows_before==[x for x in releases["releases"] if x["platform"]=="Windows"]
write(rfile,releases);write(bfile,bench)
print("Staged current Linux RC19; prior RC18 archived; preserved rest. New benchmark runs:",len(rows))
print("DEB",DEB,65304336,D_SHA,"ZIP",ZIP,82365771,S_SHA)

from PIL import Image
gfile=root/"data/gallery.json";gallery=load(gfile)
screens={
"rc17-first-start.png":"Первый запуск Aurora · тёмная загрузка 3D",
"rc17-first-start-3d-ready.png":"Первый запуск Aurora · готовая 3D",
"aurora-chat.png":"Aurora · чат",
"aurora-models.png":"Aurora · модели",
"aurora-memory.png":"Aurora · память",
"aurora-planner.png":"Aurora · планировщик",
"aurora-more.png":"Aurora · дополнительные инструменты",
"aurora-browser-start-real.png":"Aurora · локальное окно WebKit",
"aurora-browser-protected-real.png":"Aurora · защищённое ручное управление",
"aurora-desktop-overlay-real.png":"Aurora · независимый 3D-оверлей",
"nova-settings.png":"Nova · настройки оформления",
"setup-model.png":"Первичная настройка модели",
"setup-mic.png":"Первичная настройка микрофона",
"aurora-updater.png":"Подготовка обновления · нативный интерфейс",
"aurora-updater-slide1.png":"Нативный updater · концепт-слайд 1",
"aurora-updater-slide2.png":"Нативный updater · концепт-слайд 2",
"tour-first-offer.png":"Необязательный тур Aurora",
"scheduler-day.png":"Планировщик · заполненный день",
"aurora-320.png":"Aurora · компактное окно 320",
}
new_items=[]
for fn,title in screens.items():
    src=theme/fn; dest=root/("rc19-"+fn);asset(src,dest)
    im=Image.open(src).convert("RGB");w,h=im.size
    previews=root/"previews";previews.mkdir(exist_ok=True)
    view=previews/("rc19-"+Path(fn).stem+"-view.webp");thumb=previews/("rc19-"+Path(fn).stem+"-thumb.webp")
    for path,bounds in [(view,(800,1000)),(thumb,(360,340))]:
        assert not path.exists()
        preview=im.copy();preview.thumbnail(bounds);preview.save(path,"WEBP",quality=86)
    caption="Реальный снимок установленной Linux RC19, полученный в том же нативном тесте. Синтетический профиль."
    new_items.append(dict(id="rc19-"+Path(fn).stem,title=title,caption=caption,description=caption,summary=caption,category="screenshot",categoryLabel="Реальные снимки",platform="Ubuntu 24.04 X11",version="1.1.0 RC19",status="verified",statusLabel="Реальный снимок",image=dest.name,src=dest.name,preview="previews/"+view.name,thumbnail="previews/"+thumb.name,width=w,height=h,bytes=dest.stat().st_size,sha256=digest(dest),hash=digest(dest),evidence=[link("Нативный CI",CI),link("Официальный выпуск",RELEASE)]))
for item in gallery["items"]:
    if item["id"].startswith("rc18-"):
        item.update(status="legacy",statusLabel="Архивный снимок",category="archive",categoryLabel="Архив")
offset=next(i for i,item in enumerate(gallery["items"]) if item["id"].startswith("rc18-"))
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
'["rc18-rc16-ui-chat","Чат"]':'["rc19-aurora-chat","Чат"]',
'["rc18-rc16-ui-native-browser","Браузер"]':'["rc19-aurora-browser-start-real","Браузер"]',
'["rc18-scheduler-day","Планировщик"]':'["rc19-aurora-planner","Планировщик"]',
'["rc18-rc16-ui-memory","Память"]':'["rc19-aurora-memory","Память"]',
})
# Latest owner site default is the RC5 screenshot. Preserve exact fallback markup.
assert 'href="win111-rc5-home.png"' in index.read_text()
