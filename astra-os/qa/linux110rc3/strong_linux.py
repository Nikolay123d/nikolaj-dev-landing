"""Ubuntu QA. Only a fresh CI profile and synthetic user interactions are used."""
from pathlib import Path
import hashlib,importlib.util,json,os,shutil,socket,sqlite3,sys,threading,time
import psutil
assert sys.platform.startswith("linux") and os.geteuid()!=0
root=Path("/usr/lib/astra-os")
sys.path.insert(0,str(root))
import weights
data=Path(os.environ["XDG_DATA_HOME"])
out=Path(os.environ["ASTRA_EVIDENCE"])
assert data.name=="strong-test-profile" and out.name=="strong-evidence"
home=data/"astra-os"
small=home/"models"/weights.FILE
big=data/"extra"/"Qwen3-8B-Q4_K_M.gguf"
size=5027783488
sha="d98cdcbd03e17ce47681435b5150e34c1417f50b5c0019dd560e4882c5745785"
source="https://huggingface.co/Qwen/Qwen3-8B-GGUF/resolve/7c41481f57cb95916b40956ab2f0b139b296d974/"+big.name
def report(event,**fields):
    line=json.dumps(dict(event=event,**fields),ensure_ascii=False)
    print(line,flush=True)
    with (out/"strong.jsonl").open("a",encoding="utf8") as f:f.write(line+"\n")
def download():
    assert not home.exists() and not big.exists()
    ram=psutil.virtual_memory()
    total=ram.total
    limit=Path("/sys/fs/cgroup/memory.max")
    if limit.exists() and limit.read_text().strip().isdecimal():total=min(total,int(limit.read_text()))
    disk=shutil.disk_usage(data).free
    report("hardware",ram=ram.total,effective_limit=total,available=ram.available,disk=disk,cpu=os.cpu_count())
    assert total>=size+1350000000 and disk>=size+weights.SIZE+600000000
    # Reuse the installed resumable, SHA-pinned downloader in a separate module.
    # This never edits the client's weight defaults or publishes model data.
    spec=importlib.util.spec_from_file_location("larger_QA",weights.__file__)
    large=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(large)
    large.SIZE,large.SHA,large.FILE,large.URL=size,sha,big.name,source
    for module,target in ((weights,small),(large,big)):
        start=time.monotonic()
        for attempt in range(3):
            try:
                path=module.download(target.parent,threading.Event(),lambda **fields:None)
                break
            except OSError as exc:
                if attempt==2:raise RuntimeError(type(exc).__name__) from None
                time.sleep(3)
        assert path==target and target.stat().st_size==module.SIZE and weights.digest(path)==module.SHA
        report("download",file=target.name,bytes=module.SIZE,sha256=module.SHA,seconds=round(time.monotonic()-start,2))
