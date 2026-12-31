/* Native Chromium UI smoke with synthetic download transfers; actual SHA gate separate. */
const {chromium}=require('playwright'),fs=require('fs'),path=require('path'),http=require('http'),assert=require('assert/strict');
const root=process.cwd(),evidence=process.env.ASTRA_EVIDENCE||path.join(root,'website-evidence');
const rows=[],errors=[],posts=[],downloads=[];
fs.mkdirSync(evidence,{recursive:true});
const mime={'.html':'text/html; charset=utf-8','.css':'text/css; charset=utf-8','.js':'application/javascript','.json':'application/json','.png':'image/png','.webp':'image/webp','.jpg':'image/jpeg','.svg':'image/svg+xml','.md':'text/plain; charset=utf-8','.txt':'text/plain; charset=utf-8'};
const record=(name,detail={})=>{rows.push({name,status:'PASS',...detail});console.log('PASS',name)};
const current=JSON.parse(fs.readFileSync(path.join(root,'astra-os/data/releases.json'),'utf8')).releases.filter(x=>x.current);
assert.equal(current.length,2);
const linux=current.find(x=>x.platform==='Linux'),win=current.find(x=>x.platform==='Windows');
assert.equal(linux.id,'linux-rc20');
assert.equal(linux.download.sha256,'f0e65846512ab70cb577b56cd13472ce4a60e8a004374ec1ea0498712cfbab09');
assert.equal(linux.download.size_bytes,65325036);
assert.equal(linux.source.sha256,'ac7a08a9f4faf274fc993e180f139065215ae7d82650a4e810b21744c2863e7c');
assert.equal(linux.source.size_bytes,82414657);
assert.equal(win.download.sha256,'59b80bf449398298ba0035ef27c8c4a25eb7f8f68253e57eb6bbec66f29566d9');
assert(!JSON.parse(fs.readFileSync(path.join(root,'astra-os/data/releases.json'),'utf8')).releases.some(x=>x.id==='windows-rc4-111'));
const rc5data=JSON.parse(fs.readFileSync(path.join(root,'astra-os/data/releases.json'),'utf8')).releases.find(x=>x.id==='windows-rc5-111');
assert(!rc5data.featured&&!rc5data.current&&rc5data.status==='experimental');
const rc6data=JSON.parse(fs.readFileSync(path.join(root,'astra-os/data/releases.json'),'utf8')).releases.find(x=>x.id==='windows-rc6-111');
assert(!rc6data.featured&&!rc6data.current&&rc6data.status==='experimental');
const rc12data=JSON.parse(fs.readFileSync(path.join(root,'astra-os/data/releases.json'),'utf8')).releases.find(x=>x.id==='windows-rc12-111');assert.equal(rc12data.version,'1.1.1 RC12.6');assert(rc12data.featured&&!rc12data.current&&rc12data.status==='experimental');assert.equal(rc12data.download.sha256,'4d71fe57fee1d3860d64569ec1b8ab615f2a5fcae052ad7b79d308e6277e26a1');assert.equal(rc12data.download.size_bytes,370914576);
const rc11data=JSON.parse(fs.readFileSync(path.join(root,'astra-os/data/releases.json'),'utf8')).releases.find(x=>x.id==='windows-rc11-111');assert(!rc11data.featured&&!rc11data.current&&rc11data.status==='experimental');assert.equal(rc11data.download.sha256,'b56fc5090b786b9b9a96d6bc510c21b3bcde6747155aa371e0ce4cf1b2d4664b');assert.equal(rc11data.download.size_bytes,370746816);
const rc10data=JSON.parse(fs.readFileSync(path.join(root,'astra-os/data/releases.json'),'utf8')).releases.find(x=>x.id==='windows-rc10-111');assert(!rc10data.featured&&!rc10data.current&&rc10data.status==='experimental');assert.equal(rc10data.download.sha256,'8c826b5e2f1138475fe13f762e21faa8efd3c34fb02bf50e7a49434af9fd32f2');assert.equal(rc10data.download.size_bytes,368907738);
const rc9data=JSON.parse(fs.readFileSync(path.join(root,'astra-os/data/releases.json'),'utf8')).releases.find(x=>x.id==='windows-rc9-111');assert(!rc9data.featured&&!rc9data.current&&rc9data.status==='experimental');assert.equal(rc9data.download.sha256,'e0764916afc63ad5ab5b4ffbd3e36fbe4dbf91625e90715c29415b59f1b20815');assert.equal(rc9data.download.size_bytes,368896251);
const rc8data=JSON.parse(fs.readFileSync(path.join(root,'astra-os/data/releases.json'),'utf8')).releases.find(x=>x.id==='windows-rc8-111');assert(!rc8data.featured&&!rc8data.current&&rc8data.status==='experimental');assert.equal(rc8data.download.sha256,'2172d8a40d6e75623d4fab265fab85b14db091a66cef581f4277310f2e388167');assert.equal(rc8data.download.size_bytes,368853746);
const rc7data=JSON.parse(fs.readFileSync(path.join(root,'astra-os/data/releases.json'),'utf8')).releases.find(x=>x.id==='windows-rc7-111');assert(!rc7data.featured&&!rc7data.current&&rc7data.status==='experimental');assert.equal(rc7data.download.sha256,'850c0d038cfa7ed985f26164909d97ed962682d3792437748694c9807dc1b6e0');assert.equal(rc7data.download.size_bytes,368832694);
assert.equal(rc6data.download.sha256,'eb2f2727a03dd26076071552dac940a97df3f21db216d7da315559442df31bc6');assert.equal(rc6data.download.size_bytes,368793679);
assert.equal(rc5data.download.sha256,'6b76b30cff02718211af362e34dd750e15869b75297041bdb4463892ff27742a');
assert.equal(rc5data.download.size_bytes,366826545);


