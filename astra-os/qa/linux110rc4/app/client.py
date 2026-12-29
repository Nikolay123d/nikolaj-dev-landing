"""Astra OS client. Private inherited pipes only. Never listen on a network port."""
import base64, json, os, re, secrets, sys, threading, time, sqlite3
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
import expert_api as api
import preferences
import skills_core as core
from memory_store import MemoryStore
import datetime
from local_engine import Local
import subprocess
from astra_memory import atomic

HOME=Path(os.environ.get("XDG_DATA_HOME") or Path.home()/".local/share")/"astra-os"
ROOT=Path(__file__).resolve().parent
REGISTRY={
 "groq":("Groq","GPT-OSS 120B / 20B","https://console.groq.com/keys"),
 "gemini":("Gemini","Google AI Studio","https://aistudio.google.com/apikey"),
 "openrouter":("OpenRouter","Gemma / Nemotron · :free","https://openrouter.ai/settings/keys"),
 "nvidia":("NVIDIA","Qwen 4 35B","https://build.nvidia.com/")}
api.PROVIDERS["gemini"]=("Gemini","https://generativelanguage.googleapis.com/v1beta/openai/chat/completions","gemini-2.5-flash","")
SLOTS=["groq","groq_light","gemini","nvidia","openrouter","openrouter_free"]
LABELS={n:api.slot_label(n) for n in SLOTS}
write_lock=threading.Lock()

def emit(i,payload):
    with write_lock:
        sys.stdout.buffer.write((json.dumps(dict(i=i,**payload),ensure_ascii=True)+"\n").encode())
        sys.stdout.buffer.flush()

