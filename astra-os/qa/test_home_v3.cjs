/* Native Chromium UI smoke with synthetic download transfers; actual SHA gate separate. */
const {chromium}=require('playwright'),fs=require('fs'),path=require('path'),http=require('http'),assert=require('assert/strict');
const root=process.cwd(),evidence=process.env.ASTRA_EVIDENCE||path.join(root,'website-evidence');
const rows=[],errors=[],posts=[],downloads=[];
fs.mkdirSync(evidence,{recursive:true});
const mime={'.html':'text/html; charset=utf-8','.css':'text/css; charset=utf-8','.js':'application/javascript','.json':'application/json','.png':'image/png','.webp':'image/webp','.jpg':'image/jpeg','.svg':'image/svg+xml','.md':'text/plain; charset=utf-8','.txt':'text/plain; charset=utf-8'};
const record=(name,detail={})=>{rows.push({name,status:'PASS',...detail});console.log('PASS',name)};
const current=JSON.parse(fs.readFileSync(path.join(root,'astra-os/data/releases.json'),'utf8')).releases.filter(x=>x.current);
assert.equal(current.length,2);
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
(async()=>{
 await new Promise(r=>server.listen(0,'127.0.0.1',r));const base='http://127.0.0.1:'+server.address().port+'/astra-os/';
 let browser;
 try{
  browser=await chromium.launch({executablePath:process.env.ASTRA_TEST_CHROMIUM||undefined,headless:true,chromiumSandbox:true,args:['--disable-dev-shm-usage']});
  let context=await browser.newContext({acceptDownloads:true,viewport:{width:390,height:844},reducedMotion:'reduce'});
  await context.route('https://astra-os-metrics.nikolay123d-astra.workers.dev/**',async route=>{posts.push(route.request().url());await route.fulfill({status:204,headers:{'Access-Control-Allow-Origin':'*'}})});
  let p=await context.newPage();p.on('pageerror',e=>errors.push(String(e)));
  await p.goto('chrome://sandbox');const sandbox=await p.locator('body').innerText();fs.writeFileSync(path.join(evidence,'sandbox.txt'),sandbox);assert(/adequately sandboxed/i.test(sandbox)&&/Seccomp-BPF sandbox\s*Yes/i.test(sandbox));record('runtime Chromium sandbox');
  for(const width of [320,360,390,412,430,768,1024,1366,1920]){
   await p.setViewportSize({width,height:width<600?844:1000});await p.goto(base,{waitUntil:'domcontentloaded'});
   await p.waitForFunction(()=>document.querySelectorAll('#releaseGrid .download-card').length===2&&document.querySelectorAll('#dots button').length===6);
   await p.locator('body').evaluate(async el=>{for(const img of document.images)if(img.loading==='lazy')img.loading='eager';await Promise.allSettled([...document.images].map(x=>x.decode()))});
   const d=await p.evaluate(()=>({w:innerWidth,scroll:document.documentElement.scrollWidth,heights:[...document.querySelectorAll('main>section')].map(e=>[e.id,Math.round(e.getBoundingClientRect().height)]),broken:[...document.images].filter(x=>x.complete&&x.naturalWidth===0).map(x=>x.src)}));
   assert.equal(d.heights.length,6);assert(d.scroll<=width+1,JSON.stringify(d));assert(!d.broken.length,d.broken.join(','));record('six sections, width '+width,d);
   if(width===390){await p.screenshot({path:path.join(evidence,'home-390.png')});for(const [i,id] of ['home','work','features','models','download','guide'].entries()){await p.locator('#'+id).screenshot({path:path.join(evidence,'phone-'+(i+1)+'-'+id+'.png')})}await p.evaluate(()=>window.scrollTo(0,0));await p.screenshot({path:path.join(evidence,'full-390.png'),fullPage:true})}
   if(width===1366){await p.screenshot({path:path.join(evidence,'home-1366.png')});await p.screenshot({path:path.join(evidence,'full-1366.png'),fullPage:true})}
  }
  await p.setViewportSize({width:390,height:844});await p.goto(base);await p.waitForFunction(()=>document.querySelectorAll('#dots button').length===6);
  await p.locator('#menuToggle').click();assert.equal(await p.locator('#menuToggle').getAttribute('aria-expanded'),'true');await p.locator('#menu a[href="#models"]').click();assert.equal(await p.locator('#menuToggle').getAttribute('aria-expanded'),'false');assert.equal(await p.evaluate(()=>location.hash),'#models');record('mobile menu, direct section anchor');
  let first=await p.locator('#shot').getAttribute('src');await p.locator('#next').click();assert.notEqual(await p.locator('#shot').getAttribute('src'),first);await p.locator('#prev').click();assert.equal(await p.locator('#shot').getAttribute('src'),first);await p.locator('#dots button').nth(3).click();assert((await p.locator('#shotTitle').innerText()).includes('Память'));await p.locator('#next').focus();await p.keyboard.press('ArrowLeft');assert((await p.locator('#shotTitle').innerText()).includes('Характер'));record('gallery dots, arrow, keyboard');
  await p.locator('.showcase').evaluate(e=>{e.dispatchEvent(new TouchEvent('touchstart',{bubbles:true,changedTouches:[new Touch({identifier:1,target:e,screenX:270})]}));e.dispatchEvent(new TouchEvent('touchend',{bubbles:true,changedTouches:[new Touch({identifier:1,target:e,screenX:100})]}))});assert((await p.locator('#shotTitle').innerText()).includes('Память'));record('gallery simulated touch swipe');
  await p.locator('[data-mode=cloud]').click();assert((await p.locator('#modeTitle').innerText()).includes('Облачный'));await p.locator('#models details summary').click();assert((await p.locator('#requirements').innerText()).includes('4 ГБ'));await p.locator('[data-mode=local]').click();assert((await p.locator('#requirements').innerText()).includes('16 ГБ'));await p.locator('#models details summary').click();record('model tabs and folded requirements');
  assert.equal(await p.locator('#features .feature').count(),4);assert.equal(await p.locator('#guide .steps li').count(),3);assert.equal(await p.locator('#guide .fold').count(),3);await p.locator('#guide details summary').first().click();assert(await p.locator('#guide details[open]').count());record('4 feature cards and 3 quick-start steps/FAQ');
  for(const os of ['win','linux']){const a=p.locator('#hero'+(os==='win'?'Win':'Linux'));await a.click();assert(await p.locator('#downloadDialog').isVisible());assert(!(await p.locator('#allowStats').isChecked()));assert(!(await p.locator('#acceptTerms').isChecked()));await p.locator('#acceptTerms').check();const old=posts.length;const [d]=await Promise.all([p.waitForEvent('download'),p.locator('#agreement button[type=submit]').click()]);await d.path();assert.equal(posts.length,old);record('hero '+os+' download gate opt-out')}
  for(const os of ['win','linux']){const a=p.locator('#releaseGrid a[data-os='+os+']');await a.click();await p.locator('#acceptTerms').check();const [d]=await Promise.all([p.waitForEvent('download'),p.locator('#agreement button[type=submit]').click()]);await d.path();record('release card '+os+' download gate')}
  await p.locator('#releaseGrid .download-card').first().locator('details summary').click();assert(await p.locator('#releaseGrid .download-card').first().locator('code').isVisible());record('actual published SHA-256 disclosure');
  assert.equal(errors.length,0,errors.join('\n'));record('zero JavaScript page errors');
  fs.writeFileSync(path.join(evidence,'home-v3-results.json'),JSON.stringify({passed:true,scope:'actual Chromium sandbox, local synthetic downloads; exact binary hashes checked separately',rows,errors},null,2));
 }catch(e){fs.writeFileSync(path.join(evidence,'home-v3-results.json'),JSON.stringify({passed:false,rows,errors,error:String(e.stack||e)},null,2));throw e}finally{await browser?.close();server.close()}
})().catch(e=>{console.error(e);process.exit(1)});