const files=Object.fromEntries(current.map(x=>[x.download.filename,Buffer.concat([Buffer.from(x.platform==='Windows'?'MZ':'!<'),Buffer.alloc(200000,88)])]));
const server=http.createServer((req,res)=>{
 let u;try{u=new URL(req.url,'http://127.0.0.1');}catch{res.writeHead(400);res.end();return}
 const name=decodeURIComponent(u.pathname).replace(/^\/+/,''),file=path.resolve(root,name);
 if(!file.startsWith(root+path.sep)){res.writeHead(403);res.end();return}
 const base=path.basename(file);
 if(files[base]&&name.startsWith('astra-os/downloads/')){
  downloads.push({name:base,started:Date.now()});let b=files[base];res.writeHead(200,{'Content-Type':'application/octet-stream','Content-Length':b.length,'Content-Disposition':'attachment; filename="'+base+'"'});
  let pos=0;const timer=setInterval(()=>{if(res.destroyed){clearInterval(timer);return}res.write(b.subarray(pos,pos+40000));pos+=40000;if(pos>=b.length){clearInterval(timer);res.end()}},170);
  res.on('close',()=>clearInterval(timer));return
 }
 let target=file;try{if(fs.statSync(target).isDirectory())target=path.join(target,'index.html');const buf=fs.readFileSync(target);res.writeHead(200,{'Content-Type':mime[path.extname(target)]||'application/octet-stream','Content-Length':buf.length});res.end(req.method==='HEAD'?undefined:buf)}catch{res.writeHead(404);res.end('Not found')}
});
const sleep=n=>new Promise(r=>setTimeout(r,n));
const metrics='https://astra-os-metrics.nikolay123d-astra.workers.dev';
const aggregate=[];
const submitButton='#agreement button[type=submit]';
async function isolate(context,base){
 // No unmocked requests outside the per-run HTTP server, including failed test cases.
 await context.route(/^https?:\/\//,route=>new URL(route.request().url()).origin===new URL(base).origin?route.continue():route.abort());
 await context.route(metrics+'/**',async route=>{
  const r=route.request();
  (r.url().startsWith(metrics+"/totals/")?aggregate:posts).push([r.method(),r.url().slice(metrics.length),r.postData(),r.headers().referer||null]);
  await route.fulfill({status:204,headers:{'Access-Control-Allow-Origin':'*'}});
 });
}
async function openGate(page,link,optIn=true){
 const terms=page.locator('#acceptTerms'),submit=page.locator(submitButton);
 const before=[downloads.length,posts.length,aggregate.length];
 await link.click();
 assert(await page.locator('#downloadDialog').isVisible());
 assert(await page.locator('#statsChoice').isVisible());
 assert(await terms.evaluate(el=>el.required&&!el.defaultChecked&&!el.checked));
 assert.equal(await page.locator('#allowStats').count(),0);
 async function blocked(){
  assert(await submit.isDisabled());
  await page.locator('#agreement').dispatchEvent('submit',{cancelable:true,bubbles:true});
  assert(await page.locator('#downloadDialog').isVisible());
  assert.deepEqual([downloads.length,posts.length,aggregate.length],before);
 }
 await blocked();
 const notice=page.locator('#readTotals');
 assert(await notice.evaluate(el=>el.required&&!el.defaultChecked&&!el.checked));
 await notice.check();await blocked();await notice.uncheck();
 await terms.check();await blocked();
 await notice.check();assert(await submit.isEnabled());
}
async function transfer(page,filename,metric){
 const n=aggregate.length,beforeOld=posts.length;
 const event=metric?page.waitForRequest(r=>r.method()==='POST'&&r.url()===metrics+metric,{timeout:5000}):null;
 const [download]=await Promise.all([page.waitForEvent('download'),page.locator(submitButton).click(),event]);
 assert.equal(download.suggestedFilename(),filename);
 assert(await download.path());
 await sleep(150);
 assert.deepEqual(aggregate.slice(n),metric?[['POST',metric,null,null]]:[]);assert.equal(posts.length,beforeOld);
 await page.locator('#astraDownloadStatus').getByRole('button',{name:'Закрыть',exact:true}).click();
}

(async()=>{
 await new Promise(r=>server.listen(0,'127.0.0.1',r));const base='http://127.0.0.1:'+server.address().port+'/astra-os/';
 let browser;
 try{
  browser=await chromium.launch({executablePath:process.env.ASTRA_TEST_CHROMIUM||undefined,headless:true,chromiumSandbox:true,args:['--disable-dev-shm-usage']});
  let context=await browser.newContext({serviceWorkers:'block',acceptDownloads:true,viewport:{width:390,height:844},reducedMotion:'reduce'});
   await isolate(context,base);
  await context.route('https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc1/AstraOS-1.1.1-rc1-Windows-x64.exe',async route=>await route.fulfill({status:200,headers:{'Content-Type':'application/octet-stream','Content-Disposition':'attachment; filename=AstraOS-1.1.1-rc1-Windows-x64.exe'},body:Buffer.from('MZ synthetic test download')}));
  await context.route('https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc2/AstraOS-1.1.1-rc2-Windows-x64.exe',async route=>await route.fulfill({status:200,headers:{'Content-Type':'application/octet-stream','Content-Disposition':'attachment; filename=AstraOS-1.1.1-rc2-Windows-x64.exe'},body:Buffer.from('MZ synthetic test download')}));
  await context.route('https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc5/AstraOS-1.1.1-rc5-Windows-x64.exe',async route=>await route.fulfill({status:200,headers:{'Content-Type':'application/octet-stream','Content-Disposition':'attachment; filename=AstraOS-1.1.1-rc5-Windows-x64.exe'},body:Buffer.from('MZ synthetic test download')}));
  await context.route('https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc6/AstraOS-1.1.1-rc6-Windows-x64.exe',async route=>await route.fulfill({status:200,headers:{'Content-Type':'application/octet-stream','Content-Disposition':'attachment; filename=AstraOS-1.1.1-rc6-Windows-x64.exe'},body:Buffer.from('MZ synthetic test download')}));
  await context.route('https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc7/AstraOS-1.1.1-rc7-Windows-x64.exe',async route=>await route.fulfill({status:200,headers:{'Content-Type':'application/octet-stream','Content-Disposition':'attachment; filename=AstraOS-1.1.1-rc7-Windows-x64.exe'},body:Buffer.from('MZ synthetic test download')}));
  await context.route('https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc8/AstraOS-1.1.1-rc8-Windows-x64.exe',async route=>await route.fulfill({status:200,headers:{'Content-Type':'application/octet-stream','Content-Disposition':'attachment; filename=AstraOS-1.1.1-rc8-Windows-x64.exe'},body:Buffer.from('MZ synthetic test download')}));
  await context.route('https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc9/AstraOS-1.1.1-rc9-Windows-x64.exe',async route=>await route.fulfill({status:200,headers:{'Content-Type':'application/octet-stream','Content-Disposition':'attachment; filename=AstraOS-1.1.1-rc9-Windows-x64.exe'},body:Buffer.from('MZ synthetic test download')}));
  await context.route('https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc10/AstraOS-1.1.1-rc10-Windows-x64.exe',async route=>await route.fulfill({status:200,headers:{'Content-Type':'application/octet-stream','Content-Disposition':'attachment; filename=AstraOS-1.1.1-rc10-Windows-x64.exe'},body:Buffer.from('MZ synthetic test download')}));
  await context.route('https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc11/AstraOS-1.1.1-rc11-Windows-x64.exe',async route=>await route.fulfill({status:200,headers:{'Content-Type':'application/octet-stream','Content-Disposition':'attachment; filename=AstraOS-1.1.1-rc11-Windows-x64.exe'},body:Buffer.from('MZ synthetic test download')}));
  await context.route('https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc12.6/AstraOS-1.1.1-rc12.6-Windows-x64.exe',async route=>await route.fulfill({status:200,headers:{'Content-Type':'application/octet-stream','Content-Disposition':'attachment; filename=AstraOS-1.1.1-rc12.6-Windows-x64.exe'},body:Buffer.from('MZ synthetic test download')}));
  let p=await context.newPage();p.on('pageerror',e=>errors.push(String(e)));
  await p.goto('chrome://sandbox');const sandbox=await p.locator('body').innerText();fs.writeFileSync(path.join(evidence,'sandbox.txt'),sandbox);if(process.platform==='linux'){
   assert(/adequately sandboxed/i.test(sandbox)&&/Seccomp-BPF sandbox\s*Yes/i.test(sandbox));record('runtime Chromium Linux sandbox');
  }else{assert(sandbox.trim().length);record('Chromium sandbox information captured',{platform:process.platform,linuxSeccompCheck:'not applicable'})}
  for(const width of [320,360,390,412,430,768,1024,1366,1920]){
   await p.setViewportSize({width,height:width<600?844:1000});await p.goto(base,{waitUntil:'domcontentloaded'});
   await p.waitForFunction(()=>document.querySelectorAll('#releaseGrid .download-card').length===2&&document.querySelectorAll('#dots button').length===8);
   await p.locator('body').evaluate(async el=>{for(const img of document.images)if(img.loading==='lazy')img.loading='eager';await Promise.allSettled([...document.images].map(x=>x.decode()))});
   const d=await p.evaluate(()=>({w:innerWidth,scroll:document.documentElement.scrollWidth,heights:[...document.querySelectorAll('main>section')].map(e=>[e.id,Math.round(e.getBoundingClientRect().height)]),broken:[...document.images].filter(x=>x.complete&&x.naturalWidth===0).map(x=>x.src)}));
   assert.equal(d.heights.length,6);if(width>=360&&width<=430){const actions=await p.locator('#download .btn.primary:visible').evaluateAll(nodes=>nodes.map(x=>Math.round(x.getBoundingClientRect().height)));assert(actions.length===2&&actions.every(x=>x>=44),JSON.stringify(actions));await p.locator('#download').screenshot({path:path.join(evidence,'download-'+width+'.png')})}if(width>=360&&width<=430)assert(d.heights.every(x=>x[1]<=844),JSON.stringify(d));assert(d.scroll<=width+1,JSON.stringify(d));assert(!d.broken.length,d.broken.join(','));record('six sections, width '+width,d);
   if(width===390){await p.screenshot({path:path.join(evidence,'home-390.png')});for(const [i,id] of ['home','work','features','models','download','guide'].entries()){await p.locator('#'+id).screenshot({path:path.join(evidence,'phone-'+(i+1)+'-'+id+'.png')})}await p.evaluate(()=>window.scrollTo(0,0));await p.screenshot({path:path.join(evidence,'full-390.png'),fullPage:true})}
   if(width===1366){await p.screenshot({path:path.join(evidence,'home-1366.png')});await p.screenshot({path:path.join(evidence,'full-1366.png'),fullPage:true})}
  }
  await p.setViewportSize({width:390,height:844});await p.goto(base);await p.waitForFunction(()=>document.querySelectorAll('#dots button').length===8);
  await p.locator('#menuToggle').click();assert.equal(await p.locator('#menuToggle').getAttribute('aria-expanded'),'true');await p.locator('#menu a[href="#models"]').click();assert.equal(await p.locator('#menuToggle').getAttribute('aria-expanded'),'false');assert.equal(await p.evaluate(()=>location.hash),'#models');record('mobile menu, direct section anchor');assert.equal(await p.locator('.hero-dock a').count(),4);await p.locator('.hero-dock a[href="#models"]').click();assert.equal(await p.evaluate(()=>location.hash),'#models');record('hero quick actions dock');
  let first=await p.locator('#shot').getAttribute('src');await p.locator('#next').click();assert.notEqual(await p.locator('#shot').getAttribute('src'),first);await p.locator('#prev').click();assert.equal(await p.locator('#shot').getAttribute('src'),first);await p.locator('#dots button').nth(7).click();assert((await p.locator('#shotTitle').innerText()).includes('Память'));assert.equal(await p.locator('#shotVersion').innerText(),'1.1.0 RC20');await p.locator('#next').focus();await p.keyboard.press('ArrowLeft');assert((await p.locator('#shotTitle').innerText()).includes('Планировщик'));const dots=await p.locator("#dots button").evaluateAll(nodes=>nodes.map(x=>[x.getBoundingClientRect().width,x.getBoundingClientRect().height]));assert.equal(dots.length,8);assert(dots.every(([w,h])=>w>=24&&h>=24),JSON.stringify(dots));record('gallery dots, arrow, keyboard and 24px touch targets');
  await p.locator('.showcase').evaluate(e=>{e.dispatchEvent(new TouchEvent('touchstart',{bubbles:true,changedTouches:[new Touch({identifier:1,target:e,screenX:270})]}));e.dispatchEvent(new TouchEvent('touchend',{bubbles:true,changedTouches:[new Touch({identifier:1,target:e,screenX:100})]}))});assert((await p.locator('#shotTitle').innerText()).includes('Память'));record('gallery simulated touch swipe');
  await p.locator('[data-mode=cloud]').click();assert((await p.locator('#modeTitle').innerText()).includes('Облачный'));await p.locator('#models details summary').click();assert((await p.locator('#requirements').innerText()).includes('4 ГБ'));await p.locator('[data-mode=local]').click();assert((await p.locator('#requirements').innerText()).includes('16 ГБ'));await p.locator('#models details summary').click();record('model tabs and folded requirements');
  assert.equal(await p.locator('#features .feature').count(),4);assert.equal(await p.locator('#guide .steps li').count(),3);assert.equal(await p.locator('#guide .fold').count(),4);assert((await p.locator('#guide').innerText()).includes('Как улучшить распознавание в Windows RC12.6?'));assert((await p.locator('#guide').innerText()).includes('Почему Windows предупреждает?'));await p.locator('#guide details summary').first().click();assert(await p.locator('#guide details[open]').count());record('4 feature cards, 3 quick-start steps and 4 FAQ incl RC12');
  assert.deepEqual(posts,[],'no public requests for analytics or counts');
  for(const [location,os] of [['hero','win'],['hero','linux'],['card','win'],['card','linux']]){
   const link=location==='hero'?p.locator(os==='win'?'#heroWin':'#heroLinux'):p.locator('#releaseGrid a.btn.primary[data-os='+os+']:visible').first();
   if(location==='card')assert((await link.boundingBox()).height>=44);
   await openGate(p,link);
   const detail=await p.locator('#statsChoice').innerText();
   if(os==='win'){
    assert.equal(await link.getAttribute('data-experimental'),'true');
    assert((await p.locator('#chosenBuild').innerText()).includes('RC12.6'));
    const caveat=await p.locator('#gateInfo').innerText();
    for(const text of [/некоммерческ/i,/Silero CC BY-NC 4\.0/,/без цифровой подписи/,/микрофон/i,/чистая установка/,/длительная стабильность/,/не подтверждены/])assert.match(caveat,text);
    assert.match(caveat,/До первого входа нужно разрешить поиск в интернете и управление ПК/);assert.match(caveat,/Для входа без этих разрешений выберите RC7/);assert.match(caveat,/В RC11 Opera проверялась на тестовой странице. Для RC12.6 проверка Opera не подтверждена/);
    assert.match(detail,/запрос/i);assert.match(detail,/не подтверждает получение/);
    await transfer(p,rc12data.download.filename,'/totals/win-rc12');
   }else{
    assert.match(detail,/получени/i);
    await transfer(p,linux.download.filename,'/totals/linux-rc20');
   }
   record(location+' '+os+' terms, totals notice, count only, synthetic '+(os==='win'?'RC12 request':'DEB request'));
  }
  for(const [link,release] of [[p.locator('#heroWin'),rc12data],[p.locator('#heroLinux'),linux]]){
   await openGate(p,link,false);
   if(release.id==='windows-rc12-111')await p.locator('#downloadDialog').screenshot({path:path.join(evidence,'rc12-download-consent-390.png')});
   await transfer(p,release.download.filename,release.platform==='Windows'?'/totals/win-rc'+release.version.match(/RC(\d+)/)[1]:'/totals/linux-rc20');
   record(release.id+' terms and notice, no IP events');
  }
  const winCard=p.locator('#windows-rc12');
  assert.match(await winCard.innerText(),/Первый вход требует оба доступа/);assert.match(await winCard.innerText(),/Не согласны — RC7/);assert(!(await winCard.locator('.release-notes').getAttribute('open')));await winCard.locator('.release-notes>summary').click();assert.match(await winCard.innerText(),/В RC11 Opera и Chrome проверялись на тестовой странице. Для RC12.6 проверка браузеров и физического микрофона не подтверждена/);const voiceFaq=p.locator('#guide details').filter({hasText:'Как улучшить распознавание в Windows RC12.6?'});await voiceFaq.locator('summary').click();assert.match(await voiceFaq.innerText(),/без приветствия/);await voiceFaq.locator('summary').click();record('RC12 first-run joint permission requirement and RC7 alternative disclosed before download');
  assert.match(await winCard.innerText(),/источники по ссылкам/);assert.match(await winCard.innerText(),/озвучки ответов в чате/);
  assert.match(await winCard.innerText(),/продолжить сохранённые главы/);assert.match(await winCard.innerText(),/найти фото по теме/);assert.match(await winCard.innerText(),/помечен как неподтверждённый/);assert.match(await winCard.innerText(),/Раздел «Модели» можно открыть во время ответа/);assert.match(await winCard.innerText(),/Проверить и сохранить/);assert((await winCard.locator('time').innerText()).includes("Обновлено 31.12.2026 в 23:53:35 · Прага"));assert.match(await winCard.innerText(),/структуру документа/);assert.match(await winCard.innerText(),/полноту перед экспортом/);assert.match(await winCard.innerText(),/доступность источников до подготовки ответа/);await winCard.locator('.release-notes>summary').click();
  const proof=winCard.locator(':scope > .release-proof-row details.fold');
  await proof.locator('summary').click();assert.equal(await proof.locator('code').innerText(),rc12data.download.sha256);record('RC12 SHA-256 disclosure');
  const previous=winCard.locator('.previous-rcs > summary');
  await previous.click();
  for(const [id,release] of [['RC11',rc11data],['RC10',rc10data],['RC9',rc9data],['RC8',rc8data],['RC7',rc7data]]){
   const link=winCard.locator('.previous-rcs a[data-rollback='+id+']');
   assert((await link.boundingBox()).height>=44);
   await openGate(p,link);
   assert((await p.locator('#chosenBuild').innerText()).includes(id));
   assert((await p.locator('#statsChoice').innerText()).includes(id));
   await transfer(p,release.download.filename,'/totals/win-'+id.toLowerCase());
   await openGate(p,link,false);await transfer(p,release.download.filename,release.platform==='Windows'?'/totals/win-rc'+release.version.match(/RC(\d+)/)[1]:'/totals/linux-rc20');record(id+' rollback repeat count only');
   record(id+' rollback and private event policy');
  }
  await previous.click();
  const beta=winCard.locator('.win-rollback:not(.previous-rcs)');
  await beta.locator(':scope > summary').click();
  await openGate(p,beta.locator('a[data-os=win]'));
  await transfer(p,win.download.filename,'/totals/win-beta');
  await openGate(p,beta.locator('a[data-os=win]'),false);
  await transfer(p,win.download.filename,'/totals/win-beta');record('Windows beta terms and notice, no IP events');
  record('Windows beta request separate from RC12 requests');
  for(const flag of ['globalPrivacyControl','doNotTrack']){
   const priv=await context.newPage();
   await priv.addInitScript(key=>Object.defineProperty(navigator,key,{get:()=>key==='doNotTrack'?'1':true}),flag);
   await priv.goto(base);await priv.waitForSelector('#heroWin[data-experimental=true]');
   await openGate(priv,priv.locator('#heroWin'));
   assert.match(await priv.locator('#statsChoice').innerText(),/не отправ/i);
   assert.equal(await priv.locator('#allowStats').count(),0);
   await transfer(priv,rc12data.download.filename,null);
   await priv.close();record(flag+' preserves mandatory terms and suppresses RC12 metrics');
  }
  // Nonfeatured candidate uses the exact local fixture manifest; no external action.
  const fallback=await context.newPage();
  const beforeFallback=posts.length;
  await fallback.route('**/data/releases.json*',route=>{const d=JSON.parse(fs.readFileSync(path.join(root,'astra-os/data/releases.json'),'utf8'));d.releases.find(x=>x.id==='windows-rc12-111').featured=false;return route.fulfill({status:200,contentType:'application/json',body:JSON.stringify(d)})});
  await fallback.goto(base);await fallback.locator('#windows-rc12').waitFor();
  assert.equal(await fallback.locator('.hero-win-preview').getAttribute('href'),'#windows-rc12');
  await fallback.locator('.hero-win-preview').click();assert.equal(await fallback.evaluate(()=>location.hash),'#windows-rc12');
  assert.equal(posts.length,beforeFallback);await fallback.close();record('RC12 nonfeatured fallback anchor points to actual candidate');
  // Dedicated pages, no actual public analytics or downloads.
  for(const pageName of ['docs','tests','gallery','archive']){for(const width of [360,390,430,1366]){await p.setViewportSize({width,height:844});await p.goto(base+pageName+'/',{waitUntil:'domcontentloaded'});if(pageName==='docs')await p.waitForFunction(()=>document.querySelectorAll('#faq-list details').length>=1||document.querySelectorAll('#features-help details').length>=1);if(pageName==='tests')await p.waitForFunction(()=>document.querySelectorAll('#run-list .run').length>=1);if(pageName==='gallery')await p.waitForFunction(()=>document.querySelectorAll('#thumbs button').length===3);if(pageName==='archive')await p.waitForFunction(()=>document.querySelector('#releaseList')?.children.length>=1);
   const d=await p.evaluate(()=>({w:innerWidth,scroll:document.documentElement.scrollWidth}));assert(d.scroll<=width+1,pageName+' '+JSON.stringify(d));record(pageName+' width '+width,d);if(width===390)await p.screenshot({path:path.join(evidence,pageName+'-390.png'),fullPage:true})
  }}
  await p.setViewportSize({width:390,height:844});await p.goto(base+'docs/#voice');await p.locator('#panel-voice').waitFor({state:'visible'});await p.waitForFunction(()=>document.documentElement.dataset.docsReady==='true');assert(await p.locator('#tab-voice').getAttribute('aria-selected')==='true');await p.locator('#tab-faq').click();await p.locator('#faq-search').fill('браузер');assert(await p.locator('#faq-list').innerText());await p.locator('#faq-search').fill('QQQQQQQNotFound');assert(!(await p.locator('#faq-list details').count()));record('docs deep links, accessible tabs and FAQ search');
  await p.goto(base+'tests/');await p.waitForFunction(()=>document.querySelectorAll('#run-list .run').length===5);assert.equal(await p.locator('#run-list .run[open]').count(),0);await p.locator('#version-tabs button').filter({hasText:'Win RC1'}).click();assert((await p.locator('#run-list').innerText()).includes('ОТЧЁТ CODEX'));await p.locator('#run-list .run summary').first().click();assert.equal(await p.locator('#run-list .run[open]').count(),1);await p.locator('#more-runs').click();assert((await p.locator('#run-list .run').count())>5);record('tests version-first RC1, disclosure and pagination');await p.locator('#version-tabs button').filter({hasText:'Win RC6'}).click();assert((await p.locator('#run-list').innerText()).includes('ОТЧЁТ CODEX'));await p.locator('#more-runs').click();assert((await p.locator('#run-list').innerText()).includes('FAIL · ОТЧЁТ CODEX'));record('Windows RC6 scoped publisher evidence and known 3D failure visible');await p.locator('#version-tabs button').filter({hasText:'Win RC7'}).click();assert((await p.locator('#run-list').innerText()).includes('16/20'));await p.locator('#more-runs').click();await p.locator('#more-runs').click();assert((await p.locator('#run-list').innerText()).includes('NOT TESTED · ОТЧЁТ CODEX'));assert((await p.locator('#run-list').innerText()).includes('Opera'));record('Windows RC7 measured STT and NOT TESTED scope visible');await p.locator('#version-tabs button[data-version="1.1.0 RC20"]').click();for(let i=0;i<5;i++){if(await p.locator('#more-runs').isVisible())await p.locator('#more-runs').click();}const rc20results=await p.locator('#run-list').innerText();assert(rc20results.includes('13/16'));assert(rc20results.includes('PARTIAL'));assert(rc20results.includes('Качественная проверка идентичности'));assert(rc20results.includes('FAIL'));assert(rc20results.includes('NOT TESTED'));record('Linux RC20 partial GigaAM, identity FAIL and explicit NOT TESTED visible');
  await p.goto(base+'gallery/');await p.waitForFunction(()=>document.querySelectorAll('#thumbs button').length===3);assert.equal(await p.locator('#proof').getAttribute('open'),null);const count1=await p.locator('#counter').innerText();await p.locator('#next').click();assert.notEqual(await p.locator('#counter').innerText(),count1);await p.locator('#pageNext').click();assert((await p.locator('#counter').innerText()).startsWith('4 /'));await p.locator('#subjects button[data-subject=browser]').click();assert.equal(await p.locator('#subjects button[data-subject=browser]').getAttribute('aria-pressed'),'true');await p.locator('#allSubjects').click();await p.locator('.advanced summary').click();await p.selectOption('#platform','win');assert(await p.locator('#shotVersion').innerText());await p.selectOption('#platform','all');await p.selectOption('#category','concept');assert(await p.locator('#statusBadge').innerText());await p.selectOption('#category','all');await p.locator('#fullscreen').click();assert(await p.locator('#fullDialog').isVisible());await p.locator('#fullClose').click();assert(!(await p.locator('#fullDialog').isVisible()));await p.locator('#proof summary').click();assert(await p.locator('#proofContent a').count()>0);record('gallery filters, pagination, original evidence');
  await p.goto(base+'archive/');await p.waitForFunction(()=>document.querySelector('#releaseList')?.children.length>=1);await p.locator('[data-platform=Windows]').click();assert((await p.locator('#releaseList').innerText()).includes('1.1.1 RC1'));assert((await p.locator('#releaseList').innerText()).includes('1.1.1 RC2'));assert((await p.locator('#releaseList').innerText()).includes('1.1.1 RC5'));assert((await p.locator('#releaseList').innerText()).includes('1.1.1 RC6'));for(const id of ['RC7','RC8','RC9','RC10','RC11','RC12.6'])assert((await p.locator('#releaseList').innerText()).includes('1.1.1 '+id));assert((await p.locator('#releaseList a').evaluateAll(a=>a.map(x=>x.href))).includes('https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc1'));assert(!(await p.locator('#acceptArchive').isChecked()));const archivedRC1=p.locator('#releaseList details.release').filter({has:p.locator('summary strong').filter({hasText:/^1[.]1[.]1 RC1$/})});assert.equal(await archivedRC1.count(),1);assert.equal(await archivedRC1.locator('button[data-download]').count(),0);assert.equal(await p.locator('#releaseList details[open]').count(),0);await p.locator('[data-platform=Linux]').click();assert((await p.locator('#releaseList').innerText()).includes('RC18'));assert((await p.locator('#releaseList').innerText()).includes('RC19'));assert((await p.locator('#releaseList').innerText()).includes('RC20'));record('archive current and experimental versions, closed detail, consent');
  const beforeArchive=posts.length;
  await p.goto(base+'archive/#acceptArchive');
  await p.waitForSelector('#releaseList details.release');
  const consent=p.locator('#acceptArchive'),buttons=p.locator('button[data-download]');
  assert(await consent.evaluate(el=>document.activeElement===el&&el.required&&!el.checked));
  assert.equal(await p.locator('#statsArchive').count(),0);
  assert(await buttons.count()>0);
  assert(await buttons.evaluateAll(list=>list.every(b=>b.disabled)));
  await consent.check();
  assert(await buttons.evaluateAll(list=>list.every(b=>b.disabled)));
  await p.locator('#readArchive').check();
  const asset=p.locator('button[data-download$="'+linux.download.filename+'"]').first();
  assert(await asset.isEnabled());
  await asset.evaluate(el=>{el.closest('details').open=true});
  const [archived]=await Promise.all([p.waitForEvent('download'),asset.click()]);
  assert.equal(archived.suggestedFilename(),linux.download.filename);assert(await archived.path());
  assert(!(await consent.isChecked()));
  assert(!(await p.locator('#readArchive').isChecked()));
  assert(await buttons.evaluateAll(list=>list.every(b=>b.disabled)));
  assert.equal(posts.length,beforeArchive);
  record('archive focus, mandatory terms and notice, reset after transfer, no metric');
  assert.deepEqual(aggregate,["win-rc12","linux-rc20","win-rc12","linux-rc20","win-rc12","linux-rc20","win-rc11","win-rc11","win-rc10","win-rc10","win-rc9","win-rc9","win-rc8","win-rc8","win-rc7","win-rc7","win-beta","win-beta"].map(k=>["POST","/totals/"+k,null,null]));
  assert.deepEqual(posts,[],'no legacy IP-related events');
  await p.setViewportSize({width:320,height:780});
  await p.goto(base+'admin/');
  assert(await p.locator('#stats input[type=password]').isVisible());
  for(const id of ['winTotal','linuxTotal','win-rc12','win-rc11','win-rc10','win-rc9','win-rc8','win-rc7','win-beta','linux-rc20'])assert.equal((await p.locator('#'+id).innerText()).trim(),'—');
  assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
  assert.equal(posts.length,beforeArchive);
  record('private counts remain empty before admin login, 320px layout');
  // Synthetic response only, never actual admin key or data.
  const keys=['win-rc12','win-rc11','win-rc10','win-rc9','win-rc8','win-rc7','win-beta','linux-rc20'];
  const totals=Object.fromEntries(keys.map((k,i)=>[k,i+1]));let response={day:'2026-12-30',totals};let code=200;
  await p.route(metrics+'/stats',async route=>{
   if(route.request().method()==='OPTIONS')return route.fulfill({status:204,headers:{'Access-Control-Allow-Origin':'*','Access-Control-Allow-Methods':'POST, OPTIONS','Access-Control-Allow-Headers':'authorization'}});
   assert.equal(route.request().headers().authorization,'Bearer synthetic-test-key');
   await route.fulfill({status:code,headers:{'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'authorization','Content-Type':'application/json'},body:JSON.stringify(response)});
  });
  async function adminSubmit(){await p.locator('#token').fill('synthetic-test-key');await p.locator('#stats button').click();await p.waitForFunction(()=>['ok','error'].includes(document.querySelector('#status').dataset.state));assert.equal(await p.locator('#token').inputValue(),'')}
  await adminSubmit();assert.equal(await p.locator('#winTotal').innerText(),'28');assert.equal(await p.locator('#linuxTotal').innerText(),'8');assert.equal(await p.locator('#win-rc12').innerText(),'1');assert.equal(await p.locator('#rc12Unique').count(),0);record('admin synthetic aggregate totals only');
  delete totals['win-rc11'];await adminSubmit();assert.equal(await p.locator('#winTotal').innerText(),'—');assert.equal(await p.locator('#linuxTotal').innerText(),'8');record('missing counters do not create a false zero');
  code=401;await adminSubmit();assert.equal(await p.locator('#win-rc12').innerText(),'—');assert.match(await p.locator('#status').innerText(),/ключ/);record('admin auth refusal clears metrics');
  assert.equal(errors.length,0,errors.join('\n'));record('zero JavaScript page errors');
  fs.writeFileSync(path.join(evidence,'home-v3-results.json'),JSON.stringify({passed:true,scope:'actual Chromium sandbox, local synthetic downloads; exact binary hashes checked separately',rows,errors},null,2));
 }catch(e){fs.writeFileSync(path.join(evidence,'home-v3-results.json'),JSON.stringify({passed:false,rows,errors,error:String(e.stack||e)},null,2));throw e}finally{await browser?.close();server.close()}
})().catch(e=>{console.error(e);process.exit(1)});
