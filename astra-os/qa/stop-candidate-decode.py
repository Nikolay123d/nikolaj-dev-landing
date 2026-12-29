"""Synthetic diagnostic only: no user audio, actual pinned Vosk/RHVoice."""
import ctypes as c,json,os,subprocess,tempfile,wave,time,sys
from pathlib import Path
sys.path.insert(0,str(Path(os.environ["ASTRA_SOURCE"])/"app"))
from listener import Listener, primary_phrase, global_stop_phrase, global_stop_result
l=Listener();l.load()
lib=l.lib
lib.vosk_recognizer_new_grm.restype=c.c_void_p
lib.vosk_recognizer_new_grm.argtypes=[c.c_void_p,c.c_float,c.c_char_p]
lib.vosk_recognizer_final_result.restype=c.c_char_p
lib.vosk_recognizer_final_result.argtypes=[c.c_void_p]
lib.vosk_recognizer_partial_result.restype=c.c_char_p
lib.vosk_recognizer_partial_result.argtypes=[c.c_void_p]
phrases=["стоп","остановись","останови выполнение","выключи микрофон","отключи микрофон"]
grammar=json.dumps(phrases+["астра "+p for p in phrases]+["не стоп","астра не стоп","не остановись","[unk]"],ensure_ascii=False).encode()
def decode(raw,constrained,step):
 rec=lib.vosk_recognizer_new_grm(l.model,16000,grammar) if constrained else lib.vosk_recognizer_new(l.model,16000)
 if not rec:raise RuntimeError("decoder allocation")
 lib.vosk_recognizer_set_max_alternatives(rec,4)
 out=[];partial=""
 try:
  for i in range(0,len(raw),step):
   frame=raw[i:i+step]
   if lib.vosk_recognizer_accept_waveform(rec,frame,len(frame)):
    out.append(dict(ms=round(i/32),result=json.loads(lib.vosk_recognizer_result(rec))))
   elif i%(step*5)==0:
    partial=json.loads(lib.vosk_recognizer_partial_result(rec)).get("partial","")
  final=json.loads(lib.vosk_recognizer_final_result(rec))
  return dict(endpoints=out,partial=partial,final=final)
 finally:lib.vosk_recognizer_free(rec)
rows=[]
cases=[("стоп",False,True),("астра стоп",True,True),("открой браузер",False,False),("не стоп",False,False),("стоп",True,False),("астра не стоп",True,False),("астра стоп музыка",True,False),("не остановись",False,False),("астра открой браузер",True,False),("астрон стоп",True,False),("не останавливайся",False,False),("астра стоп слово",True,False),("астра сто",True,False),("привет астра открой браузер",True,False),("Ты можешь сказать стоп",True,False),("Скажи Астра стоп чтобы остановить",True,False),("",True,False)]
with tempfile.TemporaryDirectory() as work:
 for voice in ["Aleksandr","Elena","Irina"]:
  for text,addressed,expected in cases:
   p=Path(work)/"raw.wav";q=Path(work)/"voice.wav";p.unlink(missing_ok=True)
   if text:
    subprocess.run(["RHVoice-test","-p",voice,"-o",str(p)],input=text.encode(),check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    subprocess.run(["sox",str(p),"-r","16000","-c","1",str(q)],check=True,stdout=subprocess.DEVNULL)
    with wave.open(str(q)) as f:raw=f.readframes(f.getnframes())
   else:raw=b"\0"*32000*2
   for repeat,(lead,tail,step) in enumerate([(0.35,1.5,3200),(0.1,1.8,2880),(0.6,2.1,1600)]):
    data=b"\0"*round(lead*16000)*2+raw+b"\0"*round(tail*16000)*2
    for constrained in [False]:
     result=decode(data,constrained,step)
     dispatch=any(global_stop_phrase(primary_phrase(x["result"]),addressed) for x in result["endpoints"])
     candidate=any(global_stop_result(x["result"],addressed) for x in result["endpoints"])
     row=dict(candidate=candidate,candidate_passed=(candidate==expected),voice=voice,text=text,addressed=addressed,expected=expected,repeat=repeat,grammar=constrained,dispatch=dispatch,passed=(dispatch==expected),**result)
     rows.append(row)
     print({k:v for k,v in row.items() if k not in ["endpoints","final"]},[primary_phrase(x["result"]) for x in result["endpoints"]],primary_phrase(result["final"]),flush=True)
out=Path(os.environ["ASTRA_EVIDENCE"]);out.mkdir(parents=True,exist_ok=True)
(out/"stop-decode.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2))
for constrained in [False]:
 subset=[r for r in rows if r["grammar"]==constrained]
 print("grammar",constrained,"passed",sum(r["passed"] for r in subset),"/",len(subset))

print('candidate',sum(r['candidate_passed'] for r in rows),'/',len(rows))
assert all(r['candidate_passed'] for r in rows),[r for r in rows if not r['candidate_passed']]
