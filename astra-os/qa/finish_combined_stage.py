from pathlib import Path
p=Path('astra-os/qa/check_site_links.py');s=p.read_text()
old="candidate['status']=='experimental'";assert s.count(old)==1;s=s.replace(old,"candidate['status']=='archived'")
s=s.replace("if x.get('id','').startswith('win111-rc1-'):","if x.get('id','').startswith(('win111-rc1-','win111-rc2-')):")
s=s.replace("PASS experimental Windows RC1 metadata and exact public screenshot bytes","PASS archived Windows RC1 and exact public RC1/RC2 screenshot bytes")
s=s.replace("print('Checked relative references:'",'''rc2=next(r for r in json.loads((root/'data/releases.json').read_text())['releases'] if r['id']=='windows-rc2-111')
assert not rc2['current'] and rc2['status']=='experimental' and rc2['download']['size_bytes']==362138905 and rc2['download']['sha256']=='c77f555226ee19f22bbbd1335addd29cfc3015c4bb9fa61f337736cf88338162'
assert rc2['source']['size_bytes']==15862372 and rc2['source']['sha256']=='5edd9c7c64c4678ff0ae21ee0af2a213aa9cdb14937b2219e05aa2979844fe34'
assert rc2['extras'][0]['size_bytes']==8014316 and rc2['extras'][0]['sha256']=='9514caf9e7965c3d61a0afed51d0486881192364a47cb841e439d810d5e63537'
print('PASS experimental Windows RC2 exact checked metadata, source and evidence')
print('Checked relative references:' ''')
p.write_text(s)
# Preserve archive release page as access path, don't turn archived non-commercial RC1 into ordinary download.
p=Path('astra-os/archive/archive.js');s=p.read_text()
old='put(a.body,assetCard(r.download,"Установщик",st!=="experimental"));put(a.body,assetCard(r.source,"Исходники",st!=="experimental"));for(const e of r.extras||[])put(a.body,assetCard(e,"Дополнительный материал",st!=="experimental"));if(st==="experimental"&&r.download)'
new='const allow=st!=="experimental"&&r.id!=="windows-rc1-111";put(a.body,assetCard(r.download,"Установщик",allow));put(a.body,assetCard(r.source,"Исходники",allow));for(const e of r.extras||[])put(a.body,assetCard(e,"Дополнительный материал",allow));if(!allow&&r.download)'
assert s.count(old)==1;s=s.replace(old,new);p.write_text(s)
# Narrow CSS only, keep all current user-account styles intact.
p=Path('astra-os/home-v3.css');s=p.read_text();extra=Path('astra-os/qa/compact_downloads_rc18.css').read_text();assert extra not in s;p.write_text(s+'\n'+extra)