class Client:
    def __init__(self,home):
        self.home=home
        from listener import Listener
        self.listener=Listener()
        home.mkdir(parents=True,exist_ok=True)
        def guard(path):
            if path.parent!=home or home.is_symlink() or path.is_symlink():raise ValueError()
        self.s=api.Store(SimpleNamespace(root=home/"memory",guard=guard))
        self.path=home/"profile.enc"
        self.lock=threading.RLock()
        self.settings=self.read(self.path) if self.path.exists() else {"order":list(REGISTRY),"sessions":[]}
        # Migrate priority from the six-service profile without deleting the user's vault.
        order=list(dict.fromkeys([*self.settings["order"],*REGISTRY]))
        self.settings["order"]=[p for p in order if p in REGISTRY]
        self.valid=set()
        self.mode=self.settings.get("mode","")
        self.local=Local(home)
        self.memory=MemoryStore(home,lambda b:api.protect(b),lambda b:api.protect(b,True))
        self.memory.enabled=self.settings.get("remember",True)
        if self.memory.enabled and self.settings.get("preferences"):self.memory.sync_profile(self.settings["preferences"])
        self.stream=None
        self.unlocked=False
        self.pending={}
        self.cancel=threading.Event()
        self.active=None
        self.results={}
        self.testing=set()
        self.s.monitoring=False
        self.s.order=self.order
        self.s.client_order=self.order
    def read(self,p):return json.loads(api.protect(p.read_bytes(),True))
    def save(self):
        if self.path.exists():atomic(self.home/"previous.enc",self.path.read_bytes())
        atomic(self.path,api.protect(json.dumps(self.settings,ensure_ascii=False).encode()))
    def order(self,*unused):
        return [n for p in self.settings["order"] if p in self.valid for n in SLOTS
                if api.credential(n)==p and self.s.available(n)]
    def describe(self):
        settings=self.s.load()
        states={k:("OK" if k in self.valid else self.results.get(k,"Сохранён" if settings.get(k) else "Не задан")) for k in REGISTRY}
        q=self.s.ledger.report(LABELS,{n:"READY" if api.credential(n) in self.valid else "NO_KEY" for n in SLOTS},set())
        return dict(providers=REGISTRY,order=self.settings["order"],states=states,entered=self.unlocked,reminders=True,
                    mode=self.mode,localName=self.local.name,savedModel=bool(self.settings.get("localTarget")),progress=self.local.progress,
                    ready=bool(self.valid),quotas=q,modules={**{x:(ROOT/x).is_dir() for x in ["chess_lib","vision","local-ai","tools"]},
                    "opera":(ROOT/"OperaBoard.exe").is_file()})
    def verify(self,p,key):
        if p=="gemini":
            req=api.Request("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200",headers={"x-goog-api-key":key})
            with api.build_opener(api.ProxyHandler({}),api.NoRedirect(),api.ExpertHTTPS()).open(req,timeout=6) as response:
                available=json.loads(response.read(4000000))
            names={m["name"].split("/")[-1] for m in available.get("models",[]) if "generateContent" in m.get("supportedGenerationMethods",[])}
            model=next((k for k in ("gemini-3.1-flash-lite","gemini-2.5-flash","gemini-2.5-flash-lite","gemini-3-flash-preview") if k in names),None)
            if not model:return "Нет модели"
            api.PROVIDERS[p]=("Gemini · "+model,api.PROVIDERS[p][1],model,"")
            LABELS[p]=api.PROVIDERS[p][0]
        if p=="openrouter":
            proof=api.verify_router(key)
            if not proof.get("verified"):return str(proof.get("http","Таймаут"))
        status="Пауза"
        for n in (p,api.LIGHT) if p=="groq" else (p,api.FREE) if p=="openrouter" else (p,):
            row=self.s.ledger.rows.get(n,{})
            if row.get("until",0)>time.time() or self.s.ledger.budget_reset(row):
                status="429" if row.get("http")==429 else "Пауза"
                continue
            stats={}
            answer,err=api.call(n,key,"Ответь одним словом: готово.",True,timeout=7,stats=stats)
            if self.s.load().get(p) in (None,key) or stats.get("http")==429:self.s.ledger.record(n,stats,err)
            if answer:return "OK"
            status=str(stats.get("http") or "Таймаут")
            if status=="200":status="Нет ответа"
            if status=="401":break
        return status
    def test(self,p,value,account):
        if p not in REGISTRY:raise ValueError()
        with self.lock:
            if p in self.testing:return dict(error="Проверка уже идёт")
            self.testing.add(p)
        try:
            old=self.s.load().get(p)
            key=value or old
            def check():
                try:
                    if not key:return "Не задан"
                    raw=key
                    if not re.fullmatch(r"[a-zA-Z0-9_.=-]{16,500}",raw) or not api.valid(p,raw):return "Формат"
                    return self.verify(p,key)
                except api.HTTPError as ex:return str(ex.code)
                except (OSError,TimeoutError):return "Таймаут"
                except Exception:return "Ошибка проверки"
            status=api.provider_health.bounded(lambda:dict(result=check()),18).get("result","Таймаут")
            with self.lock:
                if status=="OK":
                    if key!=old:
                        self.pending[p]=key
                    else:self.pending.pop(p,None)
                    self.valid.add(p)
                else:self.valid.discard(p);self.pending.pop(p,None)
                self.results[p]=status
                if not self.valid and self.mode=="cloud":self.unlocked=False;self.listener.control("off")
                return dict(self.describe(),tested=p,status=status)
        finally:
            with self.lock:self.testing.discard(p)
    def enter(self,order):
        with self.lock:
            if self.active is not None:return dict(error="Дождись завершения ответа.")
            if not self.valid or self.testing:return dict(error="Проверь хотя бы один ключ")
            if sorted(order)!=sorted(REGISTRY):raise ValueError()
            for p,k in self.pending.items():
                target=p
                # Keep the new key's successful validation counters.
                with self.s.lock:
                    current=self.s.load()
                    current[target]=k
                    atomic(self.s.path,api.protect(json.dumps(current).encode()))
                    for n in SLOTS:
                        if api.credential(n)==p:
                            self.s.until.pop(n,None)
                            self.s.changes[n]=self.s.changes.get(n,0)+1
                            if self.s.ledger.rows.get(n,{}).get("denied"):self.s.ledger.rotate([n])
            self.pending.clear()
            self.settings["order"]=order
            self.mode=self.settings["mode"]="cloud"
            self.s.monitoring=True
            self.save()
            self.unlocked=True
            return dict(self.describe(),sessions=self.settings["sessions"])
    def connected(self,target):
        with self.lock:
            self.settings["localTarget"]=target
            self.set_mode("local")
    def set_mode(self,mode):
        with self.lock:
            if self.active is not None:return dict(error="Сначала останови текущий ответ.")
            if mode!="local" and self.pending:return dict(error="Сначала сохрани проверенные ключи.")
            if mode not in ("local","cloud","hybrid"):return dict(error="Проверь режим.")
            if mode!="cloud" and not self.local.name:return dict(error="Сначала подключи локальную модель.")
            if mode!="local" and not self.valid:return dict(error="Сначала подключи облачный ключ.")
            self.settings["mode"]=mode
            self.save()
            self.mode=mode
            self.s.monitoring=mode!="local"
            self.unlocked=True
            return dict(self.describe(),sessions=self.settings["sessions"])
    def chat(self,a):
        text=a["text"].strip()
        if not 0<len(text)<=5000 or re.search(r"nvapi-|gsk_|sk-or-|AIza|sk-(?:proj-)?[\w-]{15,}|gh[pours]_|(?:пароль|password|api.?key|токен|bearer)\s*[:= ]\s*\S+",text,re.I):
            return dict(error="Проверь длину запроса и убери секретные данные.")
        with self.lock:
            if self.active is not None:return dict(error="Уже отвечаю")
            self.active=a["i"]
            self.cancel.clear()
            sessions=self.settings["sessions"]
            sid=a.get("sid") or secrets.token_hex(8)
            row=next((r for r in sessions if r["id"]==sid),None)
            if not row:
                row=dict(id=sid,title=text[:44],messages=[])
            turns=row["messages"]
            mode=self.mode
        t=time.monotonic()
        try:
            with self.lock:
                recollection=preferences.recall(self.settings,text,self.home,self.memory)
                step=None if recollection else core.deterministic(text,self.settings,self.save)
            result=("memory",recollection) if recollection else ("core",step[1]) if step else None
            if not result and mode in ("local","hybrid"):
                if core.candidate(text):
                    plan=core.plan(self.local,text,self.cancel)
                    if self.cancel.is_set():return dict(error="Остановлено")
                    if plan:return dict(skill=plan)
                    return dict(error="Не смогла проверить действие. Уточни, что открыть или найти.")
                try:context=core.context(preferences.instructions(self.settings,True,self.memory,text),[r for r in turns if not r.get("memoryHidden")],text)
                except ValueError as exc:return dict(error=str(exc))
                try:
                    if self.stream:self.local.on_delta=lambda s:self.stream(a["i"],dict(delta=s))
                    answer=self.local.reply(context,self.cancel)
                    result=(None,answer)
                except Exception:
                    if mode=="local":return dict(error="Локальная модель не ответила. Проверь «Модели ИИ». В облако ничего не отправлено.")
                    if self.stream:self.stream(a["i"],dict(delta="",restart=True))
                finally:self.local.on_delta=None
            if not result and mode in ("cloud","hybrid") and not self.cancel.is_set() and self.order():
                public=[r for r in turns if not r.get("private",False) and not r.get("memoryHidden")]
                prompt=preferences.instructions(self.settings,False,text=text)+"\nОтветь на последний вопрос.\n"+json.dumps(
                    [[r["role"],r["text"][:1000]] for r in public[-6:]]+[["user",text]],ensure_ascii=False)
                result=self.s.answer(prompt,"client",lambda x:None,self.cancel.is_set,accept=lambda answer:bool(answer.strip()))
            if self.cancel.is_set():return dict(error="Остановлено")
            if result:label,answer=("Память · локально" if result[0]=="memory" else "Astra Core" if result[0]=="core" else LABELS[result[0]] if result[0] else self.local.name+" · локально"),result[1]
            else:return dict(error="Нет доступной текстовой модели. Проверь квоты или подключи текстовый ключ.")
            if self.cancel.is_set():return dict(error="Остановлено")
            with self.lock:
                private=result[0] in (None,"memory","core")
                today=datetime.date.today().isoformat()
                hidden=not self.settings.get('remember',True)
                turns=[*turns,dict(role="user",text=text,private=private,date=today,memoryHidden=hidden),dict(role="assistant",text=answer,model=label,private=private,date=today,memoryHidden=hidden,ms=round(1000*(time.monotonic()-t)))][-120:]
                row=dict(row,messages=turns)
                before=self.settings
                notes=preferences.observe(before,text,private)
                retired=[old["text"].casefold() for old in before.get("preferences",[]) if not any(n["id"]==old["id"] for n in notes)]
                updated=[row]+[r for r in sessions if r["id"]!=sid][:59]
                if retired:
                    # Corrected facts must not reappear via old dialogue context.
                    for i,session in enumerate(updated):
                        messages=[]
                        for k,msg in enumerate(session["messages"]):
                            # Keep the new completed turn available; hide old assertions.
                            current=i==0 and k>=len(session["messages"])-2
                            hide=not current and (msg["role"]=="assistant" or any(old in msg["text"].casefold() for old in retired))
                            messages.append(dict(msg,memoryHidden=True) if hide else msg)
                        updated[i]=dict(session,messages=messages)
                    row=updated[0]
                self.settings=dict(before,sessions=updated,preferences=notes)
                try:self.save()
                except Exception:
                    self.settings=before
                    raise
                warning=""
                try:
                    self.memory.observe(text,answer,private,enabled=self.settings.get("remember",True),sid=sid,items=self.settings.get("preferences",[]))
                    if step and step[0]=="reminders" and answer.startswith("Напомню"):self.memory.event(step[0],answer)
                except (ValueError,OSError,RuntimeError,sqlite3.Error):
                    warning="Диалог сохранён; индекс памяти не обновился. Проверь профиль."
                return dict(session=row,warning=warning)
        finally:self.active=None
    def handle(self,a):
        op=a["op"]
        if op=="init":return self.describe()
        if op=="models":return dict(models=self.local.list(),progress=self.local.progress)
        if op=="mode":return self.set_mode(a.get("mode"))
        if op in ("download","connect-model"):
            with self.lock:
                if self.active is not None:return dict(error="Дождись завершения ответа.")
                d=None
                if op=="connect-model":
                    d=self.settings.get("localTarget") if a.get("id")=="saved" else self.local.options.get(a.get("id"))
                    if not d:return dict(error="Повтори поиск моделей.")
                self.local.start(d,self.connected)
                return dict(progress=self.local.progress)
        if op=="pause-download":
            self.local.paused.set()
            return dict(progress=self.local.progress)
        if op=="local-status":
            if self.local.progress["state"]=="ready" and self.unlocked:return dict(self.describe(),sessions=self.settings["sessions"])
            return dict(progress=self.local.progress)
        if op=="test":return self.test(a["provider"],a.get("key","").strip(),a.get("account","").strip())
        if op=="enter":return self.enter(a["order"])
        if op=="remove":
            p=a["provider"]
            if p not in REGISTRY or p in self.testing:raise ValueError()
            self.s.update(p,None)
            self.valid.discard(p);self.pending.pop(p,None);self.results.pop(p,None)
            if not self.valid and self.mode=="cloud":self.unlocked=False;self.listener.control("off")
            if not self.valid and self.mode=="hybrid":self.set_mode("local")
            return self.describe()
        if not self.unlocked and not (op=="opera-match" and a.get("mode")=="stop"):
            return dict(error="Сначала подключи модель.")
        if op=="reminders-due":
            with self.lock:return core.due(self.settings,self.save)
        if op=="skill-result":return dict(error="В Linux результаты действий принимает только нативный хост.")
        if op=="memory":
            with self.lock:
                if self.active is not None:return dict(error="Дождись завершения ответа.")
                new=dict(self.settings)
                try:
                    if preferences.edit(new,a):
                        before=self.settings
                        self.settings=new
                        try:self.save()
                        except Exception:
                            self.settings=before
                            raise
                        self.memory.edit(a)
                        if self.memory.enabled:self.memory.sync_profile(self.settings.get("preferences",[]))
                    return preferences.view(self.settings,self.memory)
                except ValueError:return dict(error="Проверь длину полей, формат фото и отсутствие секретных данных.")
        if op=="listen":return self.listener.control(a.get("mode","poll"),bool(a.get("muted")))
        if op=="stop":
            self.cancel.set()
            return dict(ok=True)
        if op=="chat":
            if self.local.worker and self.local.worker.is_alive():return dict(error="Модель ещё запускается.")
            return self.chat(a)
        if op=="quotas":
            if "daily" in a:self.s.ledger.set_daily(a["daily"])
            return self.describe()
        return dict(error="Модуль недоступен")
