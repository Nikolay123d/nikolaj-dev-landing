/* Real isolated Chromium website QA. Only local synthetic download files;
 * never sends real analytics events. Actual installer SHA is checked separately.
 */
const {chromium}=require('playwright'),fs=require('fs'),path=require('path'),http=require('http'),assert=require('assert/strict');
const root=process.cwd(),evidence=process.env.ASTRA_EVIDENCE||path.join(root,'website-evidence');
const rows=[],errors=[],posts=[],downloads=[];
fs.mkdirSync(evidence,{recursive:true});
const mime={'.html':'text/html; charset=utf-8','.css':'text/css; charset=utf-8','.js':'application/javascript','.json':'application/json','.png':'image/png','.webp':'image/webp','.jpg':'image/jpeg','.svg':'image/svg+xml','.md':'text/plain; charset=utf-8','.txt':'text/plain; charset=utf-8'};
const record=(name,detail={})=>{rows.push({name,status:'PASS',...detail});console.log('PASS',name)};
const current=JSON.parse(fs.readFileSync(path.join(root,'astra-os/data/releases.json'),'utf8')).releases.filter(x=>x.current);
assert.equal(current.length,2);
const files=Object.fromEntries(current.map(x=>[x.download.filename,Buffer.concat([Buffer.from(x.platform==='Windows'?'MZ':'!<'),Buffer.alloc(200000,88)])]));
let mockFiles=true;
const server=http.createServer((req,res)=>{
 let u;try{u=new URL(req.url,'http://127.0.0.1');}catch{res.writeHead(400);res.end();return}
 const name=decodeURIComponent(u.pathname).replace(/^\/+/,''),file=path.resolve(root,name);
 if(!file.startsWith(root+path.sep)){res.writeHead(403);res.end();return}
 const base=path.basename(file);
 if(mockFiles&&files[base]&&name.startsWith('astra-os/downloads/')){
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
 let context=await browser.newContext({acceptDownloads:true,viewport:{width:1366,height:850},reducedMotion:'reduce'});
 await context.route('https://astra-os-metrics.nikolay123d-astra.workers.dev/**',async route=>{posts.push(route.request().url());await route.fulfill({status:204,headers:{'Access-Control-Allow-Origin':'*'}})});
 let page=await context.newPage();page.on('pageerror',e=>errors.push(String(e)));
 await page.goto('chrome://sandbox');const sandbox=await page.locator('body').innerText();fs.writeFileSync(path.join(evidence,'sandbox.txt'),sandbox);assert(/adequately sandboxed/i.test(sandbox)&&/Seccomp-BPF sandbox\s*Yes/i.test(sandbox));record('runtime Chromium sandbox');
 await page.goto(base,{waitUntil:'domcontentloaded'});
 await page.waitForFunction(()=>document.querySelectorAll('#releaseGrid .release-card').length===2&&document.querySelectorAll('#featureGrid .feature-card').length>=10&&document.querySelectorAll('#thumbs button').length>=25&&document.querySelectorAll('#faqList details').length>=10);
 record('all structured content loaded',{featureCards:await page.locator('#featureGrid .feature-card').count(),gallery:await page.locator('#thumbs button').count(),faq:await page.locator('#faqList details').count()});
 for(const width of [320,360,390,412,430,768,1024,1366,1920]){
  await page.setViewportSize({width,height:width<600?844:1000});await page.goto(base,{waitUntil:'domcontentloaded'});await page.waitForFunction(()=>document.querySelectorAll('#releaseGrid .release-card').length===2&&document.querySelectorAll('#thumbs button').length>=25);
  await page.locator('body').evaluate(async el=>{for(const img of document.images)if(img.loading==='lazy')img.loading='eager';await Promise.allSettled([...document.images].map(x=>x.decode()))});
  let dimensions=await page.evaluate(()=>({viewport:innerWidth,scroll:document.documentElement.scrollWidth,body:document.body.scrollWidth,header:document.querySelector('header').getBoundingClientRect().height,broken:[...document.images].filter(x=>x.complete&&x.naturalWidth===0).map(x=>x.getAttribute('src'))}));
  assert(dimensions.scroll<=width+1&&dimensions.body<=width+1,JSON.stringify({width,dimensions}));assert(!dimensions.broken.length,dimensions.broken.join(','));
  record('viewport '+width,dimensions);
  if([390,1366,1920].includes(width)){await page.screenshot({path:path.join(evidence,'home-'+width+'.png')});await page.screenshot({path:path.join(evidence,'full-'+width+'.png'),fullPage:true})}
 }
 await page.setViewportSize({width:390,height:844});await page.goto(base);await page.waitForFunction(()=>document.querySelectorAll('#thumbs button').length>=25);
 await page.locator('#menuToggle').click();assert.equal(await page.locator('#menuToggle').getAttribute('aria-expanded'),'true');await page.keyboard.press('Escape');assert.equal(await page.locator('#menuToggle').getAttribute('aria-expanded'),'false');record('mobile menu keyboard');
 assert.equal(await page.locator('#featureGrid .feature-row:visible').count(),6);await page.locator('#featureGrid .showMoreFeatures').click();assert.equal(await page.locator('#featureGrid .feature-row:visible').count(),16);await page.locator('#featureGrid .showMoreFeatures').click();await page.locator('#featureGrid details').first().locator('summary').click();assert(await page.locator('#featureGrid details[open]').count()>0);record('feature disclosure');
 await page.locator('.section-switcher a[data-panel=look]').click();assert(await page.locator('#look').isVisible());assert(!(await page.locator('#features').isVisible()));await page.locator('#gallery').scrollIntoViewIfNeeded();const first=await page.locator('#shot').getAttribute('src');await page.locator('#nextShot').click();assert.notEqual(await page.locator('#shot').getAttribute('src'),first);await page.locator('#gallery').focus();await page.keyboard.press('ArrowLeft');assert.equal(await page.locator('#shot').getAttribute('src'),first);record('gallery arrow and keyboard');
 await page.locator('#galleryPlatforms button').filter({hasText:'Windows'}).click();assert(await page.locator('#thumbs button').count()>0);await page.locator('#galleryPlatforms button').filter({hasText:'Архив'}).click();assert(await page.locator('#thumbs button').count()>0);await page.locator('#galleryPlatforms button').first().click();await page.locator('#galleryFilters button').filter({hasText:'Концепции'}).click();assert(await page.locator('#thumbs button').count()>0);record('gallery platform/category filters');
 await page.locator('#galleryFilters button').first().click();await page.locator('#openFull').getAttribute('href').then(v=>assert(v));record('full image link');
 await page.screenshot({path:path.join(evidence,'compact-gallery-390.png'),fullPage:true});await page.locator('.section-switcher a[data-panel=personality]').click();await page.locator('#demoName').fill('Николай');const reply1=await page.locator('#demoReply').innerText();await page.locator('#demoStyle').selectOption({index:1});assert.notEqual(await page.locator('#demoReply').innerText(),reply1);record('personality example changes');
 await page.locator('.section-switcher a[data-panel="local-ai"]').click();assert(await page.locator('#local-ai').isVisible());assert(!(await page.locator('#look').isVisible()));assert.equal(await page.locator('#modelTabs button').count(),3);await page.locator('#modelTabs button').last().click();await page.locator('#modelTabs button').first().click();assert.equal(await page.locator('#modelPanel .model-technical[open]').count(),0);await page.locator('#modelRecommender summary').click();await page.locator('#ram').selectOption({label:'8 ГБ'});await page.locator('#recommendForm button[type=submit]').click();assert((await page.locator('#recommendResult').innerText()).trim().length>20);record('model tabs and local recommendation');
 await page.locator('#modelRecommender summary').click();await page.locator('#local-ai').scrollIntoViewIfNeeded();await page.screenshot({path:path.join(evidence,'compact-models-390.png')});await page.locator('.section-switcher a[data-panel=guide]').click();await page.locator('#guideTabs button').last().click();assert(await page.locator('#terminalBlock').isVisible());await page.locator('#guideTabs button').first().click();assert(!(await page.locator('#terminalBlock').isVisible()));record('quick-start platform toggle');
 await page.locator('#faqSearch').fill('браузер');assert(await page.locator('#faqList details').count()>0);await page.locator('#faqSearch').fill('QQQQNoSuchItem');assert((await page.locator('#faqList').innerText()).includes('Ничего'));await page.locator('#faqSearch').fill('');record('FAQ search');
 await page.locator('.section-switcher a[data-panel=tests]').click();assert(await page.locator('#tests').isVisible());assert.equal(await page.locator('#benchGrid .score-row[open]').count(),0);await page.locator('#benchVersions button').filter({hasText:'RC8'}).click();assert((await page.locator('#benchGrid').innerText()).includes('RC8'));await page.locator('#benchVersions button').filter({hasText:'RC13'}).click();assert((await page.locator('#benchGrid').innerText()).includes('RC13'));await page.locator('#tests').evaluate(el=>el.scrollIntoView({block:'start'}));await page.screenshot({path:path.join(evidence,'compact-tests-390.png')});record('compact version tabs and hidden details');await page.locator('.section-switcher a[data-panel=download]').click();
 // Synthetic installers, no telemetry touches real worker.
 let win=page.locator('#releaseGrid a[data-os=win]'),linux=page.locator('#releaseGrid a[data-os=linux]');
 async function openGate(link,stats=false){await link.click();assert(await page.locator('#downloadDialog').isVisible());assert(!(await page.locator('#allowStats').isChecked()));assert(!(await page.locator('#acceptTerms').isChecked()));await page.locator('#acceptTerms').check();if(stats)await page.locator('#allowStats').check();}
 let n=downloads.length, p=posts.length;await openGate(win);const t=Date.now();const [d]=await Promise.all([page.waitForEvent('download'),page.locator('#agreement button[type=submit]').click()]);await d.path();assert.equal(downloads.length,n+1);assert.equal(posts.length,p);record('fast native Windows download, opt-out zero stats',{time_ms:Date.now()-t});
 n=downloads.length;await openGate(linux);const [dd]=await Promise.all([page.waitForEvent('download'),page.locator('#agreement button[type=submit]').click()]);await dd.path();assert.equal(downloads.length,n+1);assert.equal(posts.length,p);record('fast native Linux download, opt-out zero stats');
 await openGate(win,true);await page.locator('#agreement button[type=submit]').click();await page.getByRole('button',{name:'Отменить',exact:true}).waitFor();await page.getByRole('button',{name:'Отменить',exact:true}).click();await sleep(600);assert.equal(posts.length,p);record('opt-in cancel no metric');
 // Wait for fully received test blob, validate metric is generated only after download.
 await openGate(win,true);const [d3]=await Promise.all([page.waitForEvent('download'),page.locator('#agreement button[type=submit]').click()]);await d3.path();await sleep(300);assert.equal(posts.length,p+1);record('opt-in validated receipt one mocked metric');
 await page.goto(base+'benchmarks/',{waitUntil:'domcontentloaded'});await page.waitForFunction(()=>document.querySelector('#run-list')?.children.length>0&&document.querySelector('#platform')?.options.length>1);
 for(const width of [320,390,768,1366,1920]){await page.setViewportSize({width,height:900});const info=await page.evaluate(()=>({size:document.documentElement.scrollWidth,offenders:[...document.querySelectorAll('body *')].filter(e=>e.getBoundingClientRect().right>innerWidth+1&&getComputedStyle(e).display!=='none').slice(0,12).map(e=>({tag:e.tagName,id:e.id,cls:String(e.className),right:Math.round(e.getBoundingClientRect().right)}))}));assert(info.size<=width+1,JSON.stringify({width,info}));if([390,1366].includes(width))await page.screenshot({path:path.join(evidence,'benchmarks-'+width+'.png'),fullPage:true})}
 const before=await page.locator('#count').innerText();assert.equal(await page.locator('#run-list .run').count(),5);assert.equal(await page.locator('#run-list .run[open]').count(),0);assert(!(await page.locator('.archive-drawer').getAttribute('open')));await page.locator('#run-list .run summary').first().click();assert.equal(await page.locator('#run-list .run[open]').count(),1);await page.locator('#more-runs').click();assert((await page.locator('#run-list .run').count())>5);await page.locator('#version-tabs button').filter({hasText:'Windows'}).click();assert.equal(await page.locator('#run-list .run').count(),1);await page.locator('.filter-drawer summary').click();await page.locator('#reset').click();assert.equal(await page.locator('#count').innerText(),before);await page.locator('.chart-panel summary').click();await page.locator('#chart-group').selectOption({index:1});assert(await page.locator('#charts').innerText());record('benchmarks compact version tabs, pagination, disclosure, filter/reset and chart');
 await page.goto(base+'legacy.html');assert((await page.title()).includes('Astra'));record('legacy archived page loads');
 await page.goto(base+'terms.html');assert((await page.title()).length>0);record('terms page preserved');
 assert.equal(errors.length,0,errors.join('\n'));record('no JavaScript page errors');
 await context.close();
 for(const privacy of ['GPC','DNT']){
   const pc=await browser.newContext({acceptDownloads:true,viewport:{width:390,height:844}});
   await pc.addInitScript(mode=>{Object.defineProperty(navigator,mode==='GPC'?'globalPrivacyControl':'doNotTrack',{get:()=>mode==='GPC'?true:'1'});},privacy);
   await pc.route('https://astra-os-metrics.nikolay123d-astra.workers.dev/**',async route=>{posts.push(route.request().url());await route.fulfill({status:204})});
   const pp=await pc.newPage();await pp.goto(base);await pp.waitForFunction(()=>document.querySelectorAll('#releaseGrid .release-card').length===2);
   await pp.locator('#releaseGrid a[data-os=win]').click();assert(!(await pp.locator('#statsChoice').isVisible()));
   await pp.locator('#acceptTerms').check();const old=posts.length;const [px]=await Promise.all([pp.waitForEvent('download'),pp.locator('#agreement button[type=submit]').click()]);await px.path();assert.equal(posts.length,old);await pc.close();record(privacy+' suppresses optional statistics');
 }
 fs.writeFileSync(path.join(evidence,'site-v2-results.json'),JSON.stringify({passed:true,scope:'actual Chromium sandbox; local synthetic file transfers, no live worker calls; separate actual installer SHA',rows,errors,posts:posts.length},null,2));
 }catch(e){fs.writeFileSync(path.join(evidence,'site-v2-results.json'),JSON.stringify({passed:false,rows,errors,error:String(e)},null,2));throw e}
 finally{if(browser)await browser.close();server.close()}
})().catch(e=>{console.error(e);process.exitCode=1;});
