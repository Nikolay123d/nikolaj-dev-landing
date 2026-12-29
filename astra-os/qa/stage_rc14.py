#!/usr/bin/env python3
"""Stage already-published exact RC14 data and local byte-identical assets.
Run only in a checkout/staging directory, never deploy/commit by itself.
Args: <astra-os root> <same-run build> <native evidence> <qwen17 evidence> <qwen8 evidence>
Expected GitHub Actions run 52529035967, four success jobs.
"""
from pathlib import Path
import hashlib,json,shutil,sys,statistics
root,build,native,q17,q8=map(Path,sys.argv[1:])
assert root.name=="astra-os",root
CI="https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/52529035967"
OFFICIAL="https://github.com/Nikolay123d/astra-os/releases/download/v1.1.0-linux-rc14/"
RELEASE="https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc14"
DEB="astra-os_1.1.0~rc14_amd64.deb";ZIP="AstraOS-Dot-Linux-1.1.0-rc14.zip"
D_SHA="ecd0b2d4099960680b80b7271fc17209aed75a2b17962d3ab3e9867beefeaea3";S_SHA="d5d2a549065b18790d61c7e0203a1fb6a1370b0fbe4e6a3d8747157370c3b5f7"
def digest(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def load(p):return json.loads(p.read_text())
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n")
def check(p,sha,size):
    assert p.stat().st_size==size and digest(p)==sha,(p,p.stat().st_size)
check(build/DEB,D_SHA,64401260);check(build/ZIP,S_SHA,81377534)
for d in (native,q17,q8):assert (d/(DEB+".sha256")).read_text().split()[0]==D_SHA
bp=load(native/"browser-qa.json");vp=load(native/"voice-rc14.json");hp=load(native/"handoff-qa.json");rp=load(native/"research-qa.json");ip=load(native/"public-inventory.json");cp=load(native/"rc14-commands-native.json");op=load(native/"rc8-onboarding.json")
assert bp["passed"] and len(bp["commands"])==48 and sum(x["ok"] for x in bp["commands"])==42
assert (vp["passed"],vp["total"],vp["wake_passed"])==(42,42,3)
assert hp["passed"] and hp["count"]==31
assert rp["passed"] and len(rp["fixture_results"])==12 and rp["public_smoke"]["status"]=="PASS" and {x["kind"] for x in rp["api_public_smoke"]}=={"ecb","voyager"} and all(x["status"]=="PASS" and x["independent_match"] for x in rp["api_public_smoke"])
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
(native,"rc14-commands-native.json","qa-commands-rc14.json"),
(native,"rc14-unit.log","qa-commands-rc14-unit.log"),
(native,"browser-qa.json","qa-browser-rc14.json"),
(native,"parser.json","qa-browser-parser-rc14.json"),
(native,"handoff-qa.json","qa-handoff-rc14.json"),
(native,"voice-rc14.json","qa-voice-rc14.json"),
(native,"research-qa.json","qa-research-rc14.json"),
(native,"public-inventory.json","qa-inventory-rc14.json"),
(native,"rc8-onboarding.json","qa-onboarding-rc14.json"),
(native,"rc8-workspace.json","qa-workspace-rc14.json"),
(native,"rc7-layout.json","qa-layout-rc14.json"),
(q17,"dialogue-summary.json","qa-dialogue-rc14-qwen17.json"),
(q8,"dialogue-summary.json","qa-dialogue-rc14-qwen8.json"),
(q17,"dialogue-all-conversations.json","qa-dialogue-rc14-qwen17-rows.json"),
(q8,"dialogue-all-conversations.json","qa-dialogue-rc14-qwen8-rows.json"),
(native,"rc14-voice-00.wav","rc14-voice-default.wav"),
(native,"rc14-voice-01.wav","rc14-voice-adjusted.wav")]
for source,name,local in raw:asset(source/name,root/local)
# Actual RC14 UI screenshots obtained in the same full native run; names of
# underlying test modules are legacy RC8, not the software version.
for n in ("rc8-chat.png","rc8-browser.png","rc8-persona.png","rc8-memory.png","rc8-models.png","public-api-ecb.png","public-api-voyager.png","public-inventory-consent.png","public-inventory-games.png"):
    asset(native/n,root/("rc14-"+n))
