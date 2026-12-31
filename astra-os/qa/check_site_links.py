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
release_rows={x['id']:x for x in json.loads((root/'data/releases.json').read_text())['releases']}
rc6=release_rows['windows-rc6-111'];rc5=release_rows['windows-rc5-111']
assert not rc6['featured'] and not rc6['current'] and rc6['status']=='experimental'
assert not rc5['featured'] and not rc5['current'] and rc5['status']=='experimental'
assert rc6['download']['sha256']=='eb2f2727a03dd26076071552dac940a97df3f21db216d7da315559442df31bc6' and rc6['download']['size_bytes']==368793679
assert rc6['source']['sha256']=='e40b122a316f98c0a7a2d0e6d04e0b58f372b531c95aba914e4e2abeea886545' and rc6['source']['size_bytes']==20966689
assert rc6['extras'][0]['sha256']=='bbd6ba8f72447ccec5688b33a6ffdcbe47fd00d64d9613dd0b34abfd76336778' and rc6['extras'][0]['size_bytes']==24608121
assert not release_rows['linux-rc19']['current'] and release_rows['linux-rc19']['status']=='archived' and release_rows['linux-rc19']['download']['sha256']=='d8a4207768b41b4d0130fa36efe4d8882af150d61352e459757d3e5c4d5cc44b'
assert 'windows-rc4-111' not in release_rows
rc6shots={'win111-rc6-home.png':'7e5d6aa1c0618bd5afab23e7e7ac1cb7904a6433a7ee9c6c6cdf8429846cb3c7','win111-rc6-recognition.png':'7de2cddaa0f25807c31b13e9ae6167a9c364f2c3b2aba9c64e6b52a35f3b204d','win111-rc6-browser.png':'bce12c0e0a8680cc977e68f4bc0176cce7794538d372c26df7d1b718a9fa721c','win111-rc6-planner.png':'13744c7a8b7b1fa3e1b36dcb4391a09cc47c93937a0d54891c28357b007747e5'}
seen=set()
for x in json.loads((root/'data/gallery.json').read_text())['items']:
 if x.get('id','').startswith('win111-rc6-'):
  name=x['image'];assert name in rc6shots and x['sha256']==rc6shots[name]
  assert hashlib.sha256((root/name).read_bytes()).hexdigest()==x['sha256'] and (root/name).stat().st_size==x['bytes']
  seen.add(name)
assert seen==set(rc6shots)
print('PASS exact RC6 metadata and all four actual official screenshot SHA; RC5 rollback and RC19 retained')
rc7=release_rows['windows-rc7-111']
assert not rc7['featured'] and not rc7['current'] and rc7['status']=='experimental'
assert rc7['download']['sha256']=='850c0d038cfa7ed985f26164909d97ed962682d3792437748694c9807dc1b6e0' and rc7['download']['size_bytes']==368832694
assert rc7['source']['sha256']=='99a749e8765384a9092438d6031cbe492bcb3c5ca84f67da50ebec1d53a80322' and rc7['source']['size_bytes']==21057344
assert rc7['extras'][0]['sha256']=='78cc87ff6bc0c84f2bd9b4e26ed0eba85e7c1ef73b077363e6b8e98cbd9e24a2' and rc7['extras'][0]['size_bytes']==24704604
rc7shots={'win111-rc7-home.png':'c29dd4a8abff7d0e22079d171b7d4215a7a6e22b36ee1e220bdb3fe0a06d75ce','win111-rc7-recognition.png':'10660b10af804867e86163a234d9493f6f2a7196ecf19433ef5cc12bde1d5c9e','win111-rc7-browser.png':'849b48526af6526f6d13a7fa807d4dda6daf6fd9a1b1b166b5f2da86596a959a','win111-rc7-planner.png':'23b3dc5b3f437b7974d6d4b80671a8ee697d9bd8f39f97e4759d5eeed90b9007'}
seen=set()
for x in json.loads((root/'data/gallery.json').read_text())['items']:
 if x.get('id','').startswith('win111-rc7-'):
  name=x['image'];assert name in rc7shots and x['sha256']==rc7shots[name]
  assert hashlib.sha256((root/name).read_bytes()).hexdigest()==x['sha256'] and (root/name).stat().st_size==x['bytes']
  seen.add(name)
