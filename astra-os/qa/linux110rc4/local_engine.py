"""Local GGUF and loopback inference. No provider keys, shell, tools or arbitrary URLs."""
import atexit, hashlib, json, os, platform, secrets, socket, subprocess, sys, threading, time
from pathlib import Path
from urllib.request import build_opener, ProxyHandler, Request, HTTPRedirectHandler
from urllib.error import HTTPError
import weights

WIN=os.name=="nt"
BIN=Path(__file__).resolve().parent/"engine"/("llama-server.exe" if WIN else "llama-server")
PORTS={11434:"Ollama",1234:"LM Studio",8080:"llama.cpp",8000:"OpenAI compatible",1337:"Jan",4891:"GPT4All"}
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*a):return None

def request(port,path,body=None,key="",timeout=2):
    if path not in ("/v1/models","/v1/chat/completions"):raise ValueError()
    req=Request("http://127.0.0.1:"+str(int(port))+path,headers={"Content-Type":"application/json"})
    if key:req.add_header("Authorization","Bearer "+key)
    if body is not None:req.data=json.dumps(body).encode()
    with build_opener(ProxyHandler({}),NoRedirect()).open(req,timeout=timeout) as r:
        return json.loads(r.read(2**20))

def ram():
    if WIN:
        import ctypes
        m=(ctypes.c_ulonglong*8)()
        m[0]=64
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):return m[1]
    elif hasattr(os,"sysconf"):return os.sysconf("SC_PAGE_SIZE")*os.sysconf("SC_PHYS_PAGES")
    return 0
def available_ram():
    if WIN:return 0
    try:
        for line in Path('/proc/meminfo').read_text().splitlines():
            if line.startswith('MemAvailable:'):return int(line.split()[1])*1024
    except (OSError,ValueError,IndexError):pass
    return 0
def supported(size):
    return platform.machine().lower() in ("amd64","x86_64") and sys.maxsize>2**32 and ram()>=max(3700000000,size+1350000000)
def valid(p):
    try:
        if p.is_file() and p.stat().st_size>10000000 and not p.name.lower().startswith(("mmproj","projector")):
            with p.open("rb") as f:return f.read(8) in (b"GGUF\x03\0\0\0",b"GGUF\x02\0\0\0")
    except OSError:pass
    return False

