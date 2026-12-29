'use strict';
const $=id=>document.getElementById(id),host=window.chrome.webview,post=x=>host.postMessage(x);
const pending=new Map(),values={},testing=new Set();
let number=0,config,order=[],selected="",sessions=[],sid="",active=false,full=false,working=false,phase="idle",talking=false,task=0,query="",web=false,streamId=null;
const txt=(id,s)=>$(id).textContent=s;
function node(type,text,action){
 const el=document.createElement(type);el.textContent=text;if(action)el.onclick=action;return el;
}
function rpc(op,data={}){
 const i=++number;if(op==="chat")streamId=i;
 return new Promise(res=>{
  const alarm=setTimeout(()=>{pending.delete(i);res({error:"Истекло время ожидания."});},op==="test"?22000:125000);
  pending.set(i,r=>{clearTimeout(alarm);res(r)});
  post("rpc "+JSON.stringify({...data,i,op}).replace(/[^\x00-\x7f]/g,c=>"\\u"+c.charCodeAt(0).toString(16).padStart(4,"0")));
 });
}
const frame=$("avatar").firstElementChild;
function place(){
 const box=$($("gate").hidden?"anchor":"intro").getBoundingClientRect();
 Object.assign($("avatar").style,{left:box.left+"px",top:box.top+"px",height:box.height+"px",width:box.width+"px"});
}
new ResizeObserver(place).observe($("anchor"));new ResizeObserver(place).observe($("intro"));
window.onresize=place;$("gate").onscroll=place;document.querySelector("aside").onscroll=place;
function actor(s){frame.contentWindow.postMessage(s,"*")}
function mood(name){
 phase=name;txt("phase",({idle:"Готова",thinking:"Обдумываю",speaking:"Говорю",acting:"Выполняю",working:"Работаю",listening:"Слушаю",happy:"Радуюсь",surprised:"Удивлена",playful:"Шучу",sleeping:"Отдыхаю"})[name]);
 post("desk-state "+name+" 0");actor(name+" 0");
}
let sit,emotionTimer,afterDialogue="idle";
function dialogueEmotion(text){const q=text.toLowerCase();if(/спокойной ночи|до завтра|иди спать/.test(q))return "sleeping";if(/спасибо|молодец|отлично|поздравляю/.test(q))return "happy";if(/удивительно|неожиданно|вот это да/.test(q))return "surprised";if(/пошути|шутк|анекдот/.test(q))return "playful";return "idle";}
function showEmotion(){clearTimeout(emotionTimer);if(afterDialogue==="idle")return;mood(afterDialogue);afterDialogue="idle";emotionTimer=setTimeout(()=>{if(!working&&!talking)mood("idle")},3500)}
function work(on){
 clearTimeout(sit);
 if(on){
  clearTimeout(emotionTimer);
  post("desk-work "+(++task));post("desk-badge think");actor("office alert");mood("thinking");
  sit=setTimeout(()=>actor("office sit"),480);
 }else{
  post("desk-work 0");post("desk-badge none");actor("office dismiss");mood("idle");
 }
}
let voiceEpoch=0,player=null;
function silent(){
 ++voiceEpoch;talking=false;
 if(player){player.pause();player=null}
 post("speak ");
 if(!working)work(false);
}
async function say(s){
 if(!$("voice").checked)return;
 const epoch=++voiceEpoch;
 talking=true;txt("phase","Готовлю озвучку");
 if(window.astraLinuxNativeVoice){post("speak "+s);return}
 const chunks=s.match(/[\s\S]{1,380}(?:\s|$)|[\s\S]{1,380}/g)||[];
 for(const line of chunks){
  if(epoch!==voiceEpoch)return;
  const r=await rpc("voice",{line});
  if(epoch!==voiceEpoch)return;
  if(!r.wav){post("speak "+line);return}
  player=new Audio("data:audio/wav;base64,"+r.wav);
  mood("speaking");
  try{
   const ended=new Promise(resolve=>{player.onended=player.onpause=player.onerror=resolve});
   await player.play();await ended;
  }catch{post("speak "+line);return}
 }
 if(epoch===voiceEpoch){player=null;talking=false;if(!working)work(false)}
}
function notice(s){txt("notice",s)}
function permission(){
 $("security").classList.toggle("full",full);
 txt("permission",full?"●　Полный доступ до выхода":"◇　Только чат");
 txt("access",full?"Отключить":"Полный доступ");
}
function browser(on){
 web=on;$("bar").hidden=!web;$("avatar").hidden=web;
 if(!web){post("hide");place();return}
 post("bounds 0 "+(62/innerHeight));post("show https://www.google.com/");
}
host.addEventListener("message",async e=>{
 const at=e.data.indexOf(" "),tag=e.data.slice(0,at),v=e.data.slice(at+1);
 if(tag==="partial"){
   const msg=JSON.parse(v);if(!working||msg.i!==streamId||typeof msg.text!=="string")return;
   let pane=$("streamAnswer");if(!pane){pane=node("section","");pane.id="streamAnswer";pane.className="assistant";$("messages").append(pane)}pane.textContent=msg.text;$("messages").scrollTop=$("messages").scrollHeight;return;
 }
 if(tag==="reply"){const msg=JSON.parse(v);pending.get(msg.i)?.(msg);pending.delete(msg.i);return}
 if(tag==="fatal"){txt("status",v);return}
 if(tag==="access"){full=v==="on";permission();if(!full&&web)browser(false);return}
 if(tag==="talking"){talking=v==="1";if(talking)mood("speaking");else if(!working){work(false);showEmotion()}return}
 if(tag==="desk-patrol-click"&&active)listen("patrol");
 if(tag==="listen-tick"&&listening!=="off")listen("poll");
 if(tag==="desk-render")window.spriteStatus=v;
 if(tag==="desk-talk"&&active)listen("talk");
 if(tag==="dictated"){
   mood("idle");
   if(full&&/^(?:астра[, ]+)?(?:бери|забери|верни|возьми) управление(?: астре)?[.!? ]*$/i.test(v)&&!$("resume").hidden){$("resume").click();return}
   $("draft").value=v;
   if(document.hidden&&v.trim()&&active&&!working)$("send").requestSubmit();else $("draft").focus()
 }
 if(["appstatus","error","launched","windowname"].includes(tag)){notice(v);if(!working)mood("idle");if(listening==="talk"&&!working&&!talking&&v&&v.length<280&&!/голосовой пакет/.test(v))say(v)}
 if(tag==="url")$("url").value=v;
 if(tag==="control"){
   $("resume").hidden=v!=="HANDOFF_TO_USER";
   $("give").hidden=!$("resume").hidden;
 }
 if(tag==="look"&&full){
  const pic=v.slice(v.indexOf(" ")+1);
  if(!pic){notice("Не удалось получить окно. Проверь, что оно видно.");return}
  const r=await rpc("vision",{frame:pic,question:query});
  notice(r.message||r.error);mood("idle");
 }
 if(full&&["state-plan","state-result","state-invalidate"].includes(tag)){
  const obj=JSON.parse(v);
  if(obj.rows)obj.elements=JSON.parse(obj.rows);
  const a=await rpc(tag,obj);
  if(tag==="state-plan"&&full)post("state-apply "+[obj.id,a.token||"",a.label||"",a.state_hash||""].join("|"));
 }
});
setInterval(()=>{if(talking){const s="speaking "+(.48+.42*Math.sin(performance.now()/90));post("desk-state "+s);actor(s)}},90);
function keep(){
 if(selected)values[selected]={key:$("key").value};
}
function select(p){
 keep();selected=p;$("provider").value=p;
 $("key").value=values[p]?.key||"";
 txt("tip",({groq:"Groq · Free Plan. Войдите и нажмите Create API Key.",gemini:"Google AI Studio · создайте ключ в проекте Free tier без биллинга.",openrouter:"OpenRouter · создайте ключ в разделе Keys. Астра запрашивает только модели :free.",nvidia:"NVIDIA Build · выберите модель и Generate API Key. Проверьте доступность бесплатной квоты."})[p]);
 for(const b of $("signups").children)b.setAttribute("aria-current",String(b.dataset.slot===p));
 txt("model",config.providers[p][1]);paint();
}
function paint(){
 const valid=order.filter(n=>config.states[n]==="OK");
 $("enter").disabled=!valid.length||!!testing.size;
 $("count").classList.toggle("ok",valid.length>0);
 txt("count",testing.size?"Проверяю ключи…":valid.length?"Проверено · "+valid.length+"   /   Приоритет · "+config.providers[valid[0]][0]:"Активных ключей нет");
 $("checks").replaceChildren(...order.filter(n=>config.states[n]!=="Не задан"||n===selected).map(n=>{
  const b=node("button",config.providers[n][0]+" · "+(testing.has(n)?"Проверка…":config.states[n]),()=>select(n));
  if(config.states[n]==="OK")b.className="ok";return b;
 }));
 $("test").disabled=testing.has(selected);$("remove").disabled=testing.has(selected)||config.states[selected]==="Не задан";
 $("key").disabled=testing.has(selected);
 $("back").hidden=!active||!config.entered;
}
async function test(n){
 if(testing.has(n))return;
 const value=values[n]||{};testing.add(n);paint();
 const result=await rpc("test",{provider:n,...value});
 testing.delete(n);
 if(result.error){config.states[n]=result.error}else{
  config.states[n]=result.status;
  config.entered=result.entered;
  if(result.status==="OK"){
   delete values[n];if(selected===n){$("key").value="";}
  }
 }
 paint();
}
$("provider").onchange=e=>select(e.target.value);
$("nextKey").onclick=()=>select(order.find(n=>n!==selected&&!values[n]?.key&&config.states[n]==="Не задан")||order[(order.indexOf(selected)+1)%order.length]);
$("issue").onclick=()=>post("provider "+Object.keys(config.providers).indexOf(selected));
$("priority").onclick=()=>{order=[selected,...order.filter(p=>p!==selected)];paint()};
$("test").onclick=async()=>{keep();await test(selected)};
$("remove").onclick=async()=>{
 if(!confirm("Удалить ключ "+config.providers[selected][0]+" из этого профиля?"))return;
 const r=await rpc("remove",{provider:selected});if(r.error)return txt("count",r.error);
 config=r;delete values[selected];$("key").value="";paint();
};
function reveal(){
 $("gate").hidden=true;$("chat").hidden=false;active=true;place();render();
 const choices=order.filter(n=>config.states[n]==="OK").map(n=>new Option(config.providers[n][0],n));
 if(config.local_model?.selected)choices.unshift(new Option("Локальная Qwen · без облака","local"));
 $("active").replaceChildren(...choices);$("active").value=config.mode==="local"?"local":order.find(n=>config.states[n]==="OK")||"";
 txt("status","Профиль Linux · Secret Service");
 $("draft").focus();
}
async function enter(){
 keep();
 const toTest=order.filter(n=>values[n]?.key);
 if(toTest.length){await Promise.all(toTest.map(test));if(toTest.some(n=>config.states[n]!=="OK"))return txt("count","Сбой проверки. Исправь или очисти неподходящий ключ.")}
 const r=await rpc("enter",{order});if(r.error)return txt("count",r.error);
 config=r;sessions=r.sessions;if(!active)sid=sessions[0]?.id||"";
 reveal();
}
$("enter").onclick=enter;
$("active").onchange=async e=>{const n=e.target.value;if(n==="local")return enterLocal();if(!order.includes(n))return;order=[n,...order.filter(p=>p!==n)];await enter()};
$("keys").onclick=()=>{
 if(working)return;
 if(full)post("access off");
 silent();$("chat").hidden=true;$("gate").hidden=false;
 txt("first","УПРАВЛЕНИЕ КЛЮЧАМИ");txt("enter","Сохранить и вернуться");select(order[0]);place();
};
$("back").onclick=()=>{for(const n of Object.keys(values))delete values[n];$("key").value="";config.mode==="local"?enterLocal():enter()};
function render(){
 const row=sessions.find(r=>r.id===sid);
 $("history").replaceChildren(...sessions.map(r=>{
   const b=node("button",r.title,()=>{if(!working){sid=r.id;render()}});b.title=r.title;if(sid===r.id)b.className="selected";return b;
 }));
 if(!sessions.length)$("history").append(node("small","Здесь появятся ваши чаты"));
 const area=$("messages");area.replaceChildren();txt("latency","");
 if(!row){
   const empty=node("div","");empty.id="empty";
   const icon=new Image();icon.src="logo.png";empty.append(icon,node("h2","Чем помочь?"),node("p","Напишите вопрос или выберите инструмент."));area.append(empty);
 }
 for(const m of row?.messages||[])message(m);
 area.scrollTop=area.scrollHeight;
}
function message(m){
 const el=node("section","");el.className=m.role;
 m.text.split("\x60\x60\x60").forEach((part,i)=>el.append(i%2?node("pre",part):document.createTextNode(part)));
 if(m.model){const label=m.model+" · "+(m.ms/1000).toFixed(2)+" с";el.append(node("small",label));txt("latency",label)}
 const area=$("messages");area.append(el);area.scrollTop=area.scrollHeight;
}
$("new").onclick=()=>{if(!working){sid="";render();notice("");$("draft").focus()}};
$("access").onclick=()=>post("access "+(full?"off":"on"));
$("patrol").onclick=()=>post("desktop-avatar");
$("voice").onchange=()=>{if(!$("voice").checked)silent()};
let listening="off",polling=false,consent=false,epoch=0;
async function listen(mode){
 if(mode==="poll"&&(polling||listening==="off"))return;
 if(mode!=="off"&&mode!=="poll"&&!consent){
   if(!confirm("Включить микрофон? В режиме охоты фраза «Привет, Астра» начинает разговор. Звук распознаётся на ПК. В разговоре текст вопросов может передаваться выбранному API. Отключить микрофон можно кнопкой или голосом."))return;
   consent=true;
 }
 if(mode!=="poll")epoch++;
 const token=epoch;
 polling=true;
 const r=await rpc("listen",{mode,muted:talking||working||!$("gate").hidden||!$("resume").hidden});
 if(token!==epoch)return;
 polling=false;
 const old=listening;
 listening=r.mode||"off";
 if(r.error)consent=false;
 const label=r.info||r.error||({off:"Микрофон выключен",talk:"Слушаю команды",patrol:"Жду «Привет, Астра»"})[listening];
 if($("ears").textContent!==label)txt("ears",label);
 $("mute").hidden=listening==="off";
 $("mic").title=listening==="off"?"Начать разговор":"Отключить микрофон";
 $("mic").classList.toggle("accent",listening!=="off");
 if(old!==listening){
   if(!working&&!talking)mood(listening==="talk"?"listening":"idle");
   post("desk-mode "+listening);
   if(listening==="talk"&&!r.phrase&&!working&&!talking)say("Слушаю.");
 }
 if(listening==="patrol"&&(old!=="patrol"||mode==="patrol"))post("desktop-avatar");
 if(r.phrase&&listening==="talk"&&!working&&!talking&&active){
   const draft=$("draft").value;
   $("draft").value=r.phrase;$("send").requestSubmit();$("draft").value=draft;
 }
}
setInterval(()=>{if(listening!=="off")listen("poll")},280);
$("mic").onclick=()=>listen(listening==="off"?"talk":"off");
$("hunt").onclick=()=>listen("patrol");
$("mute").onclick=()=>listen("off");
$("web").onclick=()=>full?browser(true):notice("Для управления браузером включи «Полный доступ».");
$("closeweb").onclick=()=>browser(false);
$("go").onclick=()=>{const v=$("url").value;post("show "+(/^https?:\/\//i.test(v)?v:"https://www.google.com/search?q="+encodeURIComponent(v)))};
$("url").onkeydown=e=>{if(e.key==="Enter")$("go").click()};
$("resume").onclick=()=>post("resume-control");
$("give").onclick=()=>post("handoff");
$("webmic").onclick=()=>$("mic").click();
$("see").onclick=()=>{if(!full)return notice("Доступ к экрану отключён.");query="Что видно?";post("look 1 active")};
function local(text){
 const p=text.toLowerCase().replace(/^астра[, ]+/,"").replace(/[.!?]+$/,"");
 if(/^(покажи |открой )?квоты$/.test(p)){$("quota").click();return true}
 if(/^(?:(?:перейди|переходи|включи) (?:в )?)?(?:режим (?:охоты|патрулирования)|патруль)$/.test(p)){listen("patrol");return true}
 const boardPlan=window.browserIntent?.(text);
 if(boardPlan&&/^(opera|hint$|move$)/.test(boardPlan.mode)){
   notice("Я распознала шахматную команду. Управление доской ещё не подключено в Linux.");return true;
 }
 if(p==="свернись"){post("desktop-avatar");return true}
 if(/^(?:разверни|покажи|верни) (?:свой )?чат$/.test(p)){post("restore-chat");return true}
 if(/^закрой (?:свой |встроенный )?браузер$/.test(p)){post("close-browser");return true}
 const launch=p.match(/^(?:открой|запусти) (калькулятор|текстовый редактор|редактор текста|файловый менеджер)$/);
 if(launch){post("launch "+({калькулятор:"calculator","текстовый редактор":"editor","редактор текста":"editor","файловый менеджер":"files"})[launch[1]]);return true}
 if(/^(?:открой|запусти|покажи|включи|зайди в) (?:свой )?(?:облачный |встроенный )?браузер/.test(p)){$("web").click();return true}
 const search=p.match(/^(?:найди|поищи) (?:в интернете |в браузере )(.+)$/)||p.match(/^открой новую вкладку и пропиши (.+)$/);
 if(search){post("web https://www.google.com/search?q="+encodeURIComponent(search[1]));return true}
 if(/^(?:открой|перейди на) (?:вкладку )?(?:джемини|gemini)(?: вкладку)?$/.test(p)){post("web https://gemini.google.com/app");return true}
 return false;
}
$("stop").onclick=()=>{post("speak ");rpc("stop");notice("Останавливаю…")};
$("draft").onkeydown=e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();$("send").requestSubmit()}};
$("send").onsubmit=async e=>{
 e.preventDefault();const text=$("draft").value.trim();if(!text||working)return;
 $("draft").value="";notice("");if(local(text))return;
 working=true;silent();work(true);
 $("submit").hidden=true;$("stop").hidden=false;$("active").disabled=true;
 $("empty")?.remove();message({role:"user",text});notice("Готовлю ответ…");
 const r=await rpc("chat",{text,sid});
 streamId=null;working=false;$("submit").hidden=false;$("stop").hidden=true;$("active").disabled=false;
 if(r.error){work(false);notice(r.error);if(!$("draft").value)$("draft").value=text;render();return}
 sid=r.session.id;sessions=[r.session,...sessions.filter(s=>s.id!==sid)];render();notice("");
 afterDialogue=dialogueEmotion(text);if($("voice").checked)say(r.session.messages.at(-1).text);else {work(false);showEmotion()}
 setTimeout(()=>{if(!working&&!talking&&phase==="thinking"){work(false);showEmotion()}},2200);
};
function modal(title){txt("modalTitle",title);$("inside").replaceChildren();$("modal").showModal();return $("inside")}
$("closemodal").onclick=()=>$("modal").close();
$("quota").onclick=async()=>{
 const box=modal("Квоты и резерв");const r=await rpc("quotas");if(r.error)return box.append(r.error);
 for(const x of r.quotas.rows)box.append(node("p",x.label+" · "+({OK:"Ответила",COOLDOWN:"Пауза",NO_KEY:"Нет проверки",NO_ACCESS:"Нет доступа",UNTESTED:"Нет замера"})[x.state]+(x.http?" · HTTP "+x.http:"")+" · осталось "+(x.requests??"—")+(x.until>r.quotas.now?" до "+new Date(x.until*1000).toLocaleTimeString():"")));
 const cap=node("input","");cap.type="number";cap.min=0;cap.max=100000;cap.value=r.quotas.daily;
 box.append(node("label","Вызовов на модель в день · 0 — только лимиты API"),cap,node("button","Сохранить",async()=>{const a=await rpc("quotas",{daily:cap.valueAsNumber});if(!a.error)$("modal").close()}));
};
$("backup").onclick=async()=>{const r=await rpc("export");notice(r.message||r.error)};
function openChess(initial="",black=false){
 const box=modal("Шахматы · Stockfish");const img=new Image(),msg=node("p",""),fen=node("input",""),move=node("input","");
 move.placeholder="Ход, например e2e4";
 let linked=false,busy=false,stop=false;
 const controls=node("div",""),actions=node("div",""),source=node("small","Локальная тренировка"),flip=node("input","");
 flip.type="checkbox";flip.checked=black;
 const phaseLabel=node("label"," Чёрные внизу");phaseLabel.prepend(flip);
 fen.placeholder="Позиция FEN";
 msg.setAttribute("role","status");
 const cancel=node("button","Стоп · Esc",()=>{stop=true;rpc("opera-match",{mode:"stop"})});
 cancel.disabled=true;cancel.className="danger";
 const draw=r=>{
   msg.textContent=r.message||r.error;
   if(r.svg&&fen.value!==r.fen){img.src="data:image/svg+xml;base64,"+r.svg;fen.value=r.fen}
 };
 async function play(mode){
   if(busy)return;
   if(linked&&["play","manual","hint"].includes(mode))return opera(mode==="play"?"step":mode);
   if(linked)return;
   busy=true;
   try{draw(await rpc("chess",{mode,fen:fen.value,move:move.value.trim()}))}
   finally{busy=false}
 }
 function sync(){
   source.textContent=linked?"Opera · ходы отправляются на доску бота":"Локальная тренировка";
   flip.disabled=fen.readOnly=linked||busy;
   connect.textContent=linked?"Отвязать Opera":"Связать с Opera";
   for(const b of box.querySelectorAll("button"))b.disabled=b===cancel?!busy:busy||linked&&b.dataset.local==="true";
 }
 async function opera(mode){
   if(busy)return;
   if(!full||!$("resume").hidden){msg.textContent="Для игры в Opera включите полный доступ и верните управление Астре.";return}
   busy=true;stop=false;sync();work(true);msg.textContent="Проверяю доску в Opera…";
   const close=()=>cancel.click();
   $("modal").addEventListener("close",close);
   try{
     if(mode==="single")mode="step";
     for(let next=mode;;){
       const r=await rpc("opera-match",{mode:next,black:flip.checked,expected:linked?fen.value:"",move:move.value.trim()});
       draw(r);
       if(!r.running){
         linked=!!r.fen&&!r.over&&!r.paused&&!r.error;
         if(mode==="sync"&&initial==="single"&&linked){initial="";next="step";continue}
         if(r.result)source.textContent=r.message;
         notice(msg.textContent);break
       }
       await new Promise(resolve=>setTimeout(resolve,480));
       next=stop||!full||!$("modal").open?"stop":"status";
     }
   }finally{
     $("modal").removeEventListener("close",close);
     busy=false;sync();work(false)
   }
 }
 const connect=node("button","Связать с Opera",()=>{if(linked){linked=false;sync()}else opera("sync")});
 controls.append(connect,node("button","Доиграть в Opera",()=>opera("run")),cancel);
 controls.children[1].className="primary";
 box.append(source,img,msg,controls,phaseLabel,fen,move,actions);
 for(const [k,v] of Object.entries({manual:"Мой ход",hint:"Подсказка",play:"Ход Астры",puzzle:"Задача",new:"Сначала"})){
   const b=node("button",v,()=>play(k));b.dataset.local=String(k==="puzzle"||k==="new");actions.append(b);
 }
 if(!config.modules.opera){controls.hidden=phaseLabel.hidden=true}
 else box.append(node("small","Откройте видимую доску Chess.com с ботом. При смене окна Астра остановится."));
 if(initial)opera(initial==="single"?"sync":initial);else play("new");
};
$("chess").onclick=()=>openChess();
(async()=>{
 place();config=await rpc("init");
 if(config.error)return txt("status",config.error);
 order=config.order.slice();
 for(const p of order)$("provider").add(new Option(config.providers[p][0]+" · "+config.providers[p][1],p));
 for(const [index,n] of Object.keys(config.providers).entries()){
   const b=node("button",config.providers[n][0]+" ↗",()=>{select(n);post("provider "+index)});
   b.dataset.slot=n;b.title="Регистрация и создание API-ключа · "+config.providers[n][0];$("signups").append(b);
 }
 select(order[0]);updateLocal(config.local_model);post("ui-ready");txt("status","Профиль Linux · Secret Service");
 for(const [id,module] of Object.entries({chess:"chess_lib",see:"vision",backup:"tools"})){
  if(!config.modules[module]){$(id).disabled=true;$(id).title="Не установлено"}
 }
 if(config.mode==="local"){if(localIsReady(config.local_model))await enterLocal();return}
 const saved=order.filter(p=>config.states[p]==="Сохранён");
 if(saved.length){await Promise.all(saved.map(test));if(saved.some(n=>config.states[n]==="OK"))await enter()}
})();
$("credits").onclick=()=>{const box=modal("Astra OS · авторство и лицензии");
 const creator=node("p","© 2026 Николай Юрчик · Astra OS · Nikolay123d\nАвтор оригинальной программной оболочки. Сторонние компоненты сохраняют собственных правообладателей и лицензии.");creator.style.whiteSpace="pre-line";
 const credits=node("p","3D: Cat-Eared Maid Gunner - PNG to STL - Snapshapy\nBen Vidal (https://sketchfab.com/benvidal18)\nhttps://sketchfab.com/3d-models/cat-eared-maid-gunner-png-to-stl-snapshapy-f5ef3c1dab814f798a510010f5b2022e\nCC BY 4.0 · https://creativecommons.org/licenses/by/4.0/\nСетка упрощена, исходная текстура сохранена; добавлены анимация и рабочее место на Three.js. Автор исходной модели не связан с приложением.\n\nThree.js — MIT, © 2010–2023 three.js authors.\nmeshoptimizer — MIT, © 2016–2023 Arseny Kapoulkine.\nfflate — MIT; исходное уведомление включено в пакет.\nVosk и vosk-model-small-ru-0.22 — Apache-2.0, Alpha Cephei.\nЛокальные модели и runtime распространяются отдельно с условиями их правообладателей.");credits.style.cssText="white-space:pre-wrap;overflow-wrap:anywhere";
 box.append(creator,node("p","Пользовательское соглашение, конфиденциальность и права: https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/legal.html"),node("button","Открыть соглашение в браузере",()=>post("legal")),credits);
};

function localIsReady(info){return !!(info?.runtime_ready&&info.selected&&info.available?.some(m=>m.id===info.selected&&m.installed))}
function updateLocal(info){if(!config||!info||info.error&&!Array.isArray(info.available))return;config.local_model=info;
 $("enterLocal").disabled=!localIsReady(info);
 txt("localReady",localIsReady(info)?"Локальная модель готова · облачный резерв отключён":info.error||"Выберите и установите модель.");}
async function enterLocal(){const r=await rpc("enter-local");if(r.error)return txt("localReady",r.error);config=r;sessions=r.sessions;if(!active)sid=sessions[0]?.id||"";reveal();txt("status","Локальная модель · без облачного резерва");}
$("enterLocal").onclick=enterLocal;
async function showModels(){if(working)return;const box=modal("Локальные модели");const intro=node("p","Модель скачивается только после подтверждения. Генерация работает на этом компьютере; автоматических облачных запросов нет. Для внешнего поиска и облачного режима нужны отдельные действия.");const body=node("div","");box.append(intro,body);
 async function renderModels(){if(!$("modal").open||$("modalTitle").textContent!=="Локальные модели")return;
  const r=await rpc("local-status");if(!box.isConnected||!$("modal").open||$("modalTitle").textContent!=="Локальные модели")return;
  if(r.error&&!Array.isArray(r.available)){body.replaceChildren(node("p",r.error));return}
  updateLocal(r);body.replaceChildren(node("p",r.error||[({idle:"Выберите модель",downloading:"Загрузка",ready:"Готово",error:"Ошибка"}[r.state]||r.state||""),r.progress!==undefined?String(r.progress)+"%":""].filter(Boolean).join(" · ")));
  for(const m of r.available||[]){const row=node("p",m.label+" · "+(m.installed?"Установлена":(m.bytes?(m.bytes/1e9).toFixed(2)+" GB":"Не установлена"))+(m.id===r.selected?" · Выбрана":""));
   const b=node("button",m.installed?"Выбрать":"Скачать и установить",async()=>{
      if(!m.installed&&!confirm("Скачать модель и установить локальный runtime? Потребуется интернет и место на диске."))return;
      b.disabled=true;const x=await rpc(m.installed?"local-select":"local-install",{model_id:m.id});if(x.error)notice(x.error);await renderModels();});
   b.disabled=r.state==="downloading"||r.state==="installing"||(m.installed&&r.selected===m.id);body.append(row,b);}
   body.append(node("button","Войти в локальный чат",async()=>{if(!localIsReady(r))return;$("modal").close();await enterLocal()}));body.lastElementChild.disabled=!localIsReady(r);
 }
 await renderModels();const timer=setInterval(renderModels,1500);$("modal").addEventListener("close",()=>clearInterval(timer),{once:true});
}
$("localSetup").onclick=showModels;$("localModels").onclick=showModels;
$("memory").onclick=async()=>{if(working)return;const box=modal("Память и характер");let offset=0;
 function info(text){notice(text)}
 async function refresh(action="list",extra={}){const r=await rpc("memory",{action,offset,...extra});if(r.error)return info(r.error);
  box.replaceChildren(node("p","Хранится на этом ПК в зашифрованном профиле. Долговременные записи не отправляются облачному API автоматически. Отключение памяти прекращает запись и подбор, но не удаляет историю чатов."));
  box.append(node("button",r.enabled?"Отключить память":"Включить память",()=>refresh("enabled",{enabled:!r.enabled})));
  const timezone=node("input","");timezone.value=r.timezone;timezone.placeholder="Europe/Prague";box.append(node("p","Часовой пояс (IANA)"),timezone,node("button","Применить",()=>refresh("timezone",{timezone:timezone.value})));
  box.append(node("h3","Характер Астры"));const fields={},labels={name:"Имя",biography:"Биография",personality:"Характер",humor:"Юмор",friendliness:"Дружелюбие",initiative:"Инициативность",speaking_style:"Стиль речи",user_relationship:"Общение с пользователем",preferences:"Предпочтения"};for(const [k,v] of Object.entries(r.persona)){const n=node("input","");n.value=v;n.maxLength=180;fields[k]=n;box.append(node("label",labels[k]||k),n)}
  box.append(node("button","Сохранить характер",()=>refresh("persona",{persona:Object.fromEntries(Object.entries(fields).map(([k,v])=>[k,v.value]))})),node("button","Исходный характер",()=>refresh("reset-persona")));
  box.append(node("h3",`Записи памяти · ${r.count}`));
  for(const item of r.records){const row=node("p",item.kind+" · "+item.event_day+" · "+item.source+" · "+(item.status==="candidate"?"На проверке":"Подтверждена пользователем"));const input=node("input","");input.value=item.text;input.maxLength=360;box.append(row,input,node("button","Исправить",()=>refresh("edit",{id:item.id,text:input.value})),node("button","Удалить",()=>refresh("delete",{id:item.id})));}
  if(offset>0)box.append(node("button","Предыдущие",()=>{offset=Math.max(0,offset-100);refresh()}));if(r.count>offset+100)box.append(node("button","Следующие",()=>{offset+=100;refresh()}));
  box.append(node("button","Удалить всю долговременную память",()=>{if(confirm("Удалить все долговременные записи? История чатов останется отдельно.")){offset=0;refresh("clear",{confirm:true})}}));
  box.append(node("h3","Навыки Linux"),node("p",Object.entries(r.skills).map(([k,v])=>k+": "+(v.available?"доступно при указанном разрешении":"не подключено")).join(" · ")));
 }
 await refresh();};

const reminderQueue=new Set();let reminderBusy=false;
async function reminderPulse(){if(!active||!config?.entered||reminderBusy||working||talking)return;reminderBusy=true;
 try{const r=await rpc("reminders",{action:"due"});for(const item of r.records||[]){
  if(reminderQueue.has(item.id))continue;reminderQueue.add(item.id);const box=node("div","");box.setAttribute("role","alert");box.append(node("strong","Напоминание: "+item.text),node("button","Понятно",async()=>{const a=await rpc("reminders",{action:"ack",id:item.id});if(a.ok){box.remove();reminderQueue.delete(item.id)}}));
  $("notice").before(box);if($("voice").checked&&!talking)say("Напоминание. "+item.text);
 }}finally{reminderBusy=false}}
setInterval(reminderPulse,10000);
$("reminders").onclick=async()=>{const box=modal("Локальные напоминания");const r=await rpc("reminders",{action:"list"});box.append(node("p","Астра проверяет напоминания, пока открыта; после перезапуска покажет просроченные. Например: «напомни через 5 минут про чай»."));
 for(const row of r.records||[]){const p=node("p",new Date(row.due*1000).toLocaleString()+" · "+row.text);const b=node("button","Удалить",async()=>{const a=await rpc("reminders",{action:"delete",id:row.id});if(a.ok){p.remove();b.remove()}});box.append(p,b)}
};
