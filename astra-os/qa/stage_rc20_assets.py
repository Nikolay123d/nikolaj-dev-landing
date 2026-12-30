from pathlib import Path
import json,hashlib,zipfile,io,shutil
from PIL import Image
root=Path('astra-os');d=Path('/tmp/astra-rc20')
release=next(x for x in json.loads((root/'data/releases.json').read_text())['releases'] if x['id']=='linux-rc20')
def verify(p,sha,size=None):
 assert size is None or p.stat().st_size==size,(p,p.stat().st_size,size)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 assert h.hexdigest()==sha,(p,h.hexdigest(),sha)
def copy_exact(src,dst):
 if dst.exists():assert dst.read_bytes()==src.read_bytes()
 else:shutil.copyfile(src,dst)
for k in ['download','source']:
 a=release[k];src=d/a['github_url'].split('/')[-1];verify(src,a['sha256'],a['size_bytes']);copy_exact(src,root/a['url'])
 side=d/(src.name+'.sha256');assert side.read_text().split()[0]==a['sha256'];copy_exact(side,root/a['sha256_url'])
e=d/'AstraOS-Dot-Linux-1.1.0-rc20-Evidence.zip';verify(e,'de0512374f7a777c457deca5c2fd90c699cfa995f47227baa642c173594fda10',46304388)
paths={"rc20-aurora-chat":"native/aurora-chat.png","rc20-aurora-browser-start-real":"native/aurora-browser-start-real.png","rc20-aurora-planner":"native/aurora-planner.png","rc20-aurora-memory":"native/aurora-memory.png","rc20-first-start-ready":"native/rc17-first-start-3d-ready.png","rc20-speech-opt-in":"native/rc20-restore/restore-speech-opt-in.png"}
with zipfile.ZipFile(e) as z:
 for x in json.loads((root/'data/gallery.json').read_text())['items']:
  if x['id'] not in paths:continue
  b=z.read(paths[x['id']]);assert len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256']
  p=root/x['image'];p.write_bytes(b);im=Image.open(io.BytesIO(b)).convert('RGB');assert im.size==(x['width'],x['height'])
  for role,bounds in [('preview',(800,1000)),('thumbnail',(360,340))]:
   q=root/x[role];preview=im.copy();preview.thumbnail(bounds);preview.save(q,'WEBP',quality=86)
   assert q.read_bytes()[:4]==b'RIFF'
  print('PASS exact RC20 native screenshot',x['id'],x['sha256'])
