from pathlib import Path
p=Path("astra-os/qa/test_home_v3.cjs")
s=p.read_text()
old="assert((await p.locator('#releaseList').innerText()).includes('RC18'));"
assert s.count(old)==1
s=s.replace(old,old+"assert((await p.locator('#releaseList').innerText()).includes('RC19'));")
old="assert.equal(current.length,2);"
assert s.count(old)==1
s=s.replace(old,old+"""
const linux=current.find(x=>x.platform==='Linux'),win=current.find(x=>x.platform==='Windows');
assert.equal(linux.id,'linux-rc19');
assert.equal(linux.download.sha256,'d8a4207768b41b4d0130fa36efe4d8882af150d61352e459757d3e5c4d5cc44b');
assert.equal(linux.download.size_bytes,65304336);
assert.equal(linux.source.sha256,'3c48b2251f31bff73a91b3604e01f0fe0d368015088695db17fecc9eb3745ed1');
assert.equal(linux.source.size_bytes,82365771);
assert.equal(win.download.sha256,'59b80bf449398298ba0035ef27c8c4a25eb7f8f68253e57eb6bbec66f29566d9');
assert(!JSON.parse(fs.readFileSync(path.join(root,'astra-os/data/releases.json'),'utf8')).releases.some(x=>x.id==='windows-rc4-111'));
""")
# Existing QA predates the owner's RC5 featured panel. Exercise the exact
# live card/hero, retain beta rollover and RC2 archive evidence.
old="  let p=await context.newPage();"
assert s.count(old)==1
s=s.replace(old,"  await context.route('https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc5/AstraOS-1.1.1-rc5-Windows-x64.exe',async route=>await route.fulfill({status:200,headers:{'Content-Type':'application/octet-stream','Content-Disposition':'attachment; filename=AstraOS-1.1.1-rc5-Windows-x64.exe'},body:Buffer.from('MZ synthetic test download')}));\n"+old)
old="p.locator('#download .btn.primary,#windows-rc2 .win-rc-button').evaluateAll(nodes=>nodes.map(x=>Math.round(x.getBoundingClientRect().height)));assert(actions.length===3&&actions.every(x=>x>=44)"
assert s.count(old)==1
s=s.replace(old,"p.locator('#download .btn.primary:visible').evaluateAll(nodes=>nodes.map(x=>Math.round(x.getBoundingClientRect().height)));assert(actions.length===2&&actions.every(x=>x>=44)")
old="const a=p.locator('#releaseGrid a[data-os='+os+']').first();"
assert s.count(old)==1
s=s.replace(old,"const a=p.locator('#releaseGrid a.btn.primary[data-os='+os+']:visible').first();")
old="await p.locator('#windows-rc2 a[data-experimental=true]').click()"
assert s.count(old)==1
s=s.replace(old,"await p.locator('#windows-rc5 a[data-experimental=true]').click()")
s=s.replace("includes('RC2'));assert(!(await p.locator('#statsChoice')","includes('RC5'));assert(!(await p.locator('#statsChoice')")
s=s.replace("const [rc2]=await Promise.all","const [rc5]=await Promise.all").replace("assert.equal(rc2.suggestedFilename(),'AstraOS-1.1.1-rc2-Windows-x64.exe');await rc2.path()","assert.equal(rc5.suggestedFilename(),'AstraOS-1.1.1-rc5-Windows-x64.exe');await rc5.path()").replace("separate Windows RC2 direct GitHub gate","featured Windows RC5 direct GitHub gate")
old="record('featured Windows RC5 direct GitHub gate, synthetic transfer, no analytics');"
assert s.count(old)==1
s=s.replace(old,old+"""
  await p.locator('#windows-rc5 .win-rollback summary').first().click();const beta=p.locator('#windows-rc5 .win-rollback a[data-os=win]');assert(await beta.isVisible());assert((await beta.boundingBox()).height>=44);await beta.click();assert(!(await p.locator('#acceptTerms').isChecked()));assert(!(await p.locator('#allowStats').isChecked()));await p.locator('#acceptTerms').check();const previousPosts=posts.length;const [rollback]=await Promise.all([p.waitForEvent('download'),p.locator('#agreement button[type=submit]').click()]);assert.equal(rollback.suggestedFilename(),win.download.filename);await rollback.path();assert.equal(posts.length,previousPosts);record('Windows beta rollback preserves explicit consent and opt-out');
""")
old="includes('1.1.1 RC2'));assert((await p.locator('#releaseList a')"
assert s.count(old)==1
s=s.replace(old,"includes('1.1.1 RC2'));assert((await p.locator('#releaseList').innerText()).includes('1.1.1 RC5'));assert((await p.locator('#releaseList a')")
old="assert(!JSON.parse(fs.readFileSync(path.join(root,'astra-os/data/releases.json'),'utf8')).releases.some(x=>x.id==='windows-rc4-111'));"
assert s.count(old)==1
s=s.replace(old,old+"""
const rc5data=JSON.parse(fs.readFileSync(path.join(root,'astra-os/data/releases.json'),'utf8')).releases.find(x=>x.id==='windows-rc5-111');
assert(rc5data.featured&&!rc5data.current&&rc5data.status==='experimental');
assert.equal(rc5data.download.sha256,'6b76b30cff02718211af362e34dd750e15869b75297041bdb4463892ff27742a');
assert.equal(rc5data.download.size_bytes,366826545);
""")
old="assert.equal(await p.locator('#guide .fold').count(),3);"
assert s.count(old)==1
s=s.replace(old,"assert.equal(await p.locator('#guide .fold').count(),4);assert((await p.locator('#guide').innerText()).includes('Как улучшить распознавание в Windows RC5?'));assert((await p.locator('#guide').innerText()).includes('Почему Windows предупреждает?'));")
s=s.replace("4 feature cards and 3 quick-start steps/FAQ","4 feature cards, 3 quick-start steps and 4 FAQ incl RC5")
p.write_text(s)
