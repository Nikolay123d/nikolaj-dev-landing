#!/usr/bin/python3
"""Installed stable vendor browser launch/sandbox smoke. Fresh profile only.
Optional manual Developer Mode/Load unpacked/toolbar handshake; no debug port,
forced install, interception, or security changes. Run as disposable QA user.
"""
import argparse,json,os,signal,subprocess,sys,tempfile,time
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("browser",choices=("chrome","opera"))
p.add_argument("--app-root",required=True);p.add_argument("--evidence",required=True)
p.add_argument("--manual-handshake",action="store_true");a=p.parse_args()
assert os.getuid()!=0,"Run as an ordinary disposable QA user"
root=Path(a.app_root).resolve();ev=Path(a.evidence).resolve();ev.mkdir(parents=True,exist_ok=True)
binary,package,profile,sandbox_url,ext_url={
 "chrome":("/usr/bin/google-chrome-stable","google-chrome-stable","google-chrome","chrome://sandbox","chrome://extensions/"),
 "opera":("/usr/bin/opera","opera-stable","opera","opera://sandbox","opera://extensions/")
}[a.browser]
record={"browser":a.browser,"package":package,"profile":"temporary fresh isolated profile","extension_manifest":"unchanged production manifest","remote_debugging":False,"force_install":False,"physical_toolbar":"NOT TESTED","handshake":"NOT TESTED","launch":"NOT TESTED","sandbox":"NOT TESTED"}
def save():
 (ev/(a.browser+"-native-smoke.json")).write_text(json.dumps(record,indent=2))
if not Path(binary).exists():
 record["reason"]="Official stable package not installed";save();print(record);raise SystemExit(0)
try:
 record["package_version"]=subprocess.check_output(["dpkg-query","-W","-f=$"+"{Version}",package],text=True,timeout=10).strip()
 record["browser_version"]=subprocess.check_output([binary,"--version"],text=True,timeout=15).strip()
except Exception as exc:
 record["reason"]="Vendor package identity/version unavailable: "+type(exc).__name__;save();raise SystemExit(0)
if a.browser=="chrome" and "Chrome" not in record["browser_version"]:
 record["reason"]="Vendor binary identity not confirmed";save();raise SystemExit(0)
def descendants(pid):
 pending=[pid];seen=set()
 while pending:
  current=pending.pop()
  if current in seen:continue
  seen.add(current)
  try:
   path=Path("/proc")/str(current)
   if path.stat().st_uid!=os.getuid():continue
   pending.extend(int(x) for x in (path/"task"/str(current)/"children").read_text().split())
  except (OSError,ValueError):pass
 return seen
with tempfile.TemporaryDirectory(prefix="astra-vendor-smoke-") as d:
 d=Path(d);home=d/"home";runtime=d/"runtime";home.mkdir(mode=0o700);runtime.mkdir(mode=0o700)
 env={**os.environ,"HOME":str(home),"XDG_CONFIG_HOME":str(home/".config"),"XDG_RUNTIME_DIR":str(runtime),"LC_ALL":"C.UTF-8"}
 pre=env["XDG_CONFIG_HOME"]+"/"+profile
 # Use the actual browser and normal sandbox; no no-first-run flag to suppress terms.
 args=[binary,"--user-data-dir="+pre,sandbox_url]
 proc=None
 try:
  with (ev/(a.browser+"-launch.log")).open("wb") as log:
   proc=subprocess.Popen(args,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
   deadline=time.monotonic()+35;rows=[]
   while time.monotonic()<deadline and proc.poll() is None:
    time.sleep(.5);rows=[]
    for pid in descendants(proc.pid):
     try:
      path=Path("/proc")/str(pid);args2=(path/"cmdline").read_bytes().split(bytes([0]))
      if b"--type=renderer" not in args2:continue
      # Read only actual renderer children of this isolated process.
      status={k:v.strip() for line in (path/"status").read_text().splitlines() if ":" in line for k,v in [line.split(":",1)]}
      rows.append({"pid":pid,"NoNewPrivs":status.get("NoNewPrivs"),"Seccomp":status.get("Seccomp"),"sandbox_disable_flag":any(x in (b"--no-sandbox",b"--disable-seccomp-filter-sandbox",b"--disable-setuid-sandbox") for x in args2)})
     except (OSError,ValueError):pass
    if rows and all(r["Seccomp"]=="2" and r["NoNewPrivs"]=="1" and not r["sandbox_disable_flag"] for r in rows):break
   record["renderer_evidence"]=rows
   record["launch"]="PASS" if proc.poll() is None and rows else "NOT TESTED"
   record["sandbox"]="PASS" if rows and all(r["Seccomp"]=="2" and r["NoNewPrivs"]=="1" and not r["sandbox_disable_flag"] for r in rows) else "NOT TESTED"
   if record["sandbox"]!="PASS":
    record["reason"]="Actual renderer sandbox evidence unavailable; do not weaken sandbox"
   else:
    try:subprocess.run(["import","-window","root",str(ev/(a.browser+"-native-window.png"))],timeout=10,check=True)
    except Exception:pass
    if a.manual_handshake and sys.stdin.isatty():
     subprocess.run([sys.executable,str(root/"external_browser_install.py"),a.browser],env=env,check=True)
     print("In isolated browser: "+ext_url+" > Developer Mode > Load unpacked.")
     print("Choose "+str(root/"external_browser_addon")+" and verify expected extension ID.")
     print("Do not log in or change global policies. Go to about:blank, then press Enter here.")
     input();env["PYTHONPATH"]=str(root)
     challenge=subprocess.check_output([sys.executable,"-c","from browser_setup import Setup;import sys;print(Setup().begin(sys.argv[1]))",a.browser],env=env,text=True,timeout=10).strip()
     print("Click the Astra toolbar icon once on blank page; waiting for actual native handshake.")
     deadline=time.monotonic()+170;state="awaiting_handshake"
     while time.monotonic()<deadline:
      state=subprocess.check_output([sys.executable,"-c","from browser_setup import Setup;import sys;print(Setup().status(sys.argv[1],sys.argv[2]))",a.browser,challenge],env=env,text=True,timeout=10).strip()
      if state!="awaiting_handshake":break
      time.sleep(1)
     record["handshake"]="PASS" if state=="connected" else "NOT TESTED"
     if state=="connected":record["physical_toolbar"]="OPERATOR REPORTED; handshake confirmed; activeTab DOM action NOT TESTED"
     else:record["reason"]="User-local Native Messaging host not confirmed; no global installation"
    else:record["reason"]="Vendor browser launch only; actual manual extension/toolbar handshake NOT TESTED"
 finally:
  if proc and proc.poll() is None:
   try:os.killpg(proc.pid,signal.SIGTERM);proc.wait(timeout=10)
   except (ProcessLookupError,subprocess.TimeoutExpired):
    try:os.killpg(proc.pid,signal.SIGKILL)
    except ProcessLookupError:pass
  save();print(json.dumps(record,indent=2))
