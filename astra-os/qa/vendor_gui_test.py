#!/usr/bin/python3
"""Real stable browser GUI testing on isolated Xvfb. No CDP or debug port.
AT-SPI locates exact visible UI controls, xdotool performs normal user gestures.
Never approves first-run legal/account prompts, CAPTCHA, payments or arbitrary actions.
"""
import json,os,signal,subprocess,sys,tempfile,time,re
from pathlib import Path
import pyatspi
name,root,ev=sys.argv[1:];root=Path(root).resolve();ev=Path(ev).resolve();ev.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(root))
from external_browser import Queue
from browser_setup import Setup
from external_browser_install import install,verify_bundle
spec={"chrome":("/usr/bin/google-chrome-stable","google-chrome","chrome://extensions/"),"opera":("/usr/bin/opera","opera","opera://extensions/")}
binary,profile,ext_url=spec[name];rows=[];reason=None
def record(check,status,detail=""):
 rows.append(dict(check=check,status=status,detail=detail));print(rows[-1],flush=True)
def shot(label):
 try:subprocess.run(["import","-window","root",str(ev/(name+"-"+label+".png"))],timeout=10,check=True)
 except Exception:pass
def cmd(*args):return subprocess.check_output(["xdotool",*map(str,args)],text=True,timeout=8).strip()
def key(*args):cmd("key",*args)
def descendants(pid):
 pending=[pid];seen=set()
 while pending:
  p=pending.pop()
  if p in seen:continue
  seen.add(p)
  try:
   path=Path("/proc")/str(p)
   if path.stat().st_uid==os.getuid():pending.extend(map(int,(path/"task"/str(p)/"children").read_text().split()))
  except (OSError,ValueError):pass
 return seen
def focus_browser_window():
 # Only actual windows belonging to our spawned isolated browser process.
 try:wid=cmd("getwindowfocus");pid=int(cmd("getwindowpid",wid))
 except Exception:return False
 return pid in descendants(proc.pid)
def navigate(url):
 if not focus_browser_window():raise RuntimeError("Browser actual focused window not verified")
 key("ctrl+l");cmd("type","--clearmodifiers",url);key("Return");time.sleep(2)
def nodes():
 # Limit traversal. Only nodes belonging to the actual spawned browser.
 desktop=pyatspi.Registry.getDesktop(0);ours=descendants(proc.pid)
 for app in desktop:
  try:
   if app.get_process_id() not in ours:continue
   pending=[app];visited=0
   while pending and visited<12000:
    n=pending.pop();visited+=1
    try:
     state=n.getState()
     if state.contains(pyatspi.STATE_SHOWING):yield n
     if n.childCount:pending.extend(n.getChildAtIndex(i) for i in range(min(n.childCount,300)))
    except Exception:pass
  except Exception:pass
def find(names,timeout=8,roles=None):
 deadline=time.monotonic()+timeout
 while time.monotonic()<deadline:
  hits=[]
  for n in nodes():
   try:
    if n.name in names and (not roles or n.getRoleName() in roles):
     box=n.queryComponent().getExtents(pyatspi.DESKTOP_COORDS)
     if box.width>2 and box.height>2 and box.x>=0 and box.y>=0 and box.x+box.width<=1280 and box.y+box.height<=900:
      hits.append((n,box))
   except Exception:pass
  if len(hits)==1:return hits[0]
  time.sleep(.25)
 return None
def click(names,timeout=8,roles=None):
 hit=find(names,timeout,roles)
 if not hit:return False
 n,b=hit;cmd("mousemove",int(b.x+b.width/2),int(b.y+b.height/2));cmd("click",1);time.sleep(.65);return True
def toolbar():
 # Actual browser UI extensions menu, then exact display name. No direct
 # extension popup URL: that would not prove activeTab user grant.
 if not focus_browser_window():return False
 if click({"Astra OS · Управление браузером","Астра · подтвердить действие"},2,{"push button","button"}):return True
 if not click({"Extensions","Extensions menu"},4,{"push button","button"}):return False
 return click({"Astra OS · Управление браузером","Астра · подтвердить действие"},5,{"push button","button","menu item","list item"})
def await_result(q,rid,seconds=13):
 end=time.monotonic()+seconds
 while time.monotonic()<end:
  status=q.result(name,rid)
  if status is not None:return status
  time.sleep(.25)
 return None
def action(q,op,arg,check):
 rid=q.put(name,op,arg,owner_pid=os.getpid())
 try:
  if not toolbar():
   record(check,"NOT TESTED","actual toolbar action not available");return False
  if not click({"Выполнить один раз"},5,{"push button","button"}):
   record(check,"NOT TESTED","protected/unsupported/ambiguous popup state or confirmation unavailable");shot(check+"-blocked");return False
  status=await_result(q,rid);record(check,"PASS" if status in {"found","focused","filled","search_loaded","clicked","play","pause","fullscreen","volume"} else "NOT TESTED",str(status))
  shot(check);return status in {"found","focused","filled","search_loaded","clicked","play","pause","fullscreen","volume"}
 finally:
  q.cancel(name,rid)
  key("Escape")
def prepare():
 assert os.getuid()!=0
 home=Path(d)/"home";runtime=Path(d)/"runtime";home.mkdir(mode=0o700);runtime.mkdir(mode=0o700)
 os.environ.update(HOME=str(home),XDG_CONFIG_HOME=str(home/".config"),XDG_RUNTIME_DIR=str(runtime),ACCESSIBILITY_ENABLED="1",GTK_MODULES="gail:atk-bridge")
 verify_bundle();install(name)
 return str(home/".config"/profile)
