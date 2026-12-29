"""Static link, preserved archive and download integrity QA. No live telemetry."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlparse,unquote
from collections import defaultdict
import hashlib,json,sys
root=Path('astra-os').resolve();assert root.exists()
class P(HTMLParser):
 def __init__(self):super().__init__();self.ids=set();self.duplicates=[];self.refs=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if 'id' in a:
   if a['id'] in self.ids:self.duplicates.append(a['id'])
   self.ids.add(a['id'])
  for k in ('href','src','data-astra-download'):
   if a.get(k):self.refs.append(a[k])
def parse(p):
 a=P();a.feed(p.read_text());return a
cache={}
def ids(p):
 if p not in cache:cache[p]=parse(p).ids
 return cache[p]
refs=set();errors=[];external=set()
def check(base,value):
 if not isinstance(value,str) or not value.strip():return
 u=urlparse(value)
 if u.scheme or u.netloc:external.add(value);return
 if value.startswith('data:'):return
 path=(base.parent/unquote(u.path)).resolve() if u.path else base
 if not path.is_relative_to(root):return  # intentional other repository pages are outside this migration.
 if path.is_dir():path=path/'index.html'
 refs.add((str(path.relative_to(root)),u.fragment))
 if not path.exists():errors.append((str(base.relative_to(root)),value,'missing'));return
 if u.fragment and path.suffix=='.html' and unquote(u.fragment) not in ids(path):errors.append((str(base.relative_to(root)),value,'anchor'))
for name in ['index.html','benchmarks/index.html','docs/index.html','tests/index.html','gallery/index.html','archive/index.html','site-v2.html']:
 p=root/name;parsed=parse(p);assert not parsed.duplicates,(name,parsed.duplicates)
 for ref in parsed.refs:check(p,ref)
# Data assets and evidence paths are defined relative to the Astra root.
def walk(x):
 if isinstance(x,dict):
  for key,val in x.items():
   if key in ['url','href','image','src','github_url','sha256_url','link','thumbnail','preview'] and isinstance(val,str):check(root/'index.html',val)
   else:walk(val)
 elif isinstance(x,list):
  for item in x:walk(item)
for p in (root/'data').glob('*.json'):walk(json.loads(p.read_text()))
# Exact site files must have immutable old archive, terms and analytics admin.
for name in ['legacy.html','terms.html','admin/index.html','legal.js','metrics.js']:
 assert (root/name).is_file(),name
current=[r for r in json.loads((root/'data/releases.json').read_text())['releases'] if r['current']]
assert len(current)==2 and {r['platform'] for r in current}=={'Windows','Linux'}
for release in current:
 for item in [release['download']]+([release['source']] if 'source' in release else []):
  p=root/item['url'];name=item['filename'];expected=(root/item['sha256_url']).read_text().split()[0]
  with p.open('rb') as f:
   h=hashlib.sha256()
   for chunk in iter(lambda: f.read(1024*1024),b''):h.update(chunk)
   actual=h.hexdigest()
  assert actual==expected==item['sha256'] and p.stat().st_size==item['size_bytes'],(name,actual,expected)
  print('PASS actual installer/source checksum',name,p.stat().st_size,actual)
candidate=next(r for r in json.loads((root/'data/releases.json').read_text())['releases'] if r['id']=='windows-rc1-111')
assert not candidate['current'] and candidate['status']=='archived' and candidate['download']['size_bytes']==355914747
assert candidate['download']['sha256']=='d7763b6c20a370d951873953cea0dbe0efc6f731820b7bda7ebee85ae63d0045'
for x in json.loads((root/'data/gallery.json').read_text())['items']:
 if x.get('id','').startswith(('win111-rc1-','win111-rc2-')):
  assert hashlib.sha256((root/x['image']).read_bytes()).hexdigest()==x['sha256']
print('PASS archived Windows RC1 and exact public RC1/RC2 screenshot bytes')
rc2=next(r for r in json.loads((root/'data/releases.json').read_text())['releases'] if r['id']=='windows-rc2-111')
assert not rc2['current'] and rc2['status']=='experimental' and rc2['download']['size_bytes']==362138905 and rc2['download']['sha256']=='c77f555226ee19f22bbbd1335addd29cfc3015c4bb9fa61f337736cf88338162'
assert rc2['source']['size_bytes']==15862372 and rc2['source']['sha256']=='5edd9c7c64c4678ff0ae21ee0af2a213aa9cdb14937b2219e05aa2979844fe34'
assert rc2['extras'][0]['size_bytes']==8014316 and rc2['extras'][0]['sha256']=='9514caf9e7965c3d61a0afed51d0486881192364a47cb841e439d810d5e63537'
print('PASS experimental Windows RC2 exact checked metadata, source and evidence')
print('Checked relative references:' ,len(refs),'distinct external refs preserved:',len(external))
print('Errors',json.dumps(errors,ensure_ascii=False))
assert not errors,errors[:30]
