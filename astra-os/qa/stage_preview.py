"""Generate display derivatives only; byte-exact originals and hashes remain."""
import json
from pathlib import Path
from PIL import Image,ImageOps
root=Path('astra-os')
out=root/'previews';out.mkdir(exist_ok=True)
p=root/'data/gallery.json';data=json.loads(p.read_text())
seen={}
def convert(path,maxwidth,kind):
 src=root/path
 assert src.resolve().is_relative_to(root.resolve()) and src.is_file(),path
 name=src.stem+'-'+kind+'.webp';dest=out/name
 if name in seen:
  assert seen[name]==path,(name,path)
  return 'previews/'+name
 with Image.open(src) as orig:
  im=ImageOps.exif_transpose(orig).convert('RGB')
  im.thumbnail((maxwidth,maxwidth),Image.Resampling.LANCZOS)
  im.save(dest,'WEBP',quality=84 if kind=='view' else 73,method=6)
 seen[name]=path
 return 'previews/'+name
for item in data['items']:
 path=item.get('image') or item.get('src')
 if not path or path.startswith(('http:','https:')) or item.get('category')=='video':continue
 if Path(path).suffix.lower() not in ['.png','.jpg','.jpeg','.webp','.avif']:continue
 item['preview']=convert(path,1120,'view')
 item['thumbnail']=convert(path,220,'thumb')
for path in ['rc8-chat.png','rc8-persona.png','rc8-native-browser.png','rc8-memory.png','win110-gate.png','rc4-gate.png']:
 convert(path,1120,'view')
p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
print('Display derivatives:',len(seen),'bytes',sum((out/k).stat().st_size for k in seen))
