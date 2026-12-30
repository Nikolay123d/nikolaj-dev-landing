"""Native WebKit speech panel geometry; mock package progress only, no network/physical mic."""
import json,os,sys,time,traceback,threading
from pathlib import Path
assert os.environ.get("XDG_DATA_HOME") and os.environ.get("ASTRA_EVIDENCE")
root=Path(os.environ.get("ASTRA_APP_ROOT","/usr/lib/astra-os"))
evidence=Path(os.environ["ASTRA_EVIDENCE"]);evidence.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(root))
import gi
gi.require_version("Gtk","3.0");gi.require_version("WebKit2","4.1")
from gi.repository import Gtk,Gdk,GLib
host={"__name__":"__main__","__file__":str(root/"desktop.py")}
context=GLib.MainContext.default();checks=[];success=False
def spin(seconds):
 end=time.monotonic()+seconds
 while time.monotonic()<end:context.iteration(False);time.sleep(.005)
def wait(cond,timeout=25):
 end=time.monotonic()+timeout
 while time.monotonic()<end:
  if cond():return
  spin(.025)
 raise AssertionError("Startup visual stage timeout")
def js(expr):
 result=[]
 def got(view,task,*_):
  try:result.append(json.loads(view.evaluate_javascript_finish(task).to_string()))
  except Exception as e:result.append(e)
 host["view"].evaluate_javascript("JSON.stringify("+expr+")",-1,None,None,None,got,None)
 wait(lambda:result,10)
 if isinstance(result[0],Exception):raise result[0]
 return result[0]
def verify(label,ok,**fields):
 if "geometry" in fields:
  # Diagnostic-only: collect every measured viewport/phase before final failure.
  checks.append({"check":label,"status":"PASS" if ok else "FAIL",**fields})
  print("GEOMETRY",label,json.dumps(fields["geometry"],ensure_ascii=False),flush=True)
  return
 assert ok,label
 checks.append({"check":label,"status":"PASS",**fields});print("PASS",label,flush=True)
def capture(name):
 win=host["win"].get_window()
 pix=Gdk.pixbuf_get_from_window(win,0,0,win.get_width(),win.get_height());assert pix
 pix.savev(str(evidence/(name+".png")),"png",[],[])
 return pix