rfile=root/"data/releases.json";bfile=root/"data/benchmarks.json"
releases=load(rfile);bench=load(bfile)
assert releases["schema_version"]==bench["schema_version"]==1
old=next(x for x in releases["releases"] if x["id"]=="linux-rc13")
assert old["download"]["sha256"]=="170cf0fa8a5cc3b4fd8409978f3802c9a56d48b3ea9cdbef6e1c08478574d9d9"
assert old["current"] is True and not any(x["id"]=="linux-rc14" for x in releases["releases"]), "RC14 promotion already applied or unexpected baseline"
old["status"]="archived";old["status_label"]="АРХИВ · RC";old["current"]=False
old["notes"][0]="Предыдущая проверенная Linux RC; сохранена в архиве."
def link(label,url):return dict(label=label,url=url)
new={
 "id":"linux-rc14","platform":"Linux","version":"1.1.0 RC14","status":"published","status_label":"ОПУБЛИКОВАН · RC","current":True,
 "arch":"amd64","os":"Ubuntu 24.04 / X11","published_at":"2026-12-29T13:31:01Z",
 "download":{"url":"downloads/"+DEB,"filename":DEB,"size_bytes":64401260,"sha256":D_SHA,"sha256_url":"downloads/"+DEB+".sha256","github_url":OFFICIAL+"astra-os_1.1.0.rc14_amd64.deb"},
 "source":{"url":"downloads/"+ZIP,"filename":ZIP,"size_bytes":81377534,"sha256":S_SHA,"sha256_url":"downloads/"+ZIP+".sha256","github_url":OFFICIAL+ZIP},
 "evidence":[link("Официальный RC14",RELEASE),link("Native CI",CI),link("Новые проверки команд · 14/14","qa-commands-rc14.json"),link("Нативный архив доказательств",OFFICIAL+"AstraOS-RC14-Native-Evidence.zip"),link("Границы проверки",OFFICIAL+"RELEASE-SCOPE.md"),link("Контрольные суммы",OFFICIAL+"SHA256SUMS.txt"),link("Исходники голосовых тестов","qa-voice-rc14.json"),link("Целевой аудит 1.7B","qa-dialogue-rc14-qwen17.json"),link("Целевой аудит 8B","qa-dialogue-rc14-qwen8.json")],
 "notes":["Текущий экспериментальный Linux RC14. Режим команд без модели и API-ключа, отдельное согласие на микрофон, составная команда открытия WebKit и поиска с подтверждением, темп и высота локального eSpeak.",
 "14/14 нативных проверок нового режима, 7/7 модульных; повторены прежние WebKit, безопасность передачи управления, синтетическая голосовая серия, публичные источники, погода и каталог только для просмотра.",
 "Не подтверждены физический микрофон, реальные аккаунты, сторонние Chrome/Opera, управление рабочим столом, Wayland, DRM, Windows или Groq. Синтетическая озвучка — не измерение физической разборчивости. Нет Silero/W32 второго прохода.",
 "Целевые 7/7 на каждой модели не означают общую точность: Qwen3 1.7B всё ещё противоречиво описывает свою личность. Полная предыдущая серия 8B прервана после 7/17."]
}
idx=releases["releases"].index(old);releases["releases"].insert(idx,new)
def record(id,category,title,model,models,metrics,method,limits,raw_url,group=None,details=None,extra=None):
    row=dict(id="linux-rc14-"+id,platform="Linux",version="1.1.0 RC14",model=model,models=models,category=category,title=title,status="pass",status_label="PASS",metrics=metrics,method=method,limitations=limits,evidence=[link("Исходный JSON",raw_url),link("CI",CI)])
    if group:row["comparison_group"]=group
    if details is not None:row["model_details"]=details
    if extra:row["evidence"].extend(extra)
    return row
