"""Local wake + one utterance at a time. Never persist audio. No hooks or startup."""
import ctypes as c
import json, os, re, threading, time, subprocess, select
from pathlib import Path
from voice_intent import choice
ROOT=Path(__file__).resolve().parent
WAKE=re.compile(r"^(?:(?:ну|эй|да|а) )?привет (?:астра|astra|астро|остра|а стра|ас тра|астры)(?: |$)",re.I)
PATROL=re.compile(r"^(?:астра )?(?:перейди |переходи |вернись |возвращайся |включи )?(?:в |на )?(?:режим )?(?:охот[аыу]|патрулировани[ея]|патруль|дежурство)$")
def tutorial_stop_phrase(text):
    # No fuzzy ASR upgrades, negated or compound commands accepted here.
    if not isinstance(text,str):return False
    p=" ".join(text.lower().replace("ё","е").split()).strip(" .!?,")
    p=re.sub(r",\s*"," ",p)
    return bool(re.fullmatch(r"(?:астра )?(?:стоп|останови обучение)",p))

def global_stop_phrase(text,addressed=False):
    if not isinstance(text,str):return False
    p=" ".join(text.lower().replace("ё","е").split()).strip(" .!?,")
    p=re.sub(r",\s*"," ",p)
    prefix=r"астра " if addressed else r"(?:астра )?"
    return bool(re.fullmatch(prefix+r"(?:стоп|остановись|останови выполнение|выключи микрофон|отключи микрофон)",p))
def primary_phrase(result):
    if not isinstance(result,dict):return ""
    rows=result.get("alternatives",[])
    if isinstance(rows,list) and rows and isinstance(rows[0],dict):return rows[0].get("text","")
    return result.get("text","")

def global_stop_result(result,addressed=False):
    """Stop-only ASR name disambiguation; never a general command route."""
    primary=primary_phrase(result)
    if global_stop_phrase(primary,addressed):return True
    if not addressed or not isinstance(result,dict):return False
    rows=result.get("alternatives",[])
    # Vosk RU 0.22 sometimes ranks the two-word name confusion "астрон
    # стоп" above literal "астра стоп". Admit only that exact ranked pair
    # or the same pair with the observed split-name alternate in-between.
    # Raw Vosk scores are not probabilities; this small difference is a
    # secondary guard, not a confidence guarantee. No tool/action authority.
    def raw_text(row):
        return " ".join(str(row.get("text","")).lower().split()) if isinstance(row,dict) else ""
    if not isinstance(rows,list) or len(rows)<2 or raw_text(rows[0])!="астрон стоп":return False
    i=2 if len(rows)>=3 and raw_text(rows[1])=="а стран стоп" else 1
    if raw_text(rows[i])!="астра стоп":return False
    try:
        delta=float(rows[0]["confidence"])-float(rows[i]["confidence"])
    except (TypeError,ValueError,KeyError):return False
    return 0<=delta<=3.0

def decide(mode,text):
    text=" ".join(text.lower().replace("ё","е").split()).strip(" .!?,")
    text=re.sub(r",\s*"," ",text)
    # An unambiguous stop request is safe even while waiting for the wake phrase.
    if re.fullmatch(r"(?:астра )?(?:выключи|отключи|останови) микрофон",text):return "off",""
    wake=WAKE.match(text)
    if mode=="patrol" and not wake:return mode,""
    if wake:text=text[wake.end():].strip()
    if PATROL.fullmatch(text):return "patrol",""
    if re.fullmatch(r"(?:астра )?(?:выключи|отключи|останови) микрофон",text):return "off",""
    if text in ("э","э э","м","мы","ма","а","ну","мм",""):text=""
    return "talk",text

class Wave(c.Structure):
    _pack_=1
    _fields_=[("tag",c.c_ushort),("channels",c.c_ushort),("rate",c.c_uint),("bps",c.c_uint),("align",c.c_ushort),("bits",c.c_ushort),("extra",c.c_ushort)]
class Header(c.Structure):
    _fields_=[("data",c.c_void_p),("size",c.c_uint),("used",c.c_uint),("user",c.c_size_t),("flags",c.c_uint),("loops",c.c_uint),("next",c.c_void_p),("reserved",c.c_size_t)]
def frames(stop):
    if os.name!="nt":
        with subprocess.Popen(["parec","--raw","--format=s16le","--channels=1","--rate=16000","--latency-msec=90"],stdout=subprocess.PIPE,bufsize=0) as proc:
            try:
                while not stop.is_set():
                    if select.select([proc.stdout],[],[],.15)[0]:
                        data=proc.stdout.read(3200)
                        if not data:raise OSError()
                        yield data
            finally:proc.terminate()
        return
    lib=c.windll.winmm
    handle=c.c_void_p()
    def check(code):
        if code:raise OSError(code)
    fmt=Wave(1,1,16000,32000,2,16,0)
    check(lib.waveInOpen(c.byref(handle),-1,c.byref(fmt),0,0,0))
    buffers=[c.create_string_buffer(3200) for _ in range(10)]
    queue=[]
    try:
        for buf in buffers:
            h=Header(c.addressof(buf),len(buf))
            check(lib.waveInPrepareHeader(handle,c.byref(h),c.sizeof(h)))
            queue.append(h)
            check(lib.waveInAddBuffer(handle,c.byref(h),c.sizeof(h)))
        check(lib.waveInStart(handle))
        while not stop.is_set():
            h=queue[0]
            if not h.flags&1:
                stop.wait(.015)
                continue
            data=c.string_at(h.data,h.used)
            h.used=0
            check(lib.waveInAddBuffer(handle,c.byref(h),c.sizeof(h)))
            queue.append(queue.pop(0))
            yield data
    finally:
        lib.waveInReset(handle)
        for h in queue:lib.waveInUnprepareHeader(handle,c.byref(h),c.sizeof(h))
        lib.waveInClose(handle)

