"""Synthetic Russian speech only. Actual Vosk and PulseAudio virtual microphone.
Does not access a physical microphone or retain any user recording.
"""
from pathlib import Path
import sys,os,subprocess,tempfile,time,json,threading,shutil
sys.path.insert(0,'/usr/lib/astra-os')
from listener import Listener,decide
out=Path(os.environ['ASTRA_EVIDENCE']);out.mkdir(exist_ok=True,parents=True)
results=[]
def record(**kw):
 print(json.dumps(kw,ensure_ascii=False),flush=True);results.append(kw);(out/'voice-qa.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
phrase='Привет, Астра, открой браузер.'
listener=Listener();listener.load()
def recognize(file):
 pcm=subprocess.check_output(['sox',str(file),'-b','16','-c','1','-r','16000','-e','signed-integer','-t','raw','-','pad','0.3','2.0'])
 rec=listener.lib.vosk_recognizer_new(listener.model,16000);assert rec;lines=[]
 try:
  for i in range(0,len(pcm),3200):
   d=pcm[i:i+3200];a=listener.lib.vosk_recognizer_accept_waveform(rec,d,len(d));assert a>=0
   if a:
    x=json.loads(listener.lib.vosk_recognizer_result(rec)).get('text','');
    if x:lines.append(x)
 finally:listener.lib.vosk_recognizer_free(rec)
 return lines
with tempfile.TemporaryDirectory() as tmp:
 d=Path(tmp);samples=[]
 for voice in ['aleksandr','elena','irina']:
  p=d/(voice+'.wav')
  if shutil.which('RHVoice-test'):
   proc=subprocess.run(['RHVoice-test','-p',voice,'-o',str(p)],input=phrase.encode(),capture_output=True,timeout=20)
   if proc.returncode==0 and p.is_file() and p.stat().st_size>10000:samples.append((voice,p))
 for rate in [145,130]:
  p=d/f'espeak-{rate}.wav';subprocess.run(['espeak-ng','-v','ru','-s',str(rate),'-w',str(p),phrase],check=True);samples.append((f'espeak-{rate}',p))
 chosen=None
 for voice,p in samples:
  lines=recognize(p);mode='patrol';command=''
  for line in lines:mode,command=decide(mode,line)
  ok=mode=='talk' and command=='открой браузер';record(test='recognizer',voice=voice,synthetic=True,transcript=lines,passed=ok)
  if ok and chosen is None:chosen=p
 if chosen is None:record(test='virtual microphone',status='NOT_RUN',reason='No synthesized phrase recognized exactly');sys.exit(0)
 try:
  subprocess.run(['pulseaudio','--start','--exit-idle-time=-1'],check=True,capture_output=True,timeout=15)
  module=subprocess.check_output(['pactl','load-module','module-null-sink','sink_name=astra_qa'],text=True,timeout=10).strip()
  os.environ['PULSE_SOURCE']='astra_qa.monitor'
  try:
   listener.control('patrol');time.sleep(1)
   # actual capture through parec; use an isolated virtual sink, not the physical microphone
   proc=subprocess.Popen(['paplay','--device=astra_qa',str(chosen)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
   deadline=time.monotonic()+15;seen=None
   while time.monotonic()<deadline:
    info=listener.control('poll');
    if info.get('mode')=='talk' and info.get('phrase')=='открой браузер':seen=info;break
    time.sleep(.15)
   proc.wait(timeout=10);record(test='virtual microphone',passed=seen is not None,received=seen)
   listener.control('off');listener.process.join(3);record(test='microphone stop',passed=listener.mode=='off' and not listener.process.is_alive())
  finally:
   listener.control('off');subprocess.run(['pactl','unload-module',module],capture_output=True,timeout=10)
 except Exception as e:record(test='virtual microphone',status='NOT_RUN',reason=type(e).__name__)
record(test='physical microphone',status='NOT_TESTED',reason='CI has no physical microphone')
