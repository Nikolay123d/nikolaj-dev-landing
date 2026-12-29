/* Official installed browser UI test. Only use in disposable dedicated Xvfb.
 * No --load-extension/unsafe debugger flags, no production profile, no blanket
 * host permissions, no user accounts. Test-only shortcut invokes actual action,
 * documented as a real activeTab grant by Chrome. Popup approval is automation
 * on real popup DOM, not a human physical mouse test.
 */
const assert=require('node:assert/strict'),fs=require('node:fs/promises'),fss=require('node:fs'),path=require('node:path'),os=require('node:os'),cp=require('node:child_process');
const {chromium}=require('playwright');
const app=path.join(__dirname,'app');
const ID='cjhdchnmlhipmjfhhgjjdiijklpdplhc';
const name=process.env.ASTRA_TEST_BROWSER,bin=process.env.ASTRA_TEST_BROWSER_BIN;
const evidence=process.env.ASTRA_EVIDENCE||path.join(os.tmpdir(),'astra-real-browser-qa');
assert(['chrome','opera'].includes(name),'Set ASTRA_TEST_BROWSER=chrome|opera');
assert(bin&&path.isAbsolute(bin)&&fss.existsSync(bin),'Set ASTRA_TEST_BROWSER_BIN to genuine official installed browser');
assert(process.env.DISPLAY&&process.env.ASTRA_TEST_ISOLATED_X11==='1','Dedicated disposable Xvfb required');
assert(process.getuid()!==0,'Run browser as regular user');
const rows=[];let context,temp,stage='initial',version='';
const delay=ms=>new Promise(r=>setTimeout(r,ms));
const x=(...args)=>cp.execFileSync('xdotool',args,{encoding:'utf8'}).trim();
const screen=async(label)=>{try{cp.execFileSync('import',['-window','root',path.join(evidence,label+'.png')],{timeout:10000});}catch{}};
const fixture='https://www.google.com/';
(async()=>{
  await fs.mkdir(evidence,{recursive:true});
  temp=await fs.mkdtemp(path.join(os.tmpdir(),'astra-real-gui-'));
  const home=path.join(temp,'home'),runtime=path.join(temp,'runtime'),extension=path.join(temp,'extension');
  await fs.mkdir(home,{mode:0o700});await fs.mkdir(runtime,{mode:0o700});
  const env={...process.env,HOME:home,XDG_CONFIG_HOME:path.join(home,'.config'),XDG_RUNTIME_DIR:runtime,LANG:'C.UTF-8',PYTHONPATH:app,PYTHONDONTWRITEBYTECODE:'1'};
  version=cp.execFileSync(bin,['--version'],{env,encoding:'utf8',timeout:15000}).trim();
  assert(name==='chrome'?/Google Chrome/i.test(version):/Opera|^\d+\.\d+\.\d+\.\d+/.test(version),'unexpected vendor version '+version);
  const py='/usr/bin/python3';
  const runPy=(code,args=[])=>cp.execFileSync(py,['-c',code,...args],{env,encoding:'utf8'}).trim();
  const put=(op,arg)=>runPy('import sys,json;from external_browser import Queue;print(Queue().put(sys.argv[1],sys.argv[2],json.loads(sys.argv[3])))',[name,op,JSON.stringify(arg)]);
  const result=id=>JSON.parse(runPy('import sys,json;from external_browser import Queue;print(json.dumps(Queue().result(sys.argv[1],sys.argv[2])))',[name,id]));
  const cancel=id=>runPy('import sys;from external_browser import Queue;print(Queue().cancel(sys.argv[1],sys.argv[2]))',[name,id]);
  cp.execFileSync(py,[path.join(app,'external_browser_install.py'),name],{env,encoding:'utf8'});
  await fs.cp(path.join(app,'external_browser_addon'),extension,{recursive:true});
  const m=JSON.parse(await fs.readFile(path.join(extension,'manifest.json'),'utf8'));
  assert.deepEqual(new Set(m.permissions),new Set(['activeTab','scripting','nativeMessaging']));
  assert(!m.host_permissions&&!m.content_scripts&&!m.externally_connectable);
  m.commands={_execute_action:{suggested_key:{default:'Alt+Shift+Y'}}}; // test only, not a permission.
  await fs.writeFile(path.join(extension,'manifest.json'),JSON.stringify(m));
  await fs.writeFile(path.join(extension,'qa.html'),'<!doctype html><meta charset=utf-8><title>Astra test observer</title><script src="qa.js"></script>');
  await fs.writeFile(path.join(extension,'qa.js'),`window.qa=async function(cmd){
    if(cmd==='shortcut')return chrome.commands.getAll();
    if(cmd==='pregrant'){const t=(await chrome.tabs.query({active:true,lastFocusedWindow:true}))[0];if(!t)return 'no_tab';try{await chrome.scripting.executeScript({target:{tabId:t.id,frameIds:[0]},func:()=>true});return 'UNEXPECTED_ACCESS';}catch{return 'denied';}}
    if(cmd==='popup'){const views=chrome.extension.getViews({type:'popup'});const p=views.find(v=>v.location.pathname==='/popup.html');if(!p)return {popup:false};const b=p.document.getElementById('approve');return {popup:true,enabled:!b.disabled,status:p.document.getElementById('status').textContent};}
    if(cmd==='approve'){const p=chrome.extension.getViews({type:'popup'}).find(v=>v.location.pathname==='/popup.html');const b=p?.document.getElementById('approve');if(!b||b.disabled)return false;b.click();return true;}
  };`);
  stage='launch installed browser';
  context=await chromium.launchPersistentContext(path.join(env.XDG_CONFIG_HOME,name==='chrome'?'google-chrome':'opera'),{executablePath:bin,headless:false,chromiumSandbox:true,env,ignoreDefaultArgs:['--disable-extensions'],args:['--lang=en-US','--disable-dev-shm-usage','--window-size=1280,900']});
  // Playwright uses its normal isolated debugging pipe. No network listener or
  // attached existing browser session.
  const page=context.pages()[0]||await context.newPage();
  stage='documented developer mode / load unpacked UI';
  await page.goto(name==='opera'?'opera://extensions':'chrome://extensions',{waitUntil:'domcontentloaded'});
  await page.bringToFront();await delay(2000);await screen('01-extension-manager');
  let load=page.locator('#loadUnpacked');
  if(!await load.count())load=page.getByRole('button',{name:/load unpacked|load extension/i});
  if(!await load.first().isVisible()){
    let toggle=page.locator('#devMode');
    if(!await toggle.count())toggle=page.getByRole('switch',{name:/developer mode/i});
    if(!await toggle.count())toggle=page.getByText('Developer mode',{exact:true});
    await toggle.first().click({timeout:8000});await delay(700);
  }
  await load.first().click({timeout:8000});await delay(700);
  // Chrome/Opera use the normal OS folder chooser; no policy bypass.
  await screen('02-folder-chooser');
  x('key','--clearmodifiers','ctrl+l');await delay(200);
  x('type','--clearmodifiers','--delay','20',extension);await delay(200);
  x('key','--clearmodifiers','Return');await delay(1000);
  // In some GTK chooser versions Enter navigates first; only use second
  // Enter when the extension UI still lacks the expected installed card.
  let found=await page.locator('extensions-item').filter({hasText:'Astra OS'}).count().catch(()=>0);
  if(!found){await screen('03-after-first-enter');x('key','--clearmodifiers','Return');await delay(1000);}
  await screen('04-loaded-extension');
  const qa=await context.newPage();
  await qa.goto('chrome-extension://'+ID+'/qa.html',{waitUntil:'load'});
  await qa.waitForFunction(()=>typeof window.qa==='function',null,{timeout:10000});
  rows.push({check:'installed_by_documented_UI',status:'PASS',version});
  const call=cmd=>qa.evaluate(cmd=>window.qa(cmd),cmd);
  const shortcut=await call('shortcut');
  assert(shortcut.some(c=>c.name==='_execute_action'&&c.shortcut),'No actual action shortcut registration');
  stage='synthetic public route / pre-grant denied';
  await context.route('https://www.google.com/**',r=>r.fulfill({contentType:'text/html',body:'<!doctype html><title>Astra QA synthetic public Google, not real website</title><form method="get" action="/search"><input type="text" name="q" aria-label="Search"><button>Google search</button></form><button id="safe" aria-expanded="false" onclick="this.setAttribute(\'aria-expanded\',\'true\')">Open menu</button>'}));
  await page.goto(fixture);await page.bringToFront();await delay(500);
  assert.equal(await call('pregrant'),'denied','Must deny scripting before actual browser gesture');
  rows.push({check:'host_permissions_absent_and_pregrant_denied',status:'PASS'});
  async function action(op,arg,want){
    stage='actual action shortcut and popup: '+op;
    const rid=put(op,arg);await delay(300);assert.equal(result(rid),null);
    await page.bringToFront();await delay(300);
    x('key','--clearmodifiers','alt+shift+y');await delay(500);
    let p;const deadline=Date.now()+10000;
    while(Date.now()<deadline){p=await call('popup');if(p.popup&&p.enabled)break;await delay(300);}
    await screen('popup-'+op);
    if(!p?.popup||!p.enabled){cancel(rid);throw new Error('Actual popup not ready / Native Messaging lookup: '+JSON.stringify(p));}
    assert(await call('approve'),'actual popup approval button unavailable');
    const end=Date.now()+12000;let got=null;
    while(Date.now()<end){got=result(rid);if(got!==null)break;await delay(250);}
    assert.equal(got,want);
    rows.push({check:op,status:'PASS',native_result:got,actual_browser_action_shortcut:true,actual_popup_dom_approval:true,synthetic_fixture:true});
    x('key','--clearmodifiers','Escape');await delay(300);
  }
  await action('find_button','Open menu','found');
  await action('fill_search','фильм ужасов','filled');
  assert.equal(await page.locator('[name=q]').inputValue(),'фильм ужасов');
  await action('click','Open menu','clicked');
  assert.equal(await page.locator('#safe').getAttribute('aria-expanded'),'true');
  await page.evaluate(()=>{const e=document.createElement('input');e.type='password';document.body.append(e);});
  await action('find_button','Open menu','protected');
  await fs.writeFile(path.join(evidence,'real-browser.json'),JSON.stringify({passed:true,version,browser:name,official_load_unpacked:true,actual_native_messaging:true,actual_browser_shortcut_activeTab:true,physical_human_toolbar_click:'NOT_TESTED',production_manifest_extra_permissions:false,fixture_only:true,rows},null,2));
  console.log('PASS genuine installed browser UI',version,rows.length);
})().catch(async e=>{
  await fs.mkdir(evidence,{recursive:true});await screen('99-blocker');
  await fs.writeFile(path.join(evidence,'real-browser.json'),JSON.stringify({passed:false,version,browser:name,stage,error:String(e),physical_human_toolbar_click:'NOT_TESTED',fixture_only:true,rows},null,2));
  console.error(stage,e);process.exitCode=1;
}).finally(async()=>{if(context)await context.close().catch(()=>{});if(temp)await fs.rm(temp,{recursive:true,force:true});});
