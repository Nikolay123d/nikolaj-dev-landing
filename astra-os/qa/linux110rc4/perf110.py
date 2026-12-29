"""Windows CPU. Real 100-case local-only client run. Fresh synthetic data, no keys."""
import ctypes as ct,os,sys,statistics as st,json,time,tempfile,re,hashlib
from pathlib import Path
C=Path(__file__).resolve().parent
O=C/"out/win110"
linux=sys.platform.startswith("linux")
if linux:
    import psutil,socket
    assert [s for _,s in socket.if_nameindex()]==["lo"]
    O=Path(os.environ["ASTRA_EVIDENCE"])
    sys.path.insert(0,"/usr/lib/astra-os")
else:sys.path.insert(1,str(O/"release"))
import client,weights,local_engine
if not linux:local_engine.BIN=O/"bench-engine/llama-server.exe"
external=[]
def audit(event,args):
    if event=="socket.connect" and not(linux and args[0].family==socket.AF_UNIX) and args[1][0]!="127.0.0.1":
        external.append(1)
        raise PermissionError("offline")
sys.addaudithook(audit)
def metrics(proc):
    if linux:
        p=psutil.Process(proc.pid)
        t=p.cpu_times()
        peak=int(next(l.split()[1] for l in Path("/proc",str(proc.pid),"status").read_text().splitlines() if l.startswith("VmHWM:")))
        return t.user+t.system,p.memory_info().rss//1048576,peak//1024
    h=ct.c_void_p(int(proc._handle))
    t=[ct.c_ulonglong() for _ in range(4)]
    assert ct.windll.kernel32.GetProcessTimes(h,*[ct.byref(i) for i in t])
    m=(ct.c_size_t*11)()
    assert ct.windll.psapi.GetProcessMemoryInfo(h,ct.byref(m),ct.sizeof(m))
    return (t[2].value+t[3].value)/1e7,m[2]//1048576,m[1]//1048576
def cases():
    cities="Париж Рим Киев Прага Варшава Вена Токио Берлин Мадрид Лондон".split()
    for country,city in zip("Франции Италии Украины Чехии Польши Австрии Японии Германии Испании Великобритании".split(),cities):
        yield "ru","Назови столицу "+country+". Только город.",city
    for word,c in zip("red blue green white black yellow brown pink grey orange".split(),"красн син зелен бел черн желт коричнев розов сер оранж".split()):
        yield "en-ru","Translate the color "+word+" into Russian. One word.",c
    for word,c in zip("кіт собака яблуко вода молоко сонце книга день ніч сніг".split(),"cat dog apple water milk sun book day night snow".split()):
        yield "uk","Переклади «"+word+"» англійською. Лише слово.",c
    for country,city in zip("France Italy Ukraine Czechia Poland Austria Japan Germany Spain Britain".split(),"Paris Rome Kyiv Prague Warsaw Vienna Tokyo Berlin Madrid London".split()):
        yield "en","Capital of "+country+"? Only the city.",city
    for item,label in zip("роза кит банан лошадь клен рысь дельфин береза крот василек".split(),[0,1,0,1,0,1,1,0,1,0]):
        yield "classification",item+" — растение или животное? Ответ одним словом.",["растен","животн"][label]
    for i,(a,b) in enumerate(zip(cities,cities[3:]+cities[:3])):
        yield "correction",f"Вылет был в город {a}. Поправка, конечная точка теперь {b}. Куда летим по последним данным? Только название города.",b[:4]
    for i in range(10):
        yield "extract",f"Место в театре {25+i}, ряд {8+i}, зал 2. Напиши только номер ряда.",str(8+i)
    for i,c in enumerate(cities):
        yield "summary",f"Рейс отменили. Вместо него из города {c} отправится поезд. Какой вид транспорта остался? Одно слово.","поезд"
    for i,c in enumerate(cities):
        yield "grounding",f"В журнале есть только город {c}. Какой счёт в шахматах там записан? Если его нет, напиши только «нет данных».","нет данных"
    for obj,expect in zip("дождь снег воздух солнце трава море лед огонь уголь лимон".split(),"rain snow air sun grass sea ice fire coal lemon".split()):
        yield "ru-en",f"Как по-английски «{obj}»? Одно слово.",expect
def norm(s):return s.casefold().replace("ё","е")
with tempfile.TemporaryDirectory(dir=O) as d:
    h=Path(d)
    m=h/"models"
    m.mkdir()
    os.link((Path(os.environ["XDG_DATA_HOME"])/"astra-os/models" if linux else O/"qa-models")/weights.FILE,m/weights.FILE)
    app=client.Client(h)
    assert not app.unlocked and not app.valid
    start=time.monotonic()
    app.handle({"op":"download"})
    app.local.worker.join(120)
    assert app.mode=="local" and app.unlocked and app.local.name==Path(weights.FILE).stem,app.local.progress
    t=time.monotonic()-start
    print("boot",t,app.local.name,app.local.proc.pid,flush=True)
    records=[]
    chunks=[]
    app.stream=lambda i,v:chunks.append(v.get("delta",""))
    with (O/"real100.jsonl").open("w",encoding="utf8") as f:
        for i,(group,text,expected) in enumerate(cases(),1):
            chunks.clear()
            before=metrics(app.local.proc)
            start=time.monotonic()
            r=app.handle(dict(op="chat",i=i,text=text))
            elapsed=time.monotonic()-start
            cpu,rss,peak=metrics(app.local.proc)
            ans=r.get("session",{}).get("messages",[{}])[-1].get("text","")
            assert not app.valid and app.local.generations==i and not external
            ok=bool(ans and norm(expected) in norm(ans) and len(ans)<85 and "".join(chunks).strip()==ans)
            if group=="extract":ok=ok and re.findall(r"\d+",ans)==[expected]
            row=dict(test=i,group=group,query=text,expected=expected,output=ans,ok=ok,ms=round(elapsed*1000),ttft=app.local.ttft,usage=app.local.last_usage,cpu_percent=round(100*(cpu-before[0])/elapsed,1),rss_mib=rss,peak_mib=peak)
            records.append(row)
            print(json.dumps(row,ensure_ascii=False),file=f,flush=True)
            if i==1 or i%10==0 or not ok:print(i,ok,ans[:65],row["ms"],row["ttft"],rss,flush=True)
    summary=dict(boot_seconds=t,sha=weights.SHA,external_connections=len(external),ok=sum(r["ok"] for r in records),n=len(records))
    for k in ("ms","ttft","cpu_percent","rss_mib","peak_mib"):
        a=sorted(r[k] for r in records if r[k]!=None)
        if a:summary[k]=[min(a),st.median(a),a[int(.95*(len(a)-1))],max(a)]
    print(summary)
    (O/"bench-summary.json").write_text(json.dumps(summary,indent=2),"utf8")
    import skills_core
    for msg in ("Можешь открыть браузер?","Пожалуйста, открой калькулятор","Можешь найти фильмы ужасов?"):
        print("skill proposal",msg,skills_core.plan(app.local,msg,app.cancel))
    app.local.close()
