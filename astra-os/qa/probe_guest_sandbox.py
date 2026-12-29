"""QA-only root guest observer: check real sandbox renderer kernel fields.
Only the dedicated disposable astraqa UID, no private profiles or page data."""
import json,os,pwd,sys,time
from pathlib import Path
assert os.geteuid()==0
uid=pwd.getpwnam("astraqa").pw_uid
sys.path.insert(0,"/opt/astra-ci/app")
from desktop_apps import EXE_ROOTS,trusted_file,EXE_NAMES
end=time.monotonic()+210
found={}
forbidden={b"--no-sandbox",b"--disable-setuid-sandbox",b"--disable-seccomp-filter-sandbox",b"--disable-namespace-sandbox"}
while time.monotonic()<end:
    for p in Path("/proc").iterdir():
        if not p.name.isdigit():continue
        try:
            # Non-dumpable renderers can have a root-owned proc directory;
            # identify the dedicated unprivileged user by kernel UID fields.
            fields=dict((k,v.strip()) for k,v in (line.split(":",1) for line in (p/"status").read_text().splitlines() if ":" in line))
            ids=fields.get("Uid","").split()
            if len(ids)<2 or int(ids[0])!=uid or int(ids[1])!=uid:continue
            argv=(p/"cmdline").read_bytes().split(b"\0")
            exe=trusted_file(p/"exe",EXE_ROOTS)
            if not exe:continue
            browser=next((key for key in ("chrome","opera") if exe.name.casefold() in EXE_NAMES[key]),None)
            if not browser:continue
            if any(a.split(b"=",1)[0] in forbidden for a in argv):
                raise SystemExit("forbidden sandbox disable switch in dedicated browser process")
            if b"--type=renderer" not in argv:continue
            if fields.get("Seccomp")=="2" and fields.get("NoNewPrivs")=="1" and int(fields.get("Seccomp_filters","0"))>=1:
                found[browser]=dict(exe=str(exe),seccomp=2,no_new_privs=1,seccomp_filters=int(fields["Seccomp_filters"]),nspid_depth=len(fields.get("NSpid","").split()))
        except (OSError,ValueError):continue
    if len(found)==2:break
    time.sleep(.15)
result=dict(passed=len(found)==2,scope="actual dedicated guest renderer kernel Seccomp/NoNewPrivs fields and package executable; not exhaustive sandbox audit",browsers=found)
print(json.dumps(result,ensure_ascii=False),flush=True)
Path("/var/tmp/astra-guest-evidence/renderer-sandbox.json").write_text(json.dumps(result,indent=2))
assert result["passed"],"Both actual renderer sandbox kernel states not confirmed"