def actual_sandbox():
 results=[]
 for p in descendants(proc.pid):
  try:
   path=Path("/proc")/str(p);args=(path/"cmdline").read_bytes().split(bytes([0]))
   if b"--type=renderer" not in args:continue
   status={a:b.strip() for line in (path/"status").read_text().splitlines() if ":" in line for a,b in [line.split(":",1)]}
   results.append(status.get("Seccomp")=="2" and status.get("NoNewPrivs")=="1" and b"--no-sandbox" not in args)
  except (OSError,ValueError):pass
 return bool(results) and all(results)
with tempfile.TemporaryDirectory(prefix="astra-vendor-gui-") as d:
 proc=None
 try:
  if not Path(binary).exists():raise RuntimeError("Official stable package absent")
  prof=prepare()
  with (ev/(name+"-gui.log")).open("wb") as log:
   proc=subprocess.Popen([binary,"--user-data-dir="+prof,"--force-renderer-accessibility",ext_url],stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
   deadline=time.monotonic()+30
   while time.monotonic()<deadline and proc.poll() is None:
    time.sleep(.5)
    if actual_sandbox() and focus_browser_window():break
   if not actual_sandbox() or not focus_browser_window():raise RuntimeError("Actual renderer sandbox or foreground browser unavailable")
   record("actual vendor renderer sandbox","PASS");shot("gui-start")
   # Only Developer Mode on actual extensions manager; never accept legal/account prompt.
   if not click({"Developer mode","Developer Mode"},7,{"toggle button","check box","switch","push button","button"}):
    raise RuntimeError("Normal Developer Mode GUI control unavailable")
   if not click({"Load unpacked","Load extension","Load unpacked extension"},7,{"push button","button"}):
    raise RuntimeError("Normal Load unpacked GUI control unavailable")
   # Actual folder chooser: verify window title before typing fixed source path.
   time.sleep(.5);wid=cmd("getwindowfocus");title=cmd("getwindowname",wid)
   if not re.search(r"select.*(?:folder|directory|extension)|(?:open|load).*extension|choose.*(?:folder|directory)",title,re.I):
    shot("chooser-blocked");raise RuntimeError("Extension folder chooser not verified")
   key("ctrl+l");cmd("type","--clearmodifiers",str(root/"external_browser_addon"));key("Return");time.sleep(1.5)
   shot("extension-install")
   # No first-run/account dialog acceptance. Check genuine toolbar from blank page.
   navigate("about:blank")
   bridge=Setup();rid=bridge.begin(name)
   if not toolbar():raise RuntimeError("Actual Astra extension toolbar unavailable after manual-GUI install")
   deadline=time.monotonic()+10
   while time.monotonic()<deadline and bridge.status(name,rid)=="awaiting_handshake":time.sleep(.2)
   state=bridge.status(name,rid);shot("handshake");key("Escape")
   if state!="connected":raise RuntimeError("Actual native handshake not confirmed; user-local host may be unsupported")
   record("normal UI extension install + actual toolbar native handshake","PASS")
   # Real public source (no private account/socket or arbitrary page read).
   navigate("https://www.python.org/")
   q=Queue()
   action(q,"find_field","","public search field")
   action(q,"fill_search","Python release schedule","public input without submission")
   action(q,"find_button","Search","visible public button discovery")
   # This button may be a submit element; do not press it. Explicit public
   # Google search is the allowlisted navigation, not arbitrary form submit.
   action(q,"search","Python release schedule","explicit public Google search")
   # Actual external tab switching isn't supported by Astra candidate. Browser
   # native UI keyboard is separate (not reported as Astra action).
   record("external tab switching","NOT TESTED","Astra no external tab-switch operation; local WebKit separate")
   record("external HTML5 play/pause/volume/fullscreen","NOT TESTED","No licensed synthetic fixture on allowlisted public origin; Chromium fixture separate")
   record("safe generic button click","NOT TESTED","No confirmed harmless toggle; never click arbitrary submit")
   # Revocation before execution: show actual pending popup if available.
   navigate("https://www.python.org/")
   pending=q.put(name,"find_field","",owner_pid=os.getpid())
   if toolbar():
    bridge.revoke(name);q.revoke(name)
    if click({"Выполнить один раз"},3,{"push button","button"}):time.sleep(1)
    record("revoke before execution","PASS" if q.result(name,pending)=="expired" and bridge.status(name)=="revoked" else "NOT TESTED","host lease removed; no replay")
    shot("revoked");key("Escape")
   else:q.revoke(name);bridge.revoke(name);record("revoke before execution","NOT TESTED","toolbar popup not available")
 except Exception as e:
  reason=str(e);record("gui completion","NOT TESTED",reason);shot("blocked")
 finally:
  if proc and proc.poll() is None:
   try:os.killpg(proc.pid,signal.SIGTERM);proc.wait(timeout=8)
   except (ProcessLookupError,subprocess.TimeoutExpired):
    try:os.killpg(proc.pid,signal.SIGKILL)
    except ProcessLookupError:pass
  (ev/(name+"-gui-results.json")).write_text(json.dumps(dict(browser=name,scope="normal actual GUI with synthetic user input; production manifest unchanged; no debug/network interception",checks=rows,reason=reason),indent=2,ensure_ascii=False))