# Native DOM layout check uses actual rendered text rectangles, not CSS string
# inspection. Content below the viewport may scroll; no horizontal clipping.
GEOMETRY=r"""(()=>{
 const d=document.getElementById('modal'),p=document.getElementById('speechPanel'),problems=[];
 const contained=(a,b)=>a.left>=b.left-1&&a.right<=b.right+1&&a.top>=b.top-1&&a.bottom<=b.bottom+1;
 const rect=x=>x.getBoundingClientRect();
 const btns=[...p.querySelectorAll('button'),document.getElementById('closemodal')];
 for(const b of btns){
   const rb=rect(b),range=document.createRange();range.selectNodeContents(b);
   for(const t of range.getClientRects())if(!contained(t,rb))problems.push(b.id+': text exceeds button');
   if(b.scrollWidth>b.clientWidth+1)problems.push(b.id+': horizontal overflow');
   if(b.id!=='closemodal'&&!contained(rb,rect(b.parentElement)))problems.push(b.id+': outside own group');
 }
 const title=rect(document.getElementById('modalTitle')),close=rect(document.getElementById('closemodal'));
 if(title.right>close.left+1&&title.bottom>close.top&&title.top<close.bottom)problems.push('header overlap');
 for(const e of [d,p,...p.querySelectorAll('.speechActions')])
  if(e.scrollWidth>e.clientWidth+1)problems.push((e.id||e.className)+': scroll overflow');
 const r=rect(d);
 if(r.left<0||r.right>innerWidth+1||r.top<0||r.bottom>innerHeight+1)problems.push('dialog outside viewport');
 const details=e=>({id:e.id||e.className,rect:rect(e).toJSON(),scrollWidth:e.scrollWidth,clientWidth:e.clientWidth,scrollHeight:e.scrollHeight,clientHeight:e.clientHeight,style:{display:getComputedStyle(e).display,boxSizing:getComputedStyle(e).boxSizing,whiteSpace:getComputedStyle(e).whiteSpace,overflowX:getComputedStyle(e).overflowX,padding:getComputedStyle(e).padding,margin:getComputedStyle(e).margin,lineHeight:getComputedStyle(e).lineHeight}});
 return {problems,viewport:[innerWidth,innerHeight],dialog:details(d),panel:details(p),title:details(document.getElementById('modalTitle')),close:details(document.getElementById('closemodal')),groups:[...p.querySelectorAll('.speechActions')].map(details),
  buttons:btns.map(b=>{const range=document.createRange();range.selectNodeContents(b);return {...details(b),text:b.textContent,parent:details(b.parentElement),textRects:[...range.getClientRects()].map(t=>t.toJSON())}})};
})()"""
def run():
 global success
 release=threading.Event()
 try:
  app=host["client"];win=host["win"]
  wait(lambda:js("!!window.AstraSpeech&&!!window.AstraTour&&!document.getElementById('downloadLocal').disabled"),50)
  # Explicitly enter existing command-only mode; bypass only the synthetic
  # fixture dialogs, never any production permission or native guard.
  js("(window.confirm=()=>true,window.AstraTour.status().state!=='idle'&&document.getElementById('tourSkip').click(),document.getElementById('commandsOnly').click(),true)")
  wait(lambda:app.unlocked and app.mode=="commands" and js("active&&document.getElementById('gate').hidden"))
  original_status=app.speech_pack.inspect_existing
  state={"engine":"vosk","installed":False,"state":"idle","done":0,"total":260600000,"error":"","supported":True}
  actions=[]
  def inspect():
   assert release.wait(25)
   return dict(state)
  def install(consent):
   assert consent is True
   actions.append("install")
   state.update(state="downloading",done=130300000)
   return dict(state)
  def cancel():
   actions.append("cancel")
   state.update(state="idle",done=0)
   return dict(state)
  # Progress only is controlled for deterministic screenshot acceptance.
  # Selection/calibration are untouched: no mic is started.
  app.speech_pack.inspect_existing=inspect
  app.speech_pack.install=install
  app.speech_pack.cancel_install=cancel
  for w,h in ((1280,800),(800,650),(390,640)):
   win.resize(w,h)
   wait(lambda:abs(js("innerWidth")-w)<=5 and abs(js("innerHeight")-h)<=5,20)
   release.clear()
   js("(document.getElementById('speechRecognition').click(),true)")
   wait(lambda:js("document.getElementById('modal').open&&!!document.getElementById('speechProgress')"))
   # The very first loading drawing is visible and honest, never 0% as a
   # measurement until the synthetic native backend confirms real bytes.
   g=js(GEOMETRY);capture(f"speech-{w}-loading-before-assert")
   verify(f"{w}x{h} loading text/bounds and no overflow",not g["problems"],geometry=g)
   verify("initial indeterminate progress, no action and accessible controls",js("""!document.getElementById('speechProgress').hidden&&!document.getElementById('speechProgress').hasAttribute('value')&&document.querySelector('.speechActions').getAttribute('aria-busy')==='true'&&document.getElementById('speechInstall').disabled&&document.getElementById('speechCalStart').disabled""") and not app.mic_consent and app.speech_pack.transfer is None)
   capture(f"speech-{w}-loading")
   release.set()
   wait(lambda:js("!document.getElementById('speechInstall').disabled&&document.getElementById('speechProgress').hidden"))
   g=js(GEOMETRY);capture(f"speech-{w}-ready-before-assert");verify(f"{w}x{h} ready text/bounds and no overflow",not g["problems"],geometry=g)
   verify("still discloses experimental 13/16 disclaimer",js("document.getElementById('speechPanel').textContent.includes('13 из 16')"))
   js("(document.getElementById('speechThresholdSave').scrollIntoView({block:'end'}),true)");spin(.15)
   verify("bottom threshold action reachable by scroll",js("(()=>{const b=document.getElementById('speechThresholdSave').getBoundingClientRect(),d=document.getElementById('modal').getBoundingClientRect();return b.top>=d.top&&b.bottom<=d.bottom+1&&b.right<=d.right+1})()"))
   # Consent is the fixture's explicit click; install and cancel are mock
   # progress callbacks only, with no actual model download.
   js("(document.getElementById('speechInstall').scrollIntoView({block:'center'}),document.getElementById('speechInstall').click(),true)")
   wait(lambda:js("document.getElementById('speechPackStatus').textContent.includes('50 %')"))
   g=js(GEOMETRY);capture(f"speech-{w}-download-before-assert");verify(f"{w}x{h} download text/bounds and no overflow",not g["problems"],geometry=g)
   verify("confirmed byte progress and cancel retained",js("(()=>{const p=document.getElementById('speechProgress');return !p.hidden&&p.value/p.max===0.5&&p.getAttribute('aria-label')==='Загрузка GigaAM'&&!document.getElementById('speechCancel').disabled})()"))
   capture(f"speech-{w}-download")
   js("(document.getElementById('speechCancel').click(),true)")
   wait(lambda:js("document.getElementById('speechProgress').hidden"))
   js("(document.getElementById('closemodal').click(),true)")
   wait(lambda:js("!document.getElementById('modal').open&&!document.getElementById('modal').classList.contains('speechDialog')"))
   spin(.25)
  verify("three explicit install/cancel fixture pairs and no capture",actions==["install","cancel"]*3 and not app.mic_consent and app.listener.mode=="off" and app.speech_pack.transfer is None)
  success=all(x["status"]=="PASS" for x in checks)
 except Exception:traceback.print_exc()
 finally:
  release.set()
  (evidence/"rc21-speech-layout.json").write_text(json.dumps({"scope":"Installed native GTK/WebKit, actual rendered bounds at 1280x800/800x650/390x640; synthetic pack progress, no network or physical microphone.","checks":checks,"complete":success},ensure_ascii=False,indent=2))
original=Gtk.main;Gtk.main=run
try:exec(compile((root/"desktop.py").read_bytes(),host["__file__"],"exec"),host)
finally:Gtk.main=original
assert success,"RC21 speech layout gate failed"