assert seen==set(rc7shots)
print('PASS exact RC7 rollback artifacts and four actual screenshot bytes, RC6/RC5 rollback and RC19 retained')
rc8=release_rows['windows-rc8-111']
assert not rc8['featured'] and not rc8['current'] and rc8['status']=='experimental'
assert rc8['download']['sha256']=='2172d8a40d6e75623d4fab265fab85b14db091a66cef581f4277310f2e388167' and rc8['download']['size_bytes']==368853746
assert rc8['source']['sha256']=='222858681b351e574e20bb4dcc2dfa6ebe9ac31641eefc5724f79bbea7743248' and rc8['source']['size_bytes']==21137083
assert rc8['extras'][0]['sha256']=='e4674e7d7bd2b9d65fd9a67a1427671b2fcaba853589c197829f01d4666b4d86' and rc8['extras'][0]['size_bytes']==25866783
rc8shots={'win111-rc8-home.png':'7148e967eb236241b81476531674fe6193b81db308cfd95d4e83e2f0a3657a57','win111-rc8-recognition.png':'e33f59259cb695045c2580a0a8cfcec53048c0767bacdc1bd2202707bae2587b','win111-rc8-browser.png':'fec89b63ae2392be1a9da13b9989ccf96909d1441017c6e59fc811ed10506ff1','win111-rc8-planner.png':'c2edcb8816655741bd9feb5f15cac0a91dfa588d3f1a924f0f87910ab67fc60e'}
seen=set()
for x in json.loads((root/'data/gallery.json').read_text())['items']:
 if x.get('id','').startswith('win111-rc8-'):
  name=x['image'];assert name in rc8shots and x['sha256']==rc8shots[name]
  assert hashlib.sha256((root/name).read_bytes()).hexdigest()==x['sha256'] and (root/name).stat().st_size==x['bytes']
  seen.add(name)
assert seen==set(rc8shots)
assert 'оба разрешения' in rc8['notes'][0] and 'Продолжить без них пока нельзя' in rc8['notes'][0]
print('PASS exact RC8 metadata and four actual official screenshot SHA, required first-run permissions disclosed')
# Current Windows release is RC12.6; RC8 remains an unchanged rollback.
rc12=release_rows['windows-rc12-111']
assert rc12['featured'] and not rc12['current'] and rc12['status']=='experimental' and rc12['version']=='1.1.1 RC12.6'
assert rc12['download']['sha256']=='4d71fe57fee1d3860d64569ec1b8ab615f2a5fcae052ad7b79d308e6277e26a1' and rc12['download']['size_bytes']==370914576
assert rc12['source']['sha256']=='9ee69e2ad78fcd7cf0a0b007e061653d30a17883af590cc8253c5bc1b3872858' and rc12['source']['size_bytes']==23889323
assert [x['id'] for x in release_rows.values() if x.get('featured') and x['platform']=='Windows']==['windows-rc12-111']
print('PASS RC12.6 exact site metadata and exclusive featured Windows candidate')
assert release_rows['linux-rc20']['current'] and release_rows['linux-rc20']['download']['sha256']=='f0e65846512ab70cb577b56cd13472ce4a60e8a004374ec1ea0498712cfbab09'
rc20shots=[x for x in json.loads((root/'data/gallery.json').read_text())['items'] if x.get('id','').startswith('rc20-')]
assert len(rc20shots)==6
for x in rc20shots:
 assert (root/x['image']).stat().st_size==x['bytes'] and hashlib.sha256((root/x['image']).read_bytes()).hexdigest()==x['sha256']
print('PASS RC20 current, RC19 rollback and six exact native screenshot hashes')
print('Checked relative references:' ,len(refs),'distinct external refs preserved:',len(external))
print('Errors',json.dumps(errors,ensure_ascii=False))
assert not errors,errors[:30]
