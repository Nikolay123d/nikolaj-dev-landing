from pathlib import Path
import json,hashlib,shutil
from PIL import Image
root=Path('astra-os')
rows=[x for x in json.loads((root/'data/gallery.json').read_text())['items'] if x.get('id','').startswith('win111-rc7-')]
assert len(rows)==4
for x in rows:
 name=x['image'];src=Path('/tmp/rc7-pngs')/name.replace('win111-','')
 assert src.stat().st_size==x['bytes'] and hashlib.sha256(src.read_bytes()).hexdigest()==x['sha256']
 target=root/name
 if target.exists():assert target.read_bytes()==src.read_bytes()
 else:shutil.copyfile(src,target)
 im=Image.open(src).convert('RGB');assert im.size==(1280,800)
 for property,bounds in [('preview',(800,1000)),('thumbnail',(360,340))]:
  p=root/x[property];p.parent.mkdir(parents=True,exist_ok=True)
  preview=im.copy();preview.thumbnail(bounds);preview.save(p,'WEBP',quality=86)
  assert p.read_bytes()[:4]==b'RIFF'
 print('PASS exact RC7 actual screenshot',name,x['sha256'])