class Local:
    def __init__(self,home):
        self.home=Path(home)
        self.folder=self.home/"models"
        self.proc=None
        self.name=""
        self.on_delta=None
        self.last_usage={}
        self.generations=0
        self.target={}
        self.lock=threading.RLock()
        self.stopping=threading.Event()
        self.paused=threading.Event()
        self.worker=None
        self.options={}
        self.added=[]
        partial=self.folder/(weights.FILE+".part")
        n=partial.stat().st_size if partial.is_file() else 0
        self.progress=dict(state="paused" if n else "idle",done=n,total=weights.SIZE,speed=0,eta=None,message="")
        atexit.register(self.close)
    def report(self,**changes):
        with self.lock:self.progress={**self.progress,**changes}
    def add_path(self,path):
        p=Path(path).expanduser()
        if not p.is_absolute() or str(p).startswith(("\\\\","//")):return False
        if p.is_dir() or p.suffix.lower()==".gguf":
            self.added=[p]+[x for x in self.added[:15] if x!=p]
            return True
        return False
    def list(self):
        found={}
        def add(d,name,size,ok,kind):
            uid=hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()[:20]
            found[uid]=(d,dict(id=uid,name=str(name)[:160],size=size,compatible=ok,kind=kind,
                status="Подключена" if d==self.target and self.name else ("Доступна" if ok else "Не подходит для этого ПК")))
        home=Path.home()
        places=[*self.added,self.folder,home/"local-ai/models",home/"models",home/".lmstudio/models",home/".cache/lm-studio/models",
                home/".cache/llama.cpp",home/".local/share/llama.cpp",home/".ollama/models/blobs",home/"llama.cpp/models"]
        if os.getenv("LOCALAPPDATA"):places.append(Path(os.environ["LOCALAPPDATA"])/"llama.cpp")
        for root in places:
            if root.is_file():paths=[root]
            else:
                paths=[]
                for folder,dirs,files in os.walk(root,followlinks=False):
                    if len(Path(folder).relative_to(root).parts)>=4:dirs.clear()
                    if len(paths)>=300:break
                    paths.extend(Path(folder)/x for x in files if x.lower().endswith(".gguf") or root.name=="blobs" and x.startswith("sha256-"))
            for p in paths[:300]:
                if not valid(p):continue
                size=p.stat().st_size
                add({"path":str(p.resolve())},p.stem,size,supported(size) and BIN.is_file(),"GGUF")
        for port,kind in PORTS.items():
            try:
                for row in request(port,"/v1/models",timeout=.4)["data"][:80]:
                    name=row["id"]
                    if not isinstance(name,str) or not name or len(name)>240 or "cloud" in name.lower():continue
                    add(dict(port=port,model=name),name,0,True,kind)
            except Exception:continue
        with self.lock:self.options={k:v[0] for k,v in found.items()}
        return [v[1] for v in found.values()]
    def stop_process(self):
        proc,self.proc=self.proc,None
        if proc and proc.poll() is None:
            proc.terminate()
            try:proc.wait(4)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
    def close(self):
        self.stopping.set()
        self.paused.set()
        with self.lock:self.stop_process()
    def start(self,target,callback):
        with self.lock:
            if self.worker and self.worker.is_alive():return
            self.paused.clear()
            self.report(state="starting",message="Проверяю модель и компьютер…")
            def launch():
                try:
                    d=target
                    if d is None:
                        if not supported(weights.SIZE):raise ValueError("Для Qwen нужен процессор x64 и минимум 4 ГБ памяти.")
                        file=weights.download(self.folder,self.paused,self.report)
                        if not file:return
                        d={"path":str(file.resolve())}
                    if self.stopping.is_set():return
                    self.report(state="starting",message="Запускаю локальную модель…")
                    self.connect(d,verified=target is None)
                    callback(d)
                    self.report(state="ready",message="Модель готова.")
                except Exception as e:
                    msg="Не удалось загрузить модель. Проверь подключение или выбери файл GGUF." if target is None and self.progress["state"]=="downloading" else "Не удалось запустить модель. Проверь формат, память и локальный сервис."
                    if isinstance(e,ValueError) and str(e).startswith(("Проверь","Нуж","Файл","Сервер","Недостаточно","SHA-256","Для Qwen","Выбери")):msg=str(e)[:150]
                    self.report(state="error",speed=0,eta=None,message=msg)
            self.worker=threading.Thread(target=launch,daemon=True)
            self.worker.start()
    def connect(self,d,verified=False):
        if not d:raise ValueError("Выбери доступную модель.")
        proc=None
        key=""
        if "path" in d:
            p=Path(d["path"])
            if not valid(p) or not supported(p.stat().st_size):raise ValueError("Проверь формат GGUF и объём памяти.")
            if p.resolve()==(self.folder/weights.FILE).resolve() and not verified and weights.digest(p)!=weights.SHA:
                raise ValueError("SHA-256 не совпадает. Запуск отменён.")
            if self.target==d and self.proc and self.proc.poll() is None:return
            with socket.socket() as sock:
                sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
            key=secrets.token_urlsafe(32)
            model=name=p.stem
            env={k:v for k,v in os.environ.items() if not k.startswith(("LLAMA_","GGML_"))}
            env["LLAMA_API_KEY"]=key
            if not WIN:env["LD_LIBRARY_PATH"]=str(BIN.parent)
            args=[str(BIN),"-m",str(p),"--host","127.0.0.1","--port",str(port),"--alias",name,
                  "-t",str(max(1,min(6,(os.cpu_count() or 2)//2))),"-c","4096","-np","1","-ngl","0",
                  "--no-agent","--no-webui","--offline","--no-warmup","--reasoning","off"]
            with self.lock:
                if self.stopping.is_set():raise RuntimeError()
                # One managed GGUF process at a time: do not load a large model
                # while the old weights/KV cache still consume memory. A failed
                # switch stays local and leaves the saved profile unchanged.
                self.stop_process()
                self.name="";self.target={}
                free=available_ram()
                if free and free<p.stat().st_size+1350000000:
                    raise ValueError("Недостаточно доступной ОЗУ. Закрой другие программы или выбери меньшую модель.")
                proc=subprocess.Popen(args,cwd=BIN.parent,stdin=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                              stdout=subprocess.DEVNULL,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0),env=env)
        else:
            model=name=d["model"]
            port=d["port"]
            if port not in PORTS or "cloud" in model.lower():raise ValueError("Выбери локальную модель.")
        try:
            end=time.monotonic()+(100 if proc else 2)
            while time.monotonic()<end and not self.stopping.is_set():
                if proc and proc.poll() is not None:raise RuntimeError("engine exited")
                try:
                    if any(r["id"]==model for r in request(port,"/v1/models",key=key,timeout=1)["data"]):break
                except (OSError,ValueError,KeyError):pass
                self.stopping.wait(.25)
            else:raise RuntimeError("startup")
            with self.lock:
                self.stop_process()
                self.target=d
                self.port,self.key,self.proc,self.name=port,key,proc,name
        except Exception:
            if proc and proc.poll() is None:
                proc.terminate()
                try:proc.wait(4)
                except subprocess.TimeoutExpired:proc.kill();proc.wait()
            raise
    def reply(self,messages,cancel,schema=None):
        if not self.name or (self.proc and self.proc.poll() is not None):raise RuntimeError()
        compact=messages[0]["content"].startswith("You are ") and "requested language and format" in messages[0]["content"]
        payload=dict(model=self.name,messages=messages,max_tokens=80 if compact else 384,temperature=0 if compact else .35,stream=True)
        if schema:
            payload.update(temperature=0,max_tokens=96,response_format={"type":"json_schema","json_schema":{"name":"skill","strict":True,"schema":schema}})
        if self.proc:
            payload.update(cache_prompt=True,stream_options={"include_usage":True})
        if self.proc:payload["chat_template_kwargs"]={"enable_thinking":False}
        req=Request(f"http://127.0.0.1:{self.port}/v1/chat/completions",data=json.dumps(payload).encode(),
                    headers={"Content-Type":"application/json"})
        if self.key:req.add_header("Authorization","Bearer "+self.key)
        out=[]
        start=time.monotonic()
        self.ttft=None
        self.generations+=1
        self.last_usage={}
        sent=0
        stamp=start
        with build_opener(ProxyHandler({}),NoRedirect()).open(req,timeout=70) as r:
            for line in r:
                if cancel.is_set():return ""
                if time.monotonic()-start>110:raise TimeoutError()
                if not line.startswith(b"data:"):continue
                line=line[5:].strip()
                if line==b"[DONE]":break
                data=json.loads(line)
                if data.get("usage"):self.last_usage=data["usage"]
                if data.get("choices"):
                    token=data["choices"][0]["delta"].get("content")
                    if token:
                        if not out:self.ttft=round((time.monotonic()-start)*1000)
                        out.append(token)
                        if self.on_delta and not schema and time.monotonic()-stamp>.065:
                            self.on_delta("".join(out[sent:]))
                            sent=len(out)
                            stamp=time.monotonic()
        if not out:raise RuntimeError()
        if self.on_delta and not schema and sent<len(out):self.on_delta("".join(out[sent:]))
        return "".join(out).strip()
