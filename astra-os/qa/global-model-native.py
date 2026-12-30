"""Installed real GTK/WebKit UI, actual 3D avatar, synthetic test-only local profile.
No real accounts, no external browser, no microphone, no model inference in this test.
Existing full native regression independently verifies actual local Qwen models.
"""
import json,os,sys,time,traceback,threading
from pathlib import Path
assert os.environ.get("XDG_DATA_HOME") and os.environ.get("ASTRA_EVIDENCE")
root=Path(os.environ.get("ASTRA_APP_ROOT","/usr/lib/astra-os"))
evidence=Path(os.environ["ASTRA_EVIDENCE"]);evidence.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(root))
import gi
gi.require_version("Gtk","3.0");gi.require_version("WebKit2","4.1")
from gi.repository import Gtk,Gdk,GLib
import preferences
host={"__name__":"__main__","__file__":str(root/"desktop.py")}
context=GLib.MainContext.default();checks=[];success=False;failure=""
def spin(seconds):
 end=time.monotonic()+seconds
 while time.monotonic()<end:context.iteration(False);time.sleep(.005)
def wait(cond,timeout=25):
 end=time.monotonic()+timeout
 while time.monotonic()<end:
  if cond():return
  spin(.03)
 raise AssertionError("Aurora P0 stage timeout")
def js(expr,view=None):
 result=[]
 def got(view,task,*_):
  try:result.append(json.loads(view.evaluate_javascript_finish(task).to_string()))
  except Exception as e:result.append(e)
 (view or host["view"]).evaluate_javascript("JSON.stringify("+expr+")",-1,None,None,None,got,None)
 wait(lambda:result,10)
 if isinstance(result[0],Exception):raise result[0]
 return result[0]
def verify(label,ok):
 assert ok,label
 checks.append({"check":label,"status":"PASS"});print("PASS",label,flush=True)
def capture(window,name):
 spin(1.5);drawable=window.get_window()
 pix=Gdk.pixbuf_get_from_window(drawable,0,0,drawable.get_width(),drawable.get_height());assert pix
 pix.savev(str(evidence/(name+".png")),"png",[],[])