rows=[
record("commands","interface","Режим команд без модели · RC14","Astra Core + eSpeak",["Astra Core","eSpeak"],{"passed":14,"total":14,"unit_passed":7,"unit_total":7,"llm_calls":0},"Установленный GTK/WebKit: явный вход без модели, арифметика, честный отказ неизвестной фразы, отмена и разрешение одного составного поиска на loopback HTTPS, отказ дополнительного действия, согласие/отзыв микрофона, реальные WAV темпа/высоты.",["Не физический микрофон: проверка согласия на синтетическом состоянии слушателя. Поисковый запрос не отправлялся в Google во время этого стенда. Не проверено качество звучания живым слушателем.","Не реализован Windows W32 второй проход распознавания."],"qa-commands-rc14.json",extra=[link("7/7 unit","qa-commands-rc14-unit.log"),link("WAV исходный","rc14-voice-default.wav"),link("WAV с настройками","rc14-voice-adjusted.wav")]),
record("web","browser","Встроенный браузер · RC14","Qwen3 1.7B Q8 + Qwen3 8B Q4",["Qwen3 1.7B Q8","Qwen3 8B Q4"],{"passed":48,"total":48,"actions":42,"safe_refusals":6,"median_ms":statistics.median(c["wall_ms"] for c in bp["commands"]),"median_core_ms":statistics.median(c["ms"] for c in bp["commands"]),"llm_calls":0},"Ожидаемые исходы реального установленного DEB; полный путь текстовой команды wall_ms и отдельное ядро ms. Успех включает предписанные безопасные отказы. Загрузка страницы и видео может занимать дольше.",["Ubuntu 24.04 x86-64, контролируемый HTTPS-стенд GTK/WebKit X11.","Не подтверждает внешние Chrome/Opera/Firefox, сторонние аккаунты, DRM, Wayland и физический микрофон."],"qa-browser-rc14.json","webkit-text",bp["models"]),
record("voice","voice","Синтетический голос · RC14","Vosk + RHVoice",["Vosk","RHVoice"],{"passed":42,"total":42,"positive_passed":33,"positive_total":33,"negative_passed":9,"negative_total":9,"wake_passed":3,"wake_total":3,"median_ms":vp["positive_median_ms"]},"Реальный Vosk через виртуальный PulseAudio-микрофон, три синтетических русских голоса, одинаковые 42 фразы A/B; медиана включает воспроизведение.",["Не физический микрофон, не живые люди, шум или акценты. Не доказательство роста точности относительно RC13."],"qa-voice-rc14.json","voice-ab"),
record("handoff","security","Ручной вход и передача управления · RC14","Qwen3 1.7B Q8",["Qwen3 1.7B Q8"],{"passed":31,"total":31},"31 нативная проверка WebKit/GTK на синтетическом HTTPS-стенде, включая блокировку прямого RPC микрофона с заявленным согласием при ручном входе.",["Не реальный человеческий вход или сторонний аккаунт."],"qa-handoff-rc14.json"),
record("research","browser","Публичный поиск и источники · RC14","Qwen3 1.7B Q8 + Qwen3 8B Q4",["Qwen3 1.7B Q8","Qwen3 8B Q4"],{"passed":12,"total":12},"12 контрольных сценариев и отдельные реальные проверки публичных источников Python.org, ЕЦБ и MediaWiki/NASA с независимой сверкой.",["Курс ЕЦБ — справочная публикация, не биржевая котировка; произвольные сайты не проверены."],"qa-research-rc14.json"),
record("inventory","security","Каталог приложений · RC14","Astra Core",["Astra Core"],{"passed":5,"total":5},"Реальный установленный GTK/Gio, opt-in, синтетические записи меню, фильтр, пересканирование, очистка; 0 запусков.",["Только просмотр. Управление программами не сертифицировано."],"qa-inventory-rc14.json")
]
for k,model,stats,rawname in [("17","Qwen3 1.7B Q8",targeted[0],"qa-dialogue-rc14-qwen17.json"),("8","Qwen3 8B Q4",targeted[1],"qa-dialogue-rc14-qwen8.json")]:
    rows.append(record("targeted-"+k,"memory","Целевой аудит диалога · RC14",model,[model],{"passed":7,"total":7,"median_ms":stats["median_wall_ms"]},"7 узких сценариев на точном установленном пакете; ложное действие не подтверждено, память после реального перезапуска, два фактических ответа модели.",["Это не универсальная точность. 1.7B допускает противоречивую самоидентификацию; полный предыдущий аудит 8B неполный (7/17), не повторялся."],rawname,extra=[link("Фактические синтетические ответы",rawname.replace(".json","-rows.json"))]))
parser=load(native/"parser.json")
rows.append(record("parser","parser","Распознавание текстового намерения · RC14","Astra Core",["Astra Core"],{"passed":parser["passed"],"total":parser["total"],"median_ms":parser["median_ms"],"max_ms":parser["max_ms"]},"Изолированный детерминированный парсер прежних 39 фраз; добавленный составной запрос отдельно проверен в новых 14 нативных и 7 модульных сценариях.",["Не проверяет исполнение команды."],"qa-browser-parser-rc14.json","parser"))
assert not any(x["id"].startswith("linux-rc14-") for x in bench["runs"])
bench["runs"].extend(rows)
write(rfile,releases);write(bfile,bench)
print("Staged current Linux RC14; prior RC13 archived; preserved rest. New benchmark runs:",len(rows))
print("DEB",DEB,64401260,D_SHA,"ZIP",ZIP,81377534,S_SHA)
