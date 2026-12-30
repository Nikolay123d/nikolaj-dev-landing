"""Diagnostic-only exact installed Listener. Synthetic RHVoice via isolated PulseAudio; no real microphone.
Run original 15-case sequential fixture (unchanged input & 7s bound) and measured-ready variant
to distinguish transport/decoder timing from recognizer rejection. Never alter stop grammar."""
import array,hashlib,json,math,os,statistics,subprocess,sys,tempfile,threading,time,wave
from pathlib import Path
sys.path.insert(0,"/usr/lib/astra-os")
import listener
from listener import Listener,global_stop_result
CASES=[('стоп',False,True),('астра стоп',True,True),('открой браузер',False,False),('не стоп',False,False),('стоп',True,False)]
original_frames=listener.frames
def sources():
 return subprocess.check_output(['pactl','list','source-outputs','short'],text=True).splitlines()
def decode(l,pcm,addressed):
 rec=l.lib.vosk_recognizer_new(l.model,16000)
 rows=[]
 try:
  l.lib.vosk_recognizer_set_max_alternatives(rec,4)
  for off in range(0,len(pcm),3200):
   block=pcm[off:off+3200]
   if l.lib.vosk_recognizer_accept_waveform(rec,block,len(block))>0:
    r=json.loads(l.lib.vosk_recognizer_result(rec));rows.append(r)
 finally:l.lib.vosk_recognizer_free(rec)
 return {'results':rows,'accepted':any(global_stop_result(x,addressed) for x in rows)}
def check_ready(l,trace,previous,seconds=.5):
 deadline=time.monotonic()+3
 while time.monotonic()<deadline:
  q=l.control('poll',True,global_stop_only=True,stop_addressed=l.stop_addressed)
  if q.get('phrase'):raise RuntimeError('Unexpected queued stop during quiet boundary')
  with trace['lock']:
   rows=[(t,n,p) for t,n,p in trace['frames'] if t>previous]
  samples=0;last=0.
  for t,n,p in reversed(rows):
   if p>20:break
   samples+=n//2;last=t
  if samples>=int(16000*seconds) and len(rows)>1 and time.monotonic()-rows[-1][0]<.35:
   return {'since':previous,'quiet_samples':samples,'latest_age_ms':round((time.monotonic()-rows[-1][0])*1000)}
  time.sleep(.025)
 raise RuntimeError('No verified fresh quiet PCM before next fixture')