class Listener:
    def __init__(self):
        self.lock=threading.RLock()
        self.process=None
        self.mode="off"
        self.model=None
        self.message=""
        self.pending=""
        self.muted=False
        self.tour_stop_only=False
        self.global_stop_only=False
        self.stop_addressed=False
        self.explicit_stop=False
        self.stop=threading.Event()
    def load(self):
        if self.model:return
        folder=ROOT/"speech-libs"/"vosk"
        if os.name=="nt":
            with os.add_dll_directory(str(folder)):lib=c.CDLL(str(folder/"libvosk.dll"))
        else:lib=c.CDLL(str(folder/"libvosk.so"))
        ptr=c.c_void_p
        for n,r,a in [("model_new",ptr,[c.c_char_p]),("recognizer_new",ptr,[ptr,c.c_float]),
            ("recognizer_free",None,[ptr]),("recognizer_accept_waveform",c.c_int,[ptr,c.c_char_p,c.c_int]),
            ("recognizer_result",c.c_char_p,[ptr]),("recognizer_reset",None,[ptr]),("recognizer_set_max_alternatives",None,[ptr,c.c_int]),("set_log_level",None,[c.c_int])]:
            fn=getattr(lib,"vosk_"+n);fn.restype=r;fn.argtypes=a
        lib.vosk_set_log_level(-1)
        self.lib=lib
        self.model=lib.vosk_model_new(str(ROOT/"vosk-model-small-ru-0.22").encode())
        if not self.model:raise OSError()
    def listen(self,stop):
        rec=None
        try:
            self.load()
            rec=self.lib.vosk_recognizer_new(self.model,16000)
            if not rec:raise OSError()
            self.lib.vosk_recognizer_set_max_alternatives(rec,4)
            if stop.is_set():return
            with __import__("contextlib").closing(frames(stop)) as audio:
                for data in audio:
                    with self.lock:
                        if stop.is_set() or time.monotonic()-self.last>16:break
                        self.message=""
                        if self.pending or (not self.tour_stop_only and not self.global_stop_only and (self.muted or time.monotonic()<self.until)):
                            self.lib.vosk_recognizer_reset(rec)
                            continue
                        accepted=self.lib.vosk_recognizer_accept_waveform(rec,data,len(data))
                        if accepted<0:raise OSError()
                        if not accepted:continue
                        result=json.loads(self.lib.vosk_recognizer_result(rec))
                        if self.tour_stop_only:
                            if tutorial_stop_phrase(primary_phrase(result)):
                                self.pending="останови обучение"
                            # During a tour the microphone is only an explicit
                            # exit control, never a browser/model command route.
                            continue
                        if self.global_stop_only:
                            if global_stop_result(result,self.stop_addressed):
                                self.pending="астра стоп"
                            # While muted, never dispatch other recognized words.
                            continue
                        if global_stop_phrase(primary_phrase(result)) and not re.search(r"микрофон",primary_phrase(result),re.I):
                            self.pending="астра стоп"
                            continue
                        text=choice(result,self.mode)
                        self.mode,self.pending=decide(self.mode,text)
                        if self.mode=="off":self.explicit_stop=True;break
        except Exception:
            self.message="Не удалось запустить микрофон. Проверьте устройство ввода и разрешения."
        finally:
            if rec:self.lib.vosk_recognizer_free(rec)
            with self.lock:self.mode="off";self.pending="";self.tour_stop_only=False;self.global_stop_only=False
    def control(self,action,muted=False,tour_stop_only=False,global_stop_only=False,stop_addressed=False):
        with self.lock:
            self.last=time.monotonic()
            if self.muted and not muted:self.until=self.last+.5
            self.muted=muted
            self.tour_stop_only=bool(tour_stop_only and action!="off")
            self.global_stop_only=bool(global_stop_only and not self.tour_stop_only and action!="off")
            self.stop_addressed=bool(stop_addressed)
            if action=="off":
                self.stop.set();self.mode="off";self.pending="";self.message="";self.explicit_stop=False
            elif action in ("patrol","talk"):
                if self.stop.is_set() and self.process and self.process.is_alive():
                    return dict(mode="off",info="Микрофон отключается. Повторите через секунду.")
                self.mode=action;self.pending="";self.until=0;self.explicit_stop=False
                if not self.process or not self.process.is_alive():
                    self.message="Подключаю микрофон…"
                    self.stop=threading.Event()
                    self.process=threading.Thread(target=self.listen,args=(self.stop,),daemon=True)
                    self.process.start()
            phrase,self.pending=self.pending,""
            stopped,self.explicit_stop=self.explicit_stop,False
            return dict(mode=self.mode,phrase=phrase,info=self.message,stopped=stopped)
