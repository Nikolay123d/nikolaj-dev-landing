from pathlib import Path
import json, hashlib, sys
from PIL import Image
root=Path(sys.argv[1])
p=root/'data/gallery.json';data=json.loads(p.read_text());records=[x for x in data['items'] if x['id'].startswith('win111-rc2-')]
assert len(records)==6
for item in records:
 source=root/item['image']
 assert hashlib.sha256(source.read_bytes()).hexdigest()==item['sha256']
 assert source.stat().st_size==item['bytes']
 im=Image.open(source).convert('RGB');assert im.size==(item['width'],item['height'])
 for key,width,suffix in [('preview',800,'view'),('thumbnail',360,'thumb')]:
  target=root/'previews'/(source.stem+'-'+suffix+'.webp');assert not target.exists()
  resized=im.copy();resized.thumbnail((width,1000),getattr(Image,'Resampling',Image).LANCZOS)
  resized.save(target,'WEBP',quality=84,method=6)
  assert target.stat().st_size<source.stat().st_size
  item[key]='previews/'+target.name
  print(item['id'],key,target.stat().st_size,source.stat().st_size)
p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
def edit(path,changes):
 s=path.read_text()
 for old,new in changes.items():
  assert s.count(old)==1,(path,old,s.count(old))
  s=s.replace(old,new)
 path.write_text(s)
edit(root/'index.html',{
 'id="shot" src="win111-rc2-home.png"':'id="shot" src="previews/win111-rc2-home-view.webp"',
 '<link rel="stylesheet" href="policy.css?v=110d">':'<link rel="preload" as="image" href="art/cosmic-stars.svg" type="image/svg+xml" fetchpriority="high">\n<link rel="stylesheet" href="policy.css?v=110d">',
 'home-v3.css?v=304rc2':'home-v3.css?v=306perf',
 'home-v3.js?v=304rc2':'home-v3.js?v=306perf'
})
edit(root/'home-v3.js',{
 'cache:"no-cache"});if(!r.ok)':'cache:"no-cache",priority:file==="releases"?"auto":"low"});if(!r.ok)',
})
edit(root/'home-v3.css',{
 '.slide-dots{display:flex;gap:7px;align-items:center}':'.slide-dots{display:flex;gap:2px;align-items:center}',
 '.slide-dots button{width:8px;height:8px;border:0;border-radius:20px;padding:0;background:#526077;transition:width .2s,background .2s}':'.slide-dots button{width:24px;height:24px;min-width:24px;display:grid;place-items:center;border:0;border-radius:20px;padding:0;background:transparent}.slide-dots button:before{content:"";width:8px;height:8px;border-radius:20px;background:#526077;transition:width .2s,background .2s}',
 '.slide-dots button[aria-pressed=true]{width:24px;background:var(--mint)}':'.slide-dots button[aria-pressed=true]:before{width:24px;background:var(--mint)}'
})
edit(root/'qa/test_home_v3.cjs',{
 "record('gallery dots, arrow, keyboard');":'const dots=await p.locator("#dots button").evaluateAll(nodes=>nodes.map(x=>[x.getBoundingClientRect().width,x.getBoundingClientRect().height]));assert.equal(dots.length,8);assert(dots.every(([w,h])=>w>=24&&h>=24),JSON.stringify(dots));record(\'gallery dots, arrow, keyboard and 24px touch targets\');'
})
assert all(item['image'].endswith('.png') for item in records)
