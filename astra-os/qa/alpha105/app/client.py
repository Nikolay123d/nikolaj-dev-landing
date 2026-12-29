"""Astra OS client. Private inherited pipes only. Never listen on a network port."""
import base64, json, os, re, secrets, sys, threading, time, sqlite3
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
import expert_api as api
import subprocess
from astra_memory import atomic
from astra_core import MemoryStore, build_context, explicit_command,missing_recall,validate_named_recall,direct_recall, SECRET, safe, SKILLS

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
        self.memory=MemoryStore(home)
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
        self.mode="local" if self.settings.get("last_mode")=="local" else "cloud"
        self.valid=set()
        self.unlocked=False
        self.pending={}
        self.cancel=threading.Event()
        self.progress=lambda mid,text:None
        self.active=None
        self.results={}
        self.testing=set()
        self.s.monitoring=True
        self.s.order=self.order
        self.s.client_order=self.order
    def local_state(self):
        try:
            import model_manager as mm
            return mm.describe()
        except (ImportError,OSError,ValueError):
            return dict(selected=None,available=[],runtime_ready=False,state="unavailable",error="Локальный модуль отсутствует",progress=0)
    def local_ready(self):
        try:
            import model_manager as mm
            return mm.ready()
        except (ImportError,OSError,ValueError):return False
    def enter_local(self):
        with self.lock:
            if not self.local_ready():return dict(error="Сначала установи и выбери локальную модель.")
            self.settings["last_mode"]="local"
            self.save()
            self.mode="local";self.unlocked=True
            return dict(self.describe(),sessions=self.settings["sessions"])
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
        return dict(providers=REGISTRY,order=self.settings["order"],states=states,entered=self.unlocked,
                    ready=bool(self.valid) or self.local_ready(),mode=self.mode,local_model=self.local_state(),quotas=q,modules={**{x:(ROOT/x).is_dir() for x in ["chess_lib","vision","local-ai","tools"]},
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
                if not self.valid and self.mode!="local":self.unlocked=False;self.listener.control("off")
                return dict(self.describe(),tested=p,status=status)
        finally:
            with self.lock:self.testing.discard(p)
    def enter(self,order):
        with self.lock:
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
            self.settings["last_mode"]="cloud"
            self.save()
            self.mode="cloud";self.unlocked=True
            return dict(self.describe(),sessions=self.settings["sessions"])
    def chat(self,a):
        text=a["text"].strip()
        if not 0<len(text)<=5000 or re.search(r"nvapi-|gsk_|sk-or-|AIza|(?:пароль|password|api.?key|токен)\s*[:=]",text,re.I):
            return dict(error="Проверь длину запроса и убери секретные данные.")
        with self.lock:
            if self.active is not None:return dict(error="Уже отвечаю")
            self.active=a["i"]
            self.cancel.clear()
            sessions=self.settings["sessions"]
            sid=a.get("sid") or secrets.token_hex(8)
            row=next((r for r in sessions if r["id"]==sid),None)
            new_session=row is None
            if new_session:
                row=dict(id=sid,title=text[:44],messages=[])
            turns=row["messages"]
        t=time.monotonic()
        try:
            answer=explicit_command(text,self.memory)
            if answer is None and self.mode=="local":answer=missing_recall(text,self.memory)
            if answer is not None:
                label="Astra Core · локально"
            elif self.mode=="local":
                if not self.local_ready():return dict(error="Локальная модель не готова. Облачный резерв выключен.")
                # Explicit local mode is isolated from cloud providers and their keys.
                from local_qwen import model
                try:system,prompt=build_context(self.memory,text,turns)
                except ValueError:return dict(error="Слишком длинный запрос для локальной модели. Раздели его на части.")
                with model.turn(a["i"]):
                    answer=model.generate(system,prompt,limit=180,partial=None if direct_recall(text) else lambda text: None if self.cancel.is_set() else self.progress(a["i"],text))
                answer=validate_named_recall(text,answer,self.memory)
                selected=self.local_state().get("selected")
                label=next((x.get("label",selected) for x in self.local_state().get("available",[]) if x.get("id")==selected),selected or "Qwen")
            else:
                prompt="Контекст текущей беседы, затем вопрос. Отвечай на последний вопрос.\n"+json.dumps(
                    [[r["role"],r["text"][:1000]] for r in [x for x in turns if x.get("scope","cloud")=="cloud"][-6:]]+[["user",text]],ensure_ascii=False)
                result=None
                if self.order():
                    result=self.s.answer(prompt,"client",lambda x:None,self.cancel.is_set)
                if self.cancel.is_set():return dict(error="Остановлено")
                if result:label,answer=LABELS[result[0]],result[1]
                else:return dict(error="Нет доступной текстовой модели. Проверь квоты или подключи текстовый ключ.")
            if self.cancel.is_set():return dict(error="Остановлено")
            with self.lock:
                if self.cancel.is_set():return dict(error="Остановлено")
                # Do not publish empty sessions on failed or cancelled requests.
                old_turns=list(turns)
                old_sessions=list(sessions)
                old_total=row.get("completed_messages")
                row["completed_messages"]=(old_total if type(old_total) is int else len(turns))+2
                turns.extend([dict(role="user",text=text,scope=self.mode),dict(role="assistant",text=answer,scope=self.mode,model=label,ms=round(1000*(time.monotonic()-t)))])
                del turns[:-120]
                if new_session:
                    sessions.insert(0,row)
                    del sessions[60:]
                try:self.save()
                except Exception:
                    turns[:]=old_turns
                    sessions[:]=old_sessions
                    if old_total is None:row.pop("completed_messages",None)
                    else:row["completed_messages"]=old_total
                    raise
                # Memory is independent of model answers; never record assistant guesses.
                # A failed memory extraction cannot turn a successfully saved chat into an error.
                try:
                    self.memory.remember_turn(text);self.memory.update_summary(turns,row["completed_messages"])
                except (OSError,ValueError,RuntimeError,sqlite3.Error):pass
                return dict(session=row)
        finally:
            with self.lock:self.active=None
    def handle(self,a):
        op=a["op"]
        if op=="init":return self.describe()
        if op=="local-status":return self.local_state()
        if op in ("local-install","local-select"):
            import model_manager as mm
            if a.get("model_id") not in {"qwen3-1.7b","qwen3-4b"}:raise ValueError("model")
            if self.active is not None:return dict(error="Дождись завершения ответа.")
            result=mm.install(a["model_id"]) if op=="local-install" else mm.select(a["model_id"])
            return result if isinstance(result,dict) else self.local_state()
        if op=="enter-local":return self.enter_local()
        if op=="memory":
            if not self.unlocked:return dict(error="Сначала войди в профиль")
            action=a.get("action","list")
            if action=="enabled":self.memory.set_enabled(a["enabled"])
            elif action=="timezone":self.memory.set_timezone(a["timezone"])
            elif action=="persona":self.memory.set_persona(a["persona"])
            elif action=="reset-persona":self.memory.reset_persona()
            elif action=="delete":
                if not self.memory.delete(a["id"]):return dict(error="Запись не найдена")
            elif action=="edit":
                if not self.memory.edit(a["id"],a["text"]):return dict(error="Не удалось изменить запись")
            elif action=="clear":
                if a.get("confirm") is not True:raise ValueError("confirm")
                self.memory.clear()
            elif action!="list":raise ValueError("memory action")
            return dict(self.memory.status(),records=self.memory.list(offset=a.get("offset",0)),skills=SKILLS)
        if op=="test":return self.test(a["provider"],a.get("key","").strip(),a.get("account","").strip())
        if op=="enter":return self.enter(a["order"])
        if op=="remove":
            p=a["provider"]
            if p not in REGISTRY or p in self.testing:raise ValueError()
            self.s.update(p,None)
            self.valid.discard(p);self.pending.pop(p,None);self.results.pop(p,None)
            if not self.valid and self.mode!="local":self.unlocked=False;self.listener.control("off")
            return self.describe()
        if (not self.unlocked or (self.mode=="cloud" and not self.valid)) and not (op=="opera-match" and a.get("mode")=="stop"):
            return dict(error="Сначала проверь ключ.")
        if op=="reminders":
            action=a.get("action","list")
            if action=="due":return dict(records=self.memory.due())
            if action=="ack":return dict(ok=self.memory.acknowledge(a["id"]))
            if action=="delete":return dict(ok=self.memory.delete_reminder(a["id"]))
            if action=="list":return dict(records=self.memory.list_reminders())
            raise ValueError("reminders action")
        if op=="listen":return self.listener.control(a.get("mode","poll"),bool(a.get("muted")))
        if op=="stop":
            self.cancel.set()
            if self.mode=="local" and self.active is not None:
                from local_qwen import model
                model.cancel(self.active)
            return dict(ok=True)
        if op=="chat":return self.chat(a)
        if op=="quotas":
            if "daily" in a:self.s.ledger.set_daily(a["daily"])
            return self.describe()
        return dict(error="Модуль недоступен")