def run_variant(label,ready):
 rows=[]
 with tempfile.TemporaryDirectory() as temp:
  d=Path(temp)
  for voice in ['Aleksandr','Elena','Irina']:
   l=Listener(); trace={'lock':threading.Lock(),'frames':[],'blocks':[],'raw':[],'resets':[]}
   def traced_frames(stop):
    for data in original_frames(stop):
     vals=array.array('h');vals.frombytes(data[:len(data)//2*2]);peak=max((abs(x) for x in vals),default=0);now=time.monotonic()
     with trace['lock']:
      trace['frames'].append((now,len(data),peak));trace['blocks'].append((now,bytes(data)))
     yield data
   listener.frames=traced_frames
   try:
    # Must actually observe no prior test capture before creating new Listener.
    until=time.monotonic()+3
    while sources():
     if time.monotonic()>until:raise RuntimeError('Previous source-output still running')
     time.sleep(.05)
    l.load();original_result=l.lib.vosk_recognizer_result;original_reset=l.lib.vosk_recognizer_reset
    def traced_result(rec):
     b=original_result(rec)
     with trace['lock']:trace['raw'].append((time.monotonic(),json.loads(b),l.stop_addressed,l.pending,l.speech_fence.snapshot()))
     return b
    def traced_reset(rec):
     with trace['lock']:trace['resets'].append(time.monotonic())
     return original_reset(rec)
    l.lib.vosk_recognizer_result=traced_result;l.lib.vosk_recognizer_reset=traced_reset
    l.control('talk',True,global_stop_only=True)
    begun=time.monotonic();end=begun+10
    while not sources():
     l.control('poll',True,global_stop_only=True)
     if time.monotonic()>end:raise RuntimeError('No virtual capture stream')
     time.sleep(.15)
    time.sleep(.7);previous=begun
    references=[]
    for text,addressed,expected in CASES:
     l.control('poll',True,global_stop_only=True,stop_addressed=addressed)
     raw=d/'raw.wav';wav=d/'voice.wav';raw.unlink(missing_ok=True)
     subprocess.run(['RHVoice-test','-p',voice,'-o',str(raw)],input=text.encode('utf8'),check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
     subprocess.run(['sox',str(raw),'-r','16000','-c','1',str(wav),'pad','0.35','1.5'],check=True)
     with wave.open(str(wav),'rb') as w:pcm=w.readframes(w.getnframes())
     readiness=check_ready(l,trace,previous) if ready else None
     start=time.monotonic();player=subprocess.Popen(['paplay','--device=astra_test',str(wav)]);phrase=''
     while time.monotonic()-start<7:
      r=l.control('poll',True,global_stop_only=True,stop_addressed=addressed)
      if r.get('phrase'):phrase=r['phrase'];break
      time.sleep(.08)
     player.wait(timeout=15);done=time.monotonic();previous=done
     passed=(phrase=='астра стоп')==expected and (not phrase or phrase=='астра стоп')
     with trace['lock']:
      observed=[{'ms':round((t-start)*1000),'result':raw_result,'addressed':addr,'pending_before':pending,'tts':tts} for t,raw_result,addr,pending,tts in trace['raw'] if start<=t<=done]
      packets=[(t,n,p) for t,n,p in trace['frames'] if start<=t<=done]
      captured=b''.join(b for t,b in trace['blocks'] if start<=t<=done)
      resets=sum(start<=t<=done for t in trace['resets'])
     row=dict(voice=voice,text=text,addressed_only=addressed,expected_stop=expected,recognized=phrase,passed=passed,readiness=readiness,
       playback_ms=round((done-start)*1000),source_outputs=sources(),input_ms=len(pcm)//32,captured_ms=len(captured)//32,
       first_ms=round((packets[0][0]-start)*1000) if packets else None,
       last_ms=round((packets[-1][0]-start)*1000) if packets else None,
       frame_max_gap_ms=round(max((b[0]-a[0] for a,b in zip(packets,packets[1:])),default=0)*1000),nonzero_packets=sum(p>20 for t,n,p in packets),
       raw=observed,resets=resets,input_sha256=hashlib.sha256(pcm).hexdigest())
     rows.append(row);references.append((row,pcm,captured));print(label,row,flush=True);time.sleep(.45)
    # Mutating native decoder state offline could contaminate live capture. Stop and join first.
    l.control('off');l.process.join(3);assert not l.process.is_alive()
    l.lib.vosk_recognizer_result=original_result;l.lib.vosk_recognizer_reset=original_reset
    for row,pcm,captured in references:
     row['offline_reference']=decode(l,pcm,row['addressed_only'])
     row['offline_captured']=decode(l,captured+b'\x00'*48000,row['addressed_only'])
   finally:
    l.control('off');l.process.join(3) if l.process else None;listener.frames=original_frames
 return dict(variant=label,passed=sum(x['passed'] for x in rows),total=len(rows),tests=rows)
report={'scope':'exact rejected RC21 run4 synthetic-only diagnostic; original threshold and readiness variant; no production changes; no user mic; offline decoder traces are diagnostic only','variants':[]}
p=Path(os.environ['ASTRA_EVIDENCE'],'stop-diagnostic.json')
for label,ready in [('original',False),('verified-quiet-boundary',True)]:
 try:report['variants'].append(run_variant(label,ready))
 except Exception as e:report['variants'].append({'variant':label,'error':str(e)})
 p.write_text(json.dumps(report,ensure_ascii=False,indent=2))
# Diagnostic retains all evidence even on failure. Original fixture acceptance unchanged and measured-ready must also pass.
assert len(report['variants'])==2 and all(r.get('total')==15 and r.get('passed')==15 for r in report['variants']),report
