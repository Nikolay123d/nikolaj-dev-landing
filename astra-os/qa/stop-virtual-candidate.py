"""Real PulseAudio capture with pinned Vosk, synthetic RHVoice only."""
import os,sys,subprocess,time,tempfile,json,threading
from pathlib import Path
sys.path.insert(0,str(Path(os.environ["ASTRA_SOURCE"])/"app"))
from listener import Listener
voice=os.environ["VOICE_NAME"]
cases=[("стоп",False,True),("астра стоп",True,True),("открой браузер",False,False),("не стоп",False,False),("стоп",True,False),("астра не стоп",True,False),("астра стоп музыка",True,False),("не остановись",False,False),("астра открой браузер",True,False),("астрон стоп",True,False),("не останавливайся",False,False),("астра стоп слово",True,False),("астра сто",True,False),("привет астра открой браузер",True,False),("Ты можешь сказать стоп",True,False),("Скажи Астра стоп чтобы остановить",True,False),("",True,False)]
rows=[];results=[];l=Listener()
with tempfile.TemporaryDirectory() as temp:
 d=Path(temp)
 try:
  l.load()
  original=l.lib.vosk_recognizer_result
  def traced(rec):
   result=original(rec)
   if result:results.append(json.loads(result))
   return result
  l.lib.vosk_recognizer_result=traced
  l.control("talk",True,global_stop_only=True)
  end=time.monotonic()+10
  while not subprocess.check_output(["pactl","list","source-outputs","short"]).strip():
   l.control("poll",True,global_stop_only=True)
   if time.monotonic()>end:raise RuntimeError("no actual virtual capture")
   time.sleep(.15)
  time.sleep(.7)
  for repeat,(lead,tail) in enumerate([(0.35,1.5),(0.1,1.8),(0.6,2.1)]):
   for text,addressed,expected in cases:
    l.control("poll",True,global_stop_only=True,stop_addressed=addressed)
    raw=d/"raw.wav";wav=d/"voice.wav";raw.unlink(missing_ok=True)
    if text:
     subprocess.run(["RHVoice-test","-p",voice,"-o",str(raw)],input=text.encode(),check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
     subprocess.run(["sox",str(raw),"-r","16000","-c","1",str(wav),"pad",str(lead),str(tail)],check=True)
    else:subprocess.run(["sox","-n","-r","16000","-c","1",str(wav),"trim","0","4"],check=True)
    results.clear()
    start=time.monotonic();player=subprocess.Popen(["paplay","--device=astra_test",str(wav)])
    emitted=[]
    # Continue polling through the complete audio and 7s window; a duplicate
    # or late false stop must be visible, not hidden by early acceptance.
    while time.monotonic()-start<7:
     r=l.control("poll",True,global_stop_only=True,stop_addressed=addressed)
     if r.get("phrase"):emitted.append(r["phrase"])
     time.sleep(.08)
    player.wait(timeout=15)
    passed=(emitted==["астра стоп"]) if expected else not emitted
    row=dict(voice=voice,text=text,addressed=addressed,expected=expected,repeat=repeat,passed=passed,emitted=emitted,raw=list(results))
    rows.append(row);print(row,flush=True)
    time.sleep(.45)
 finally:
  l.control("off")
  if l.process:l.process.join(3)
  report=dict(scope="actual Vosk/PulseAudio on synthetic RHVoice; no physical mic",voice=voice,total=len(rows),passed=sum(x["passed"] for x in rows),rows=rows)
  Path(os.environ["ASTRA_EVIDENCE"]).mkdir(parents=True,exist_ok=True)
  Path(os.environ["ASTRA_EVIDENCE"],"stop-virtual-"+voice+".json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
assert len(rows)==51 and all(r["passed"] for r in rows),[r for r in rows if not r["passed"]]
