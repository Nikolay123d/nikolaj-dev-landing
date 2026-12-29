"""One local llama.cpp process for text and on-demand images. No tools exposed."""
import atexit
import capabilities
import model_manager
import json
import os
from pathlib import Path
import re
import secrets
import socket
import subprocess
import threading
from contextlib import contextmanager
import time
from urllib.request import build_opener, ProxyHandler, Request, HTTPRedirectHandler

HOME = Path(__file__).resolve().parent / "local-ai"
EXE = HOME / "llama.cpp" / "llama-server.exe"
MODEL = HOME / "models" / "Qwen3.5-2B-Q4_K_M.gguf"
PROJECTOR = Path(__file__).with_name("vision-q8.gguf")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class LocalModel:
    def __init__(self,compact=False):
        self.compact=compact
        self.lock = threading.RLock()
        self.process = None
        self.vision = False
        self.last = 0
        self.http = build_opener(ProxyHandler({}), NoRedirect())
        self.control=threading.Lock()
        self.context=threading.local()
        self.turns={}
        self.owner=None
        self.model_id=None

    @contextmanager
    def turn(self,mid):
        self.context.answer=None
        token=threading.Event()
        with self.control:
            self.turns[mid]=token
            self.context.token=token
        try:
            yield
        finally:
            with self.control:
                self.turns.pop(mid,None)
                self.context.token=None
                self.context.answer=None

    def _interrupt(self,token):
        if token is None:return
        token.set()
        if self.owner is token and self.process and self.process.poll() is None:
            try:self.process.terminate()
            except OSError:pass

    def cancel(self,mid):
        with self.control:self._interrupt(self.turns.get(mid))

    @contextmanager
    def generation(self,visual=False):
        # A socket timeout alone does not bound the lifetime of a streaming reply.
        token=getattr(self.context,"token",None) or threading.Event()
        def expire():
            with self.control:
                if self.owner is token:self._interrupt(token)
        with self.control:
            if token.is_set():raise ValueError("Отменено.")
            self.owner=token
        timer=None
        try:
            # Startup has its own readiness deadline. Keep cancellation active
            # while loading, but do not spend the answer budget loading weights.
            self.start(visual)
            if token.is_set():raise ValueError("Отменено.")
            timer=threading.Timer(180,expire)
            timer.daemon=True
            timer.start()
            yield
        finally:
            if timer:timer.cancel()
            with self.control:self.owner=None

    def close(self):
        with self.lock:
            proc, self.process = self.process, None
            if proc and proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(4)
                except subprocess.TimeoutExpired:
                    proc.kill()

    def expire(self):
        if self.process and time.monotonic() - self.last > 600 and self.lock.acquire(False):
            try:
                if time.monotonic() - self.last > 600:
                    self.close()
            finally:
                self.lock.release()

    def start(self,visual=False):
        self.last = time.monotonic()
        if visual or self.compact:
            raise ValueError("Локальные текстовые Qwen3 не поддерживают изображения.")
        selected=model_manager.describe().get("selected")
        if self.process and self.process.poll() is None and self.model_id==selected:return
        if self.process:self.close()
        exe,weights,self.model_id,_=model_manager.resolve()
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        self.base = f"http://127.0.0.1:{port}"
        self.key = secrets.token_urlsafe(32)
        env = {k:v for k,v in os.environ.items() if not k.startswith("LLAMA_")}
        env["LLAMA_API_KEY"] = self.key
        self.vision=False
        threads=max(1,min(6,(os.cpu_count() or 2)-1))
        self.process = subprocess.Popen(
            [str(exe), "--offline", "-m", str(weights), "--host","127.0.0.1","--port",str(port),
             "-t",str(threads),"-c","4096","-np","1","-b","256","-ub","128","-ngl","0",
             "--no-warmup","--no-webui","--no-slots","--no-webui-mcp-proxy","--reasoning","off"],
            cwd=exe.parent, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL)
        deadline = time.monotonic()+90
        while self.process.poll() is None and time.monotonic()<deadline:
            if self.owner and self.owner.is_set():break
            try:
                with self.http.open(Request(self.base+"/health",headers={"Authorization":"Bearer "+self.key}), timeout=1) as r:
                    if json.load(r).get("status")=="ok":
                        return
            except (OSError,ValueError):
                pass
            time.sleep(.15)
        status=self.process.poll()
        self.close()
        if self.compact:raise ValueError("SmolVLM не готова за 42 секунды." if status is None else "SmolVLM не загрузилась, код "+str(status))
        if self.owner and self.owner.is_set():raise ValueError("Отменено.")
        if status is None:raise ValueError("Запуск Qwen занял больше 90 секунд.")
        raise ValueError(f"Запуск Qwen остановился с кодом {status}. ")

    def warm(self):
        with self.lock:
            try:
                self.start()
            except (OSError,ValueError,subprocess.SubprocessError):
                self.close()

    def generate(self, system, question, history=(), limit=130, partial=None,schema=None,*,image=None):
        if image is None:
            system+=capabilities.prompt()
        elif not self.compact:
            # Observation only. Report app capabilities without offering tool calls.
            caps=capabilities.context.get() or capabilities.current()
            system+="\ncapabilities="+json.dumps([name for name,active in caps.items() if active],separators=(",",":"))
        if image is not None:
            if not image.startswith("data:image/jpeg;base64,") or len(image)>2000000:
                raise ValueError("Неверный формат локального кадра.")
            question=[{"type":"image_url","image_url":{"url":image}},{"type":"text","text":question}]
        with self.lock,self.generation(image is not None):
            payload = {"messages":[{"role":"system","content":system},*history,{"role":"user","content":question}],
                       "temperature":0.1,"max_tokens":limit,"stream":bool(partial),
                       "chat_template_kwargs":{"enable_thinking":False}}
            if self.compact:
                payload["messages"]=payload["messages"][1:]
                payload.pop("chat_template_kwargs")
                payload["temperature"]=0
            if schema:
                payload["response_format"]={"type":"json_object","schema":schema}
            req=Request(self.base+"/v1/chat/completions",json.dumps(payload).encode(),
                        {"Content-Type":"application/json","Authorization":"Bearer "+self.key})
            try:
                with self.http.open(req,timeout=180) as r:
                    if partial:
                        text,reason=read_sentences(r,partial)
                    else:
                        choice=json.load(r)["choices"][0]
                        text=choice["message"]["content"].strip()
                        reason=choice.get("finish_reason")
                if reason=="length":
                    text=re.sub(r"(?<=[.!?])[^.!?]*$", "", text) if re.search(r"[.!?]",text) else text+"…"
                if not text or "<think>" in text:
                    raise ValueError("Пустой ответ Qwen.")
                if not schema and image is None and not self.compact and getattr(self.context,"token",None):
                    self.context.answer=text
                return text
            except (OSError,KeyError,ValueError,IndexError,TypeError):
                self.close()
                raise ValueError("Qwen не ответила. Сократите вопрос или повторите попытку.") from None
            finally:
                self.last=time.monotonic()


def read_sentences(stream, publish):
    text=""
    reason=None
    boundary=0
    for raw in stream:
        if not raw.startswith(b"data:"):continue
        data=raw[5:].strip()
        if data==b"[DONE]":break
        row=json.loads(data)
        if "error" in row:raise ValueError("generation")
        if not row.get("choices"):continue
        item=row["choices"][0]
        reason=item.get("finish_reason") or reason
        text+=item.get("delta",{}).get("content") or ""
        if "<think>" in text or "NEED_SEARCH" in text:continue
        for match in re.finditer(r'(?<=[.!?])\s+(?=[А-ЯЁA-Z0-9])',text):
            if match.start()<=boundary:continue
            boundary=match.start()
            publish(text[:boundary].strip())
    return text.strip(),reason


model=LocalModel()
atexit.register(model.close)