def test():
    assert {n for _,n in socket.if_nameindex()}=={"lo"}
    assert weights.digest(small)==weights.SHA and weights.digest(big)==sha
    import client
    from skills_core import validate
    with sqlite3.connect(":memory:") as sql:sql.execute("CREATE VIRTUAL TABLE idx USING fts5(body)")
    generations=[]
    failures=[]
    turns=0
    def load(app,path,saved=False):
        before=app.local.proc
        if not saved:
            if path==big:assert app.local.add_path(path.parent)
            listing=app.handle({"op":"models"})["models"]
            row=next(m for m in listing if m["kind"]=="GGUF" and m["name"]==path.stem)
            assert row["size"]==path.stat().st_size and row["compatible"],row
        else:assert app.settings["localTarget"]["path"]==str(path)
        # On an 8 GB worker the two model processes might otherwise overlap.
        if before and psutil.virtual_memory().available<path.stat().st_size+1350000000:
            app.local.stop_process()
            report("released_previous_server",file=path.name)
        started=time.monotonic()
        init=app.handle({"op":"connect-model","id":"saved" if saved else row["id"]})
        assert "error" not in init,init.get("error")
        app.local.worker.join(130)
        state=app.handle({"op":"local-status"})
        assert state["progress"]["state"]=="ready" and state["entered"] and state["mode"]=="local",state["progress"]
        assert app.unlocked and not app.valid and app.local.name==path.stem and app.local.proc.poll() is None
        assert before is None or before.poll() is not None
        report("connected",file=path.name,via="saved" if saved else "manager",seconds=round(time.monotonic()-started,3))
    def ask(app,lang,prompt,expect="",tool=None,deterministic=False):
        nonlocal turns
        turns+=1
        proc=psutil.Process(app.local.proc.pid)
        t0=proc.cpu_times()
        g=app.local.generations
        chunks=[]
        app.stream=lambda _,data:chunks.append(data.get("delta",""))
        start=time.monotonic()
        reply=app.handle({"op":"chat","i":turns,"sid":"synthetic","text":prompt})
        elapsed=time.monotonic()-start
        cpu=proc.cpu_times()
        peak=int(next(line.split()[1] for line in Path("/proc",str(proc.pid),"status").read_text().splitlines() if line.startswith("VmHWM:")))
        calls=app.local.generations-g
        if tool:
            answer=reply.get("skill",{})
            ok=answer.get("name")==tool and validate(answer,prompt)==answer and calls==1
        else:
            answer=reply.get("session",{}).get("messages",[{}])[-1].get("text","")
            ok=expect.casefold() in answer.casefold() and calls==int(not deterministic)
            if not deterministic:ok=ok and "".join(chunks).strip()==answer
        report("response",file=app.local.name,test=lang,ok=ok,response=answer,error=reply.get("error"),
            model_calls=calls,ms=round(elapsed*1000),ttft=app.local.ttft if calls else None,
            rss=proc.memory_info().rss,peak_kib=peak,cpu_one_core_pct=round(100*(cpu.user+cpu.system-t0.user-t0.system)/elapsed,1))
        if not ok:failures.append(lang)
        if calls:generations.append(app.local.name)
        assert not app.valid and app.mode=="local"
    app=client.Client(home)
    try:
        assert not app.unlocked and not app.valid and not app.settings["sessions"]
        load(app,small)
        ask(app,"small-en","What is the capital of Italy? One word.","Rome")
        ask(app,"remember","Запомни, меня зовут Кира","Запомнила",deterministic=True)
        load(app,big)
        ask(app,"ru","Как называется столица Франции? Ответь по-русски одним словом.","Париж")
        ask(app,"uk","Як називається столиця України? Напиши назву одним словом українською.","Київ")
        ask(app,"en","What is the capital of Japan? One word in English.","Tokyo")
        ask(app,"recall-after-switch","Как меня зовут?","Кира",deterministic=True)
        ask(app,"calculator","Посчитай 23 * 17","391",deterministic=True)
        ask(app,"validated-browser-plan","Открой браузер",tool="open_browser")
        assert validate({"name":"open_application","argument":"calc.exe & whoami"},"Открой калькулятор") is None
        assert validate({"name":"open_browser","argument":""},"Не открывай браузер") is None
        assert app.memory.search("Кира")
        count=len(app.settings["sessions"][0]["messages"])
        assert count>=12
        for filename in (home/"profile.enc",home/"memory.sqlite3"):
            b=filename.read_bytes()
            assert "Кира".encode() not in b and b"capital of Japan" not in b
    finally:app.local.close()
    again=client.Client(home)
    try:
        assert len(again.settings["sessions"][0]["messages"])==count and again.memory.search("Кира")
        report("profile-reopened",messages=count)
        load(again,big,True)
        ask(again,"recall-after-reopen","Как меня зовут?","Кира",deterministic=True)
        load(again,small)
        ask(again,"small-return","What is the capital of Spain? One word in English.","Madrid")
    finally:again.local.close()
    report("summary",calls=len(generations),turns=turns,failures=failures,network="lo")
    assert not failures,failures
if __name__=="__main__":{"download":download,"test":test}[sys.argv[1]]()