def click(id):js("(document.getElementById("+json.dumps(id)+").click(),true)")
def run():
 global success,failure
 try:
  app=host["client"];win=host["win"]
  wait(lambda:js("!!document.querySelector('#downloadLocal')&&!document.querySelector('#downloadLocal').disabled"),50)
  if js("!!window.AstraTour&&!document.getElementById('astraTour').hidden"):
   click("tourSkip");wait(lambda:app.tour_status()=="declined")
  model=next(iter(Path(os.environ["ASTRA_MODELS"]).glob("*.gguf")),None)
  assert model is not None
  assert app.local.add_path(model)
  js('(window.confirm=()=>true,true)')
  click("browseModels")
  wait(lambda:js("document.querySelector('#modelList')?.textContent.includes("+json.dumps(model.stem)+")"))
  js("(()=>{const row=[...document.querySelectorAll('#modelList .modelRow')].find(e=>e.querySelector('strong')?.textContent==="+json.dumps(model.stem)+");if(!row)return false;row.querySelector('button').click();return true})()")
  wait(lambda:app.local.name==model.stem and app.unlocked and js("document.getElementById('gate').hidden&&!document.getElementById('modelDialog').open"),130)
  verify("actual selected pinned local model with no cloud credentials",app.mode=="local" and not app.valid)
  # The RC20 reveal() restores durable voice settings. Use the actual UI setting,
  # not a transient checkbox value set before model selection.
  js('(document.getElementById("voice").checked=false,document.getElementById("voice").dispatchEvent(new Event("change",{bubbles:true})),true)')
  wait(lambda:app.settings.get("voiceEnabled") is False and js('!document.getElementById("voice").checked&&!document.getElementById("voice").disabled&&config.voiceEnabled===false&&!talking&&!working') and (host["voice"] is None or host["voice"].poll() is not None),35)
  verify("actual persisted voice setting OFF by UI",app.describe()["voiceEnabled"] is False and app.read(app.path).get("voiceEnabled") is False)
  app.listener.listen=lambda stop:stop.wait()
  click("mic");wait(lambda:app.mic_consent and app.listener.mode=="talk")
  initial=app.listener.process
  def voice(text,word):
   # Wait for the real consent/quiet conditions which a normal ASR endpoint requires.
   wait(lambda:app.mic_consent and app.listener.mode=="talk" and not app.listener.muted and not app.listener.global_stop_only and not app.listener.tour_stop_only and not app.listener.calibrating and time.monotonic()>=app.listener.until and (host["voice"] is None or host["voice"].poll() is not None) and js('consent&&listening==="talk"&&!working&&!talking&&!voiceModalBlocked()&&!manualBrowser&&!connecting&&document.getElementById("gate").hidden'),35)
   before=app.local.generations;start=time.monotonic()
   with app.listener.lock:
    assert not app.listener.pending
    app.listener.pending=text
   try:
    wait(lambda:app.local.generations>before and js('!working&&[...document.querySelectorAll("#messages .assistant")].some(x=>x.textContent.toLowerCase().includes('+json.dumps(word.lower())+'))'),150)
   except Exception:
    snapshot={"generations_before":before,"generations_after":app.local.generations,"native_mode":app.listener.mode,"native_mic_consent":app.mic_consent,"native_muted":app.listener.muted,"native_pending":bool(app.listener.pending),"native_global_stop_only":app.listener.global_stop_only,"native_tour_stop_only":app.listener.tour_stop_only,"ui":js('({consent,listening,working,talking,voiceBlocked:voiceModalBlocked(),manualBrowser,connecting,gateHidden:document.getElementById("gate").hidden,voice:document.getElementById("voice").checked,workspaceMode})')}
    print("SYNTHETIC POST-ASR diagnostic",json.dumps(snapshot),flush=True)
    (evidence/"global-model-native-timeout.json").write_text(json.dumps(snapshot,indent=2))
    raise
   verify("real single local model inference for synthetic recognized phrase: "+word,app.local.generations==before+1 and app.mode=="local" and not app.valid and app.listener.process is initial)
   checks[-1].update(elapsed_ms=round((time.monotonic()-start)*1000),generations_before=before,generations_after=app.local.generations,model=model.stem)
  click("models");wait(lambda:js("workspaceMode==='models'&&document.getElementById('modelDialog').open"))
  voice("Ответь одним словом: Луна.","Луна")
  verify("ordinary generative reply while nonmodal model panel stays selected",js("workspaceMode==='models'"))
  click("closeModels");click("settingsNav");wait(lambda:js("workspaceMode==='appearance'&&!document.getElementById('appearancePane').hidden"))
  js('(document.getElementById("desktopOverlayAuto").checked=true,document.getElementById("desktopOverlayAuto").dispatchEvent(new Event("change",{bubbles:true})),true)')
  wait(lambda:app.settings.get("desktopOverlayAuto") is True)
  js('(document.getElementById("voice").checked=true,document.getElementById("voice").dispatchEvent(new Event("change")),true)')
  wait(lambda:app.settings.get("voiceEnabled") is True and js('document.getElementById("voice").checked&&!document.getElementById("voice").disabled&&config.voiceEnabled===true&&!talking&&!working'),35)
  verify("actual persisted voice setting ON by UI",app.describe()["voiceEnabled"] is True and app.read(app.path).get("voiceEnabled") is True)
  win.iconify()
  wait(lambda:bool(win.get_window().get_state()&Gdk.WindowState.ICONIFIED) and host.get("desktop_avatar") and host["desktop_avatar"].window.get_visible(),35)
  desk=host["desktop_avatar"];wait(lambda:desk.ready,60);wait(lambda:js("window.AstraOverlay?.visualReady===true&&window.AstraOverlay?.model==='AstraScout'",desk.view),60)
  voice("Ответь одним словом: Сапфир.","Сапфир")
  wait(lambda:host["voice"] is not None and host["voice"].poll() is not None and js('!talking'),30)
  verify("actual native eSpeak voiced generated response while GTK remains minimized",host["voice"].returncode==0 and bool(win.get_window().get_state()&Gdk.WindowState.ICONIFIED) and desk.window.get_visible())
  verify("same explicitly enabled listener and genuine standing hologram",app.listener.process is initial and app.mic_consent and js("window.AstraOverlay?.standing===true",desk.view))
  capture(desk.window,"global-model-overlay-"+model.stem)
  desk.close();wait(lambda:not desk.window.get_visible() and app.listener.mode=="off" and not app.mic_consent)
  verify("closing hologram releases actual native listener",js('listening==="off"&&!consent'))
  success=True
 except Exception:failure=traceback.format_exc();traceback.print_exc()
 finally:
  (evidence/"global-model-native.json").write_text(json.dumps({"scope":"Installed exact final package, actual pinned local model inference on nonmodal Models panel and while main GTK window minimized, actual independent GLB and eSpeak via virtual sink; synthetic post-ASR phrase, no physical mic/cloud/external browser","checks":checks,"complete":success,"error":failure},ensure_ascii=False,indent=2))
original=Gtk.main;Gtk.main=run
try:exec(compile((root/"desktop.py").read_bytes(),host["__file__"],"exec"),host)
finally:Gtk.main=original
assert success,"Global native local model gate failed"

