"""Build a Debian archive without root, network or host-specific packaging tools."""
import io,hashlib,tarfile,sys,json,subprocess
from pathlib import Path
C=Path(__file__).resolve().parent
A=C/"app"
out=C/"dist";out.mkdir(exist_ok=True)
def digest(b):return hashlib.sha256(b).hexdigest()
files={}
manifest=json.loads((C/"inputs.json").read_text("utf8"))
for name,expected in manifest.items():
    p=C/name
    if not p.resolve().is_relative_to(C.resolve()) or p.is_symlink():raise RuntimeError(name)
    data=p.read_bytes()
    if digest(data)!=expected:raise RuntimeError("Input changed: "+name)
    if name.startswith("app/"):
        if name.endswith(".py"):compile(data,name,"exec")
        files["usr/lib/astra-os/"+name[4:]]=(data,0o755 if name=="app/engine/llama-server" else 0o644)
files["usr/bin/astra-os"]=(b'#!/bin/sh\nexec /usr/bin/python3 -IB /usr/lib/astra-os/start.py "$@"\n',0o755)
files["usr/lib/astra-os/start.py"]=(b'import runpy,sys\nsys.path.insert(0,"/usr/lib/astra-os")\nrunpy.run_module("desktop",run_name="__main__")\n',0o644)
files["usr/share/applications/astra-os.desktop"]=(b"""[Desktop Entry]
Type=Application
Name=Astra OS
Exec=astra-os
Icon=astra-os
Terminal=false
Categories=Utility;
StartupNotify=true
""",0o644)
files["usr/share/pixmaps/astra-os.png"]=files["usr/lib/astra-os/web/logo.png"]
control="""Package: astra-os
Version: 1.1.0~rc3
Section: utils
Priority: optional
Architecture: amd64
Maintainer: Astra OS <noreply@users.noreply.github.com>
Depends: python3 (>= 3.11), python3-gi, python3-cairo, python3-gi-cairo, gir1.2-gtk-3.0, gir1.2-webkit2-4.1 (>= 2.40), python3-secretstorage, python3-cryptography, python3-pil, espeak-ng, gnome-keyring, ca-certificates, pulseaudio-utils, libstdc++6, libssl3t64, libgomp1
Installed-Size: %d
Description: Astra OS desktop assistant (GTK and WebKit)
 Offline chat with llama.cpp, optional API keys, encrypted local profile, GTK browser and voice.
"""%(sum(len(v[0]) for v in files.values())//1024+64)
def archive(items):
    s=io.BytesIO()
    with tarfile.open(fileobj=s,mode="w:xz",format=tarfile.GNU_FORMAT,preset=3) as t:
        for folder in sorted({p.as_posix() for name in items for p in Path(name).parents if p!=Path(".")}):
            sub=tarfile.TarInfo("./"+folder+"/")
            sub.type=tarfile.DIRTYPE;sub.mode=0o755;sub.uname=sub.gname="root"
            t.addfile(sub)
        for name,(data,mode) in sorted(items.items()):
            info=tarfile.TarInfo("./"+name)
            info.size=len(data);info.mode=mode;info.uname=info.gname="root"
            t.addfile(info,io.BytesIO(data))
    return s.getvalue()
deb=out/"astra-os_1.1.0~rc3_amd64.deb"
with deb.open("wb") as w:
    w.write(b"!<arch>\n")
    for name,b in [("debian-binary",b"2.0\n"),("control.tar.xz",archive({"control":(control.encode(),0o644)})),("data.tar.xz",archive(files))]:
        w.write(f"{name+'/':16}{0:<12}{0:<6}{0:<6}{'100644':8}{len(b):<10}\u0060\n".encode()+b+(b"\n" if len(b)%2 else b""))
value=digest(deb.read_bytes())+"  "+deb.name
deb.with_suffix(".deb.sha256").write_text(value+"\n",encoding="ascii",newline="\n")
print(value)
if sys.platform=="linux":
    subprocess.run(["dpkg-deb","--info",deb],check=True)
    subprocess.run(["dpkg-deb","--contents",deb],stdout=subprocess.DEVNULL,check=True)
