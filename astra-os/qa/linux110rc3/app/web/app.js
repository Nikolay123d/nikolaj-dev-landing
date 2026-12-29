'use strict';
const $=id=>document.getElementById(id),host=window.chrome.webview,post=x=>host.postMessage(x);
const pending=new Map(),values={},testing=new Set(),pendingKeys=new Set();
let number=0,config,order=[],selected="",sessions=[],sid="",active=false,full=false,working=false,phase="idle",talking=false,task=0,query="",web=false;
const txt=(id,s)=>$(id).textContent=s;
function node(type,text,action){
 const el=document.createElement(type);el.textContent=text;if(action)el.onclick=action;return el;
}
function rpc(op,data={},onDelta){
 const i=++number;
 return new Promise(res=>{
  const alarm=setTimeout(()=>{pending.delete(i);res({error:"Истекло время ожидания."});},op==="test"?22000:op==="reminders-due"?10000:125000);
  pending.set(i,{finish:r=>{clearTimeout(alarm);res(r)},onDelta});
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
let reactionTimer,restTimer,deferredMood="";
function react(name,ms=1750){
 if(working||talking)return;
 mood(name);
 reactionTimer=setTimeout(()=>{if(!working&&!talking&&phase===name)mood(listening==="talk"?"listening":"idle")},ms);
}
function restSoon(){
 clearTimeout(restTimer);
 if(phase==="sleeping"){mood("idle");return}
 restTimer=setTimeout(()=>{
   if(active&&!working&&!talking&&phase==="idle"&&listening==="off"&&!document.hidden&&!web&&$("gate").hidden&&!document.querySelector("dialog[open]"))mood("sleeping");
 },120000);
}
for(const name of ["pointerdown","keydown","visibilitychange"])document.addEventListener(name,restSoon);
function actor(s){frame.contentWindow.postMessage(s,"*")}
function mood(name){
 clearTimeout(reactionTimer);
 phase=name==="speaking"?"talking":name==="acting"?"working":name;
 txt("phase",({idle:"Готова",thinking:"Обдумываю",talking:"Говорю",working:"Выполняю",listening:"Слушаю",happy:"Рада помочь",surprised:"Удивлена",playful:"В игривом настроении",sleeping:"Отдыхаю"})[phase]);
 if(phase==="idle")restSoon();
 $("avatar").dataset.emotion=phase;
 // Legacy desktop hosts still expect the speech and action channel names.
 name=phase==="talking"?"speaking":phase==="working"?"acting":phase;
 post("desk-state "+name+" 0");actor(name+" 0");
}
let sit;
function work(on){
 clearTimeout(sit);
 if(on){
  post("desk-work "+(++task));post("desk-badge think");actor("office alert");mood("thinking");
  sit=setTimeout(()=>actor("office sit"),480);
 }else{
  post("desk-work 0");post("desk-badge none");actor("office dismiss");mood(listening==="talk"?"listening":"idle");
  if(deferredMood&&!talking&&!working){react(deferredMood);deferredMood=""}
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
 if(tag==="reply"){
   const msg=JSON.parse(v),entry=pending.get(msg.i);
   if(!entry)return;
   if(typeof msg.delta==="string"){entry.onDelta?.(msg.delta,!!msg.restart);return}
   pending.delete(msg.i);entry.finish(msg);return;
 }
 if(tag==="model-picked"&&$("modelDialog").open){
  if(v==="1")refreshModels();
  else txt("modelStatus",v==="0"?"Выбор отменён.":v);
  return;
 }
 if(tag==="fatal"){txt("status",v);return}
 if(tag==="access"){full=v==="on";permission();if(!full&&web)browser(false);return}
 if(tag==="talking"){talking=v==="1";if(talking)mood("speaking");else if(!working)work(false);return}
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
 if(["appstatus","error","launched","windowname"].includes(tag)){
   notice(v);if(!working&&!talking)mood("idle");
   if(listening==="talk"&&!working&&!talking&&v&&v.length<280&&!/голосовой пакет/.test(v))say(v);
 }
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
 txt("count",testing.size?"Проверяю ключи…":pendingKeys.size?"Ключ проверен. Нажми «"+$("enter").textContent+"» для сохранения.":valid.length?"Проверено · "+valid.length+"   /   Приоритет · "+config.providers[valid[0]][0]:"Активных ключей нет");
 $("checks").replaceChildren(...order.filter(n=>config.states[n]!=="Не задан"||n===selected).map(n=>{
  const b=node("button",config.providers[n][0]+" · "+(testing.has(n)?"Проверка…":config.states[n]),()=>select(n));
  if(config.states[n]==="OK")b.className="ok";return b;
 }));
 $("test").disabled=testing.has(selected);$("remove").disabled=testing.has(selected)||config.states[selected]==="Не задан";
 $("key").disabled=testing.has(selected);
 $("back").hidden=!active||!config.entered;
 $("returnHome").hidden=!$("back").hidden;
 $("back").disabled=$("returnHome").disabled=!!testing.size;
}
async function test(n){
 if(testing.has(n))return;
 const value=values[n]||{};testing.add(n);paint();
 const result=await rpc("test",{provider:n,...value});
 testing.delete(n);
 if(result.error){config.states[n]=result.error}else{
  config.states[n]=result.status;
  config.entered=result.entered;
  if(result.status==="OK"&&value.key)pendingKeys.add(n);else pendingKeys.delete(n);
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
 config=r;delete values[selected];pendingKeys.delete(selected);$("key").value="";paint();
};
function reveal(){
 if($("modelDialog").open)$("modelDialog").close();
 $("gate").hidden=true;$("chat").hidden=false;active=true;place();render();
 const localOnly=config.mode==="local";
 $("active").replaceChildren(...(localOnly?[]:order.filter(n=>config.states[n]==="OK").map(n=>new Option(config.providers[n][0],n))));
 if(!$("active").length)$("active").add(new Option(config.localName||"Локальная модель",""));
 $("active").disabled=localOnly;
 $("active").title=localOnly?"Для смены модели открой «Модели ИИ»":"Основной облачный провайдер";
 $("active").setAttribute("aria-label",$("active").title);
 txt("status",modeText());
 restSoon();
 pollReminders();
 $("draft").focus();
}
function modeText(){
 if(config.mode==="local")return "На этом ПК · "+(config.localName||"Локальная модель");
 if(config.mode==="hybrid")return "Гибридный режим · "+(config.localName||"ПК и облако");
 return config.mode==="cloud"?"Облачный режим":"Профиль Linux · Secret Service";
}
let enterHybrid=false;
async function enter(){
 keep();
 const toTest=order.filter(n=>values[n]?.key);
 if(toTest.length){await Promise.all(toTest.map(test));if(toTest.some(n=>config.states[n]!=="OK"))return txt("count","Сбой проверки. Исправь или очисти неподходящий ключ.")}
 let r=await rpc("enter",{order});
 if(r.error){if($("setup").hidden)notice(r.error);else txt("count",r.error);return}
 pendingKeys.clear();
 if(enterHybrid){
  enterHybrid=false;
  const hybrid=await rpc("mode",{mode:"hybrid"});
  if(hybrid.error){
   const restored=await rpc("mode",{mode:"local"});
   if(restored.error){txt("count",hybrid.error);return}
   useProfile(restored);notice(hybrid.error);return;
  }
  r=hybrid;
 }
 useProfile(r);
}
$("enter").onclick=enter;
$("active").onchange=async e=>{
 if(config.mode==="local")return;
 const n=e.target.value;enterHybrid=config.mode==="hybrid";
 order=[n,...order.filter(p=>p!==n)];await enter();
};
function showKeys(hybrid=false){
 if(working||connecting)return;
 enterHybrid=hybrid;
 if(full)post("access off");
 if($("modelDialog").open)$("modelDialog").close();
 silent();$("chat").hidden=true;$("gate").hidden=false;$("home").hidden=true;$("setup").hidden=false;
 txt("first",hybrid?"ОБЛАЧНЫЙ РЕЗЕРВ":active?"УПРАВЛЕНИЕ КЛЮЧАМИ":"ОБЛАЧНЫЙ РЕЖИМ");
 txt("enter",hybrid?"Включить гибридный режим":active?"Включить облако":"Подключить и войти в чат");select(order[0]);$("gate").scrollTop=0;place();
}
$("keys").onclick=()=>showKeys(config.mode==="hybrid");
function clearKeys(){enterHybrid=false;for(const n of Object.keys(values))delete values[n];$("key").value=""}
$("back").onclick=()=>{clearKeys();reveal()};
$("returnHome").onclick=()=>{clearKeys();$("setup").hidden=true;$("home").hidden=false;place()};
$("chooseCloud").onclick=()=>showKeys();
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
   if(!confirm("Включить микрофон? В режиме охоты фраза «Привет, Астра» начинает разговор. Звук распознаётся на ПК. В облачном и гибридном режимах текст вопросов может передаваться выбранному API. Отключить микрофон можно кнопкой или голосом."))return;
   consent=true;
 }
 if(mode!=="poll")epoch++;
 const token=epoch;
 polling=true;
 const r=await rpc("listen",{mode,muted:talking||working||!$("gate").hidden||!$("resume").hidden||$("modelDialog").open||$("profileDialog").open||connecting});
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
   post("desk-mode "+(listening==="talk"?"talk":"patrol"));
   if(listening==="talk"&&!r.phrase&&!working&&!talking)say("Слушаю.");
 }
 if(listening==="patrol"&&(old!=="patrol"||mode==="patrol"))post("desktop-avatar");
 if(r.phrase&&listening==="talk"&&!working&&!talking&&active&&$("gate").hidden&&!$("modelDialog").open&&!$("profileDialog").open&&!connecting){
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
const reminderQueue=[];
let checkingReminders=false;
function displayReminder(){
 const line=reminderQueue[0]||"";
 txt("reminderText",line);$("reminder").hidden=!line;
 if(!line)return;
 react("surprised");
 if(!working&&!talking&&!web&&$("voice").checked&&$("gate").hidden&&!document.querySelector("dialog[open]"))say("Напоминаю. "+line);
}
$("reminderOk").onclick=()=>{reminderQueue.shift();displayReminder()};
async function pollReminders(){
 if(!config?.reminders||!active||!$("gate").hidden||checkingReminders||working||talking||web||document.querySelector("dialog[open]"))return;
 checkingReminders=true;
 try{
   const r=await rpc("reminders-due");
   if(!Array.isArray(r.items))return;
   const wasEmpty=!reminderQueue.length;
   for(const line of r.items)if(typeof line==="string"&&line.trim())reminderQueue.push(line.trim());
   if(wasEmpty&&reminderQueue.length)displayReminder();
 }finally{checkingReminders=false}
}
setInterval(pollReminders,15000);

// Skill arguments are data, never shell commands or another parsed intent.
const allowedSkills=Object.freeze({
 open_browser:"Открой браузер",open_application:"Открой ",window_control:"Переключись на окно ",
 search_web:"Поищи в интернете ",chess_control:"Оцени позицию в браузере",
 patrol_mode:"Режим патрулирования",conversation_mode:"Включи разговорный режим"
});
function runSkill(skill){
 const {name,argument=""}=skill;
 if(typeof name!=="string"||!Object.hasOwn(allowedSkills,name)||typeof argument!=="string")return notice("Не узнала инструмент. Уточни действие.");
 if(!active||!$("gate").hidden||document.querySelector("dialog[open]")||!$("resume").hidden)return notice("Верни управление Астре и повтори команду.");
 if(["open_application","window_control","chess_control"].includes(name))return notice("Этот инструмент пока недоступен в Linux.");
 const controls=!["open_browser","search_web","patrol_mode","conversation_mode"].includes(name);
 if(controls&&!full)return notice("Для этого действия включи «Полный доступ».");
 const param=argument.trim(),prefix=allowedSkills[name];
 if(!prefix.endsWith(" ")&&argument!=="")return notice("Уточни действие.");
 if(/[\x00-\x1f\x7f|]/.test(argument))return notice("Уточни название или запрос.");
 if(name==="open_application"&&!/^(блокнот|калькулятор|opera|chrome|edge|notepad|calculator)$/iu.test(param))return notice("Назови приложение из каталога.");
 if(name==="window_control"&&!/^[\p{L}\p{N}_ .-]{2,60}$/u.test(param))return notice("Уточни заголовок окна.");
 if(name==="search_web"&&!/^[\p{L}\p{N}_ ?!.,+-]{2,160}$/u.test(param))return notice("Уточни поисковый запрос.");
 const command=prefix+(prefix.endsWith(" ")?param:"");
 notice("");react("working",3200);
 if(!local(command,name))notice("Не получилось определить действие. Уточни команду.");
}
let stopping=false;
function local(text,skill=""){
 const p=text.toLowerCase().replace(/^астра[, ]+/,"").replace(/[.!?]+$/,"");
 if(skill&&(!active||!$("gate").hidden||!$("resume").hidden))return false;
 if(skill==="open_browser"||skill==="search_web"){post("confirm-web "+(skill==="open_browser"?"":text.slice("Поищи в интернете ".length)));return true}
 if(/^(?:включи |начни )?(?:разговорный режим|голосовой (?:режим|чат)|разговор)$/.test(p)){listen("talk");return true}
 if(/^(?:открой|покажи|выведи)(?: мне)?(?: на экран)?(?: свои| свои личные| твои| свой| твой)? (?:фото|фотографии|фотки|альбом|фотоальбом)(?: астры| на экране| на экран)?$/.test(p.replace(/\s+/g," ").trim())){
   if(web)browser(false);
   openProfile("galleryTab");return true;
 }
 if(/^(?:покажи|открой) (?:свою )?(?:память|характер и память)$/.test(p)){openProfile("memoryTab");return true}
 if(/^(покажи |открой )?квоты$/.test(p)){$("quota").click();return true}
 if(/^(?:(?:перейди|переходи|включи) (?:в )?)?(?:режим (?:охоты|патрулирования)|патруль)$/.test(p)){listen("patrol");return true}
 if(p==="свернись"){post("desktop-avatar");return true}
 const boardPlan=window.browserIntent?.(text);
 if(boardPlan&&/^(opera|hint$|move$)/.test(boardPlan.mode)){
   notice("Я распознала шахматную команду. Управление доской ещё не подключено в Linux.");return true;
 }
 if(/^(?:открой|запусти|покажи|включи|зайди в) (?:свой )?(?:облачный |встроенный )?браузер/.test(p)){$("web").click();return true}
 const search=p.match(/^(?:найди|поищи) (?:в интернете |в браузере |в сети )(.+)$/)||p.match(/^открой новую вкладку и пропиши (.+)$/);
 if(search){post("web https://www.google.com/search?q="+encodeURIComponent(search[1]));return true}
 if(/^(?:открой|перейди на) (?:вкладку )?(?:джемини|gemini)(?: вкладку)?$/.test(p)){post("web https://gemini.google.com/app");return true}
 return false;
}
$("stop").onclick=()=>{stopping=true;post("speak ");rpc("stop");notice("Останавливаю…")};
$("draft").onkeydown=e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();$("send").requestSubmit()}};
$("send").onsubmit=async e=>{
 e.preventDefault();const text=$("draft").value.trim();if(!text||working||connecting||!active||!$("gate").hidden||$("modelDialog").open||$("profileDialog").open)return;
 $("draft").value="";notice("");if(local(text))return;
 working=true;stopping=false;deferredMood="";silent();work(true);
 $("submit").hidden=true;$("stop").hidden=false;$("active").disabled=true;
 $("empty")?.remove();message({role:"user",text});notice("Готовлю ответ…");
 const area=$("messages");
 let partial=null;
 const r=await rpc("chat",{text,sid},(delta,restart)=>{
   if(stopping)return;
   if(restart){partial?.remove();partial=null;notice("Проверяю другой вариант…")}
   if(!delta)return;
   const follow=area.scrollHeight-area.scrollTop-area.clientHeight<48;
   if(!partial){
      partial=node("section","");partial.className="assistant streaming";
      area.append(partial);notice("");mood("working");post("desk-badge type");
   }
   partial.textContent+=delta;
   if(follow)area.scrollTop=area.scrollHeight;
 });
 partial?.remove();
 working=false;$("submit").hidden=false;$("stop").hidden=true;$("active").disabled=config.mode==="local";
 if(stopping){work(false);notice("Остановила ответ.");if(!$("draft").value)$("draft").value=text;render();return}
 if(r.skill&&!r.error){work(false);runSkill(r.skill);return}
 if(r.error||!r.session?.messages?.length){work(false);react("surprised");notice(r.error||"Не получила ответ. Попробуй ещё раз.");if(!$("draft").value)$("draft").value=text;render();return}
 sid=r.session.id;sessions=[r.session,...sessions.filter(s=>s.id!==sid)];render();notice(r.warning||"");
 deferredMood=["playful","surprised","happy"].includes(r.emotion)?r.emotion:/шутк|анекдот|рассмеши|joke/i.test(text)?"playful":"happy";
 if($("voice").checked)say(r.session.messages.at(-1).text);else work(false);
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
function openChess(initial="",plan={}){
 const box=modal("Шахматы · Stockfish");const img=new Image(),msg=node("p",""),fen=node("input",""),move=node("input","");
 move.placeholder="Ход, например e2e4";
 let linked=false,busy=false,stop=false,page="",app="",manualSide=!!plan.explicit,copy=false;
 const controls=node("div",""),actions=node("div",""),source=node("small","Локальная тренировка"),flip=node("input","");
 flip.type="checkbox";flip.checked=!!plan.black;flip.onchange=()=>{manualSide=true};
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
   source.textContent=linked?"Связано с браузером · "+app:copy?"Копия позиции · без ходов на сайте":"Локальная тренировка";
   flip.disabled=fen.readOnly=linked||busy;
   connect.textContent=linked?"Отвязать доску":"Связать с браузером";
   for(const b of box.querySelectorAll("button"))b.disabled=b===cancel?!busy:busy||linked&&b.dataset.local==="true";
 }
 async function opera(mode){
   if(busy)return;
   if(!full||!$("resume").hidden){msg.textContent="Для игры в браузере включите полный доступ и верните управление Астре.";return}
   busy=true;stop=false;sync();work(true);msg.textContent="Проверяю активную вкладку…";
   const close=()=>cancel.click();
   $("modal").addEventListener("close",close);
   try{
     const fresh=!!plan.fresh&&mode==="run";plan.fresh=false;
     const bound=linked&&mode!=="snapshot"&&!fresh;
     for(let next=mode;;){
       const r=await rpc("opera-match",next!==mode?{mode:next}:{mode,active:!fresh&&!["open","new"].includes(mode),fresh,
         black:flip.checked,autoSide:!bound&&!manualSide,expected:bound?fen.value:"",page:bound?page:"",
         browser:bound?app:plan.browser||"",analyse:mode==="hint"||mode==="run",move:mode==="manual"?move.value.trim():""});
       draw(r);
       if(!r.running){
         copy=!!r.copyOnly;
         linked=!!r.fen&&!copy&&!r.over&&!r.paused&&!r.error;
         if(r.fen){flip.checked=!!r.black;app=r.app||"";page=r.page||""}
         else{img.removeAttribute("src");fen.value=""}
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
 const connect=node("button","Связать с браузером",()=>{if(linked){linked=false;copy=true;sync()}else opera("sync")});
 controls.append(connect,node("button","Продолжить в браузере",()=>opera("run")),node("button","Считать доску",()=>opera("snapshot")),cancel);
 controls.children[1].className="primary";
 box.append(source,img,msg,controls,phaseLabel,fen,move,actions);
 for(const [k,v] of Object.entries({manual:"Мой ход",hint:"Подсказка",play:"Ход Астры",puzzle:"Задача",new:"Сначала"})){
   const b=node("button",v,()=>play(k));b.dataset.local=String(k==="puzzle"||k==="new");actions.append(b);
 }
 if(!config.modules.opera){controls.hidden=phaseLabel.hidden=true}
 else box.append(node("small","Покажите всю доску в активной вкладке. Для остановки нажмите Esc. Используйте движок там, где он разрешён. На Chess.com против людей это запрещено."));
 if(initial)opera(initial);else play("new");
};
$("chess").onclick=()=>openChess();
const profileTabs=["personaTab","memoryTab","galleryTab"];
const bioFields=["name","persona","biography","scenario","speaking_style","personality","user_relationship","humor","friendliness","initiative","preferences"];
let photos=[],photoIndex=0,profileBusy=false,profileDirty=false,profileEpoch=0;
function selectProfileTab(id){
 for(const key of profileTabs){
  const b=$(key);
  b.setAttribute("aria-pressed",String(key===id));
  $(b.getAttribute("aria-controls")).hidden=key!==id;
 }
 $("profileBody").scrollTop=0;txt("profileStatus","");
}
for(const id of profileTabs)$(id).onclick=()=>selectProfileTab(id);
function displayPhoto(n){
 if(!photos.length)return;
 photoIndex=(n+photos.length)%photos.length;
 const photo=photos[photoIndex];
 $("photoLarge").src=photo.src;$("photoLarge").alt=photo.name;
 txt("photoLabel",(photoIndex+1)+" / "+photos.length+" · "+photo.name);
 $("photoPrev").disabled=$("photoNext").disabled=photos.length===1;
 if(!$("photoViewer").open)$("photoViewer").showModal();
}
function renderProfile(r,fields){
 if(fields){
  const legacy={biography:"story",speaking_style:"style"};
  for(const key of bioFields)$(key).value=r[key]??r[legacy[key]]??r.defaults?.[key]??"";
  profileDirty=false;
 }
 $("memoryEnabled").checked=!!r.enabled;
 const items=r.items||[],activity=r.activity||[];
 txt("factsCount","Записи · "+items.length);$("clearMemory").disabled=!(items.length+activity.length);
 $("activityTitle").hidden=!activity.length;
 for(const [id,list] of [["facts",items],["activity",activity]])$(id).replaceChildren(...list.map(item=>{
  const row=node("div","");row.className="modelRow";
  const info=node("div","");
  const scope=item.private===false?"Доступно для облачного контекста":"Только на этом ПК";
  const when=Date.parse(item.time);
  const stamp=Number.isFinite(when)?new Date(when).toLocaleString("ru-RU",{day:"2-digit",month:"short",hour:"2-digit",minute:"2-digit"}):"";
  const label=[item.kind,stamp,item.source,item.confirmed===false?"Не подтверждено":item.confirmed===true?"Источник указан":"",scope].filter(Boolean).join(" · ");
  info.append(node("small",label),node("p",item.text));
  const remove=node("button","Удалить",()=>{if(confirm("Удалить эту запись из памяти?"))syncProfile({remove:item.id})});
  row.append(info,remove);
  if(id==="facts"&&r.enabled){const edit=node("button","Исправить",()=>{const value=prompt("Новый текст записи",item.text);if(value!==null&&value.trim()&&value!==item.text)syncProfile({edit:{id:item.id,text:value.trim()}})});row.append(edit)}
  return row;
 }));
 if(!items.length)$("facts").append(node("p","Здесь появятся сохранённые сведения и предпочтения."));
 photos=(r.photos||[]).filter(photo=>/^data:image\/(?:jpeg|png);base64,/.test(photo.src));
 txt("photoCount","Фотографии · "+photos.length+" / 8");
 $("addPhoto").disabled=photos.length>=8;
 $("gallery").replaceChildren(...photos.map((photo,i)=>{
  const b=node("button","",()=>displayPhoto(i)),image=new Image();
  image.src=photo.src;image.alt=photo.name;
  b.append(image,node("span",photo.name));return b;
 }));
 if(!photos.length)$("gallery").append(node("p","Альбом пока пуст. Добавь первую фотографию Астры."));
}
async function syncProfile(data={},fields=false){
 if(profileBusy)return;
 const epoch=profileEpoch;
 profileBusy=true;$("profileBody").inert=true;
 txt("profileStatus",Object.keys(data).length?"Сохраняю…":"Читаю профиль…");
 const r=await rpc("memory",data);
 if(epoch!==profileEpoch)return;
 profileBusy=false;
 if(r.error){
  if("enabled" in data)$("memoryEnabled").checked=!data.enabled;
  $("profileBody").inert=!Object.keys(data).length;
  txt("profileStatus",r.error);
  return;
 }
 renderProfile(r,fields);
 $("profileBody").inert=false;
 txt("profileStatus",Object.keys(data).length?"Сохранено в профиле.":"");
}
function openProfile(id="personaTab"){
 if(!active||working||connecting||$("modal").open||$("modelDialog").open)return;
 ++profileEpoch;profileBusy=profileDirty=false;
 selectProfileTab(id);
 $("profileDialog").showModal();
 syncProfile({},true);
}
$("memory").onclick=()=>openProfile();
function leaveProfile(){
 if(!profileDirty||confirm("Закрыть без сохранения изменений характера?"))$("profileDialog").close();
}
$("profileDialog").oncancel=e=>{e.preventDefault();leaveProfile()};
$("closeProfile").onclick=leaveProfile;
$("profileDialog").onclose=()=>{
 ++profileEpoch;photos=[];
 $("gallery").replaceChildren();$("facts").replaceChildren();$("activity").replaceChildren();
 for(const d of $("profileForm").querySelectorAll("details"))d.open=false;
 for(const id of bioFields)$(id).value="";
};
$("profileForm").oninput=()=>{profileDirty=true;txt("profileStatus","Есть несохранённые изменения.")};
$("profileForm").onsubmit=e=>{
 e.preventDefault();
 syncProfile(Object.fromEntries(bioFields.map(key=>[key,$(key).value.trim()])),true);
};
$("resetProfile").onclick=()=>{if(confirm("Вернуть все поля характера к исходным значениям? Альбом и записи памяти сохранятся."))syncProfile({reset:true},true)};
$("clearMemory").onclick=()=>{if(confirm("Удалить все сохранённые записи памяти?"))syncProfile({clear:true})};
$("memoryEnabled").onchange=e=>syncProfile({enabled:e.target.checked});
$("addPhoto").onclick=()=>$("photoFile").click();
$("photoFile").onchange=async e=>{
 const file=e.target.files[0];e.target.value="";
 if(!file)return;
 if(!["image/jpeg","image/png"].includes(file.type)||file.size>5000000)return txt("profileStatus","Выбери JPG или PNG размером до 5 МБ.");
 const epoch=profileEpoch;
 try{
  const image=await createImageBitmap(file);
  const scale=Math.min(1,1152/Math.max(image.width,image.height));
  const canvas=document.createElement("canvas");
  canvas.width=Math.max(1,Math.round(image.width*scale));canvas.height=Math.max(1,Math.round(image.height*scale));
  const ctx=canvas.getContext("2d");ctx.fillStyle="#091d2a";ctx.fillRect(0,0,canvas.width,canvas.height);
  ctx.drawImage(image,0,0,canvas.width,canvas.height);image.close();
  let src=canvas.toDataURL("image/jpeg",.88);
  if(src.length>750000)src=canvas.toDataURL("image/jpeg",.66);
  if(epoch===profileEpoch)await syncProfile({photo:{name:file.name.split(/[\\/]/).pop().slice(0,96),src}});
 }catch{if(epoch===profileEpoch)txt("profileStatus","Не удалось прочитать изображение. Выбери другой файл.")}
};
$("photoPrev").onclick=()=>displayPhoto(photoIndex-1);
$("photoNext").onclick=()=>displayPhoto(photoIndex+1);
$("photoClose").onclick=()=>$("photoViewer").close();
$("photoViewer").onclose=()=>$("photoLarge").removeAttribute("src");
$("photoViewer").onkeydown=e=>{
 if(e.key==="ArrowLeft")displayPhoto(photoIndex-1);
 if(e.key==="ArrowRight")displayPhoto(photoIndex+1);
};
$("deletePhoto").onclick=()=>{
 if(!confirm("Удалить эту фотографию из альбома Астры?"))return;
 $("photoViewer").close();
 syncProfile({removePhoto:photos[photoIndex].id});
};
let connecting=false,progress={},listVersion=0,localReady=false;
const modeButtons={local:"modeLocal",cloud:"modeCloud",hybrid:"modeHybrid"};
const formatNumber=(n,k=1)=>Number(n).toLocaleString("ru-RU",{maximumFractionDigits:k});
function bytes(n){
 if(!Number.isFinite(n)||n<0)return "—";
 if(n>=1e9)return formatNumber(n/1e9,2)+" ГБ";
 if(n>=1e6)return formatNumber(n/1e6)+" МБ";
 if(n>=1000)return formatNumber(n/1e3)+" КБ";
 return n+" Б";
}
function remaining(seconds){
 if(!Number.isFinite(seconds)||seconds<=0)return "";
 const s=Math.ceil(seconds);
 return s<60?s+" с":s<3600?Math.ceil(s/60)+" мин":Math.floor(s/3600)+" ч "+Math.floor(s%3600/60)+" мин";
}
function modeView(){
 const mode=config.mode;
 for(const [key,id] of Object.entries(modeButtons))$(id).setAttribute("aria-pressed",String(mode===key&&active));
 txt("modeHint",active?({local:"Отвечаю на этом компьютере. Беседы не отправляются облачным моделям.",cloud:"Отвечаю через API. Вопрос и контекст беседы передаются провайдеру.",hybrid:"Разрешены облачные и локальные ответы. Вопрос и контекст могут уйти провайдеру."})[mode]||"Выбери режим ответа.":"Подключи локальную модель или выбери облачный API.");
}
function busyModels(busy){
 connecting=busy;
 for(const id of ["startLocal","closeModels","refreshModels","pickFile","pickFolder","models","acceptHybrid","downloadLocal","chooseCloud","browseModels",...Object.values(modeButtons)])$(id).disabled=busy;
 for(const b of $("modelList").querySelectorAll("button"))b.disabled=busy||b.dataset.available!=="true";
 $("modelList").setAttribute("aria-busy",String(busy));
}
function transferView(p){
 progress=p||{};
 const {state,done,total,speed,eta,message}=progress;
 const labels={checking:"Проверяю файлы",starting:"Запускаю модель",paused:"Загрузка приостановлена",downloading:"Загружаю модель"};
 $("transfer").hidden=!labels[state];
 $("pauseLocal").hidden=state!=="downloading";
 txt("startLocal",state==="paused"||state==="error"&&done?"Продолжить":"Скачать");
 $("startLocal").hidden=connecting;
 txt("modelStatus",message||(state==="error"?"Не удалось запустить модель. Попробуй снова.":""));
 $("modelStatus").classList.toggle("problem",state==="error");
 if(!labels[state])return;
 txt("transferName",labels[state]);
 const measurable=Number.isFinite(done)&&total>0&&["downloading","paused"].includes(state);
 const fraction=measurable?Math.min(1,Math.max(0,done/total)):0;
 if(measurable)$("localProgress").value=fraction;
 else $("localProgress").removeAttribute("value");
 txt("percent",measurable?formatNumber(fraction*100)+" %":"");
 const info=measurable?[bytes(done)+" из "+bytes(total)]:[];
 if(state==="downloading"&&speed>0)info.push(bytes(speed)+"/с");
 if(state==="downloading"&&remaining(eta))info.push("ещё "+remaining(eta));
 txt("transferInfo",info.join(" · "));
}
async function refreshModels(){
 const version=++listVersion;
 const list=$("modelList");
 list.replaceChildren(node("p","Проверяю папки и локальные сервисы…"));
 const reply=await rpc("models");
 if(version!==listVersion||!$("modelDialog").open)return;
 if(reply.error){list.replaceChildren(node("p",reply.error));return}
 if(!connecting&&reply.progress)transferView(reply.progress);
 list.replaceChildren();
 for(const model of reply.models||[]){
  const row=node("div","");row.className="modelRow";
  const info=node("div",""),name=node("strong",model.name);
  name.title=model.name;
  info.append(name,node("small",[model.kind,model.size>0?bytes(model.size):"",model.status].filter(Boolean).join(" · ")));
  const enabled=!!model.compatible;
  const b=node("button",enabled?"Подключить":"Несовместимо",()=>startModel(model.id));
  b.dataset.available=String(enabled);b.disabled=connecting||!enabled;
  row.append(info,b);list.append(row);
 }
 if(!list.children.length)list.append(node("p","Моделей пока нет. Укажи файл или папку, либо запусти локальный сервер."));
}
function showModels(scan=true){
 if(working||connecting||testing.size)return;
 consentView(false);
 modeView();transferView(progress);
 if(!$("modelDialog").open)$("modelDialog").showModal();
 $("modelDialog").scrollTop=0;
 if(scan)refreshModels();
}
function useProfile(r){
 config=r;order=r.order.slice();sessions=r.sessions||sessions;
 if(!active)sid=sessions[0]?.id||"";
 reveal();
}
async function startModel(id){
 if(connecting||working)return;
 showModels(false);
 ++listVersion;
 busyModels(true);$("pauseLocal").disabled=false;
 transferView({state:id===undefined?"checking":"starting"});
 let r=await rpc(id===undefined?"download":"connect-model",id===undefined?{}:{id});
 for(;;){
  if(r.error){transferView({...progress,state:"error",message:r.error});break}
  transferView(r.progress);
  if(progress.state==="ready"&&r.entered&&r.sessions){
   localReady=true;busyModels(false);useProfile(r);return;
  }
  if(!["ready","checking","starting","downloading"].includes(progress.state))break;
  await new Promise(resolve=>setTimeout(resolve,progress.state==="ready"?150:540));
  r=await rpc("local-status");
 }
 busyModels(false);$("startLocal").hidden=false;
 if(progress.state==="paused")txt("downloadLocalLabel","Продолжить загрузку");
 if(!$("modelList").children.length)refreshModels();
}
async function changeMode(mode){
 if(connecting||working)return;
 if(mode==="local"&&!localReady){
  if(config.savedModel)return startModel("saved");
  txt("modelStatus","Выбери модель ниже или скачай Qwen3.");return;
 }
 if(mode==="hybrid"&&!localReady){
  txt("modelStatus","Сначала подключи локальную модель, затем добавь облачный ключ.");return;
 }
 if(mode!=="local"&&(pendingKeys.size||!order.some(p=>config.states[p]==="OK")))return showKeys(mode==="hybrid");
 busyModels(true);
 const r=await rpc("mode",{mode});
 busyModels(false);
 if(r.error){if($("modelDialog").open)txt("modelStatus",r.error);else notice(r.error);return}
 useProfile(r);
}
$("downloadLocal").onclick=$("startLocal").onclick=()=>startModel();
$("pauseLocal").onclick=async()=>{
 $("pauseLocal").disabled=true;
 const r=await rpc("pause-download");
 if(r.error&&connecting){txt("modelStatus",r.error);$("pauseLocal").disabled=false}
};
$("models").onclick=$("browseModels").onclick=()=>showModels();
$("closeModels").onclick=()=>$("modelDialog").close();
$("modelDialog").oncancel=e=>{if(connecting)e.preventDefault()};
$("modelDialog").onclose=()=>{++listVersion;consentView(false)};
$("refreshModels").onclick=refreshModels;
$("pickFile").onclick=()=>post("pick-model file");
$("pickFolder").onclick=()=>post("pick-model folder");
$("modeLocal").onclick=()=>changeMode("local");
$("modeCloud").onclick=()=>changeMode("cloud");
function consentView(visible){
 $("consentHybrid").hidden=!visible;
 for(const section of $("modelDialog").children)if(section.id!=="consentHybrid")section.inert=visible;
}
$("modeHybrid").onclick=()=>{consentView(true);$("acceptHybrid").focus()};
$("rejectHybrid").onclick=()=>{consentView(false);$("modeHybrid").focus()};
$("acceptHybrid").onclick=()=>{consentView(false);changeMode("hybrid")};
(async()=>{
 place();config=await rpc("init");
 if(config.error)return txt("status",config.error);
 order=config.order.slice();
 for(const p of order)$("provider").add(new Option(config.providers[p][0]+" · "+config.providers[p][1],p));
 for(const [index,n] of Object.keys(config.providers).entries()){
   const b=node("button",config.providers[n][0]+" ↗",()=>{select(n);post("provider "+index)});
   b.dataset.slot=n;b.title="Регистрация и создание API-ключа · "+config.providers[n][0];$("signups").append(b);
 }
 select(order[0]);post("ui-ready");txt("status","Профиль Linux · Secret Service");
 for(const [id,module] of Object.entries({chess:"chess_lib",see:"vision",backup:"tools"})){
  if(!config.modules[module]){$(id).disabled=true;$(id).title="Не установлено"}
 }
 progress=config.progress||{};
 busyModels(false);
 if(progress.state==="paused")txt("downloadLocalLabel","Продолжить загрузку");
 if((config.mode==="local"||config.mode==="hybrid")&&config.savedModel){
  const hybrid=config.mode==="hybrid";
  await startModel("saved");
  if(hybrid&&localReady)notice("Сейчас отвечаю локально. Чтобы использовать облачный резерв, выбери «Модели ИИ» → «Гибридный».");
 }else if(config.mode==="cloud"){
  const saved=order.filter(p=>config.states[p]==="Сохранён");
  if(saved.length){
   busyModels(true);txt("restoreMessage","Проверяю сохранённые ключи…");
   await Promise.all(saved.map(test));busyModels(false);
   if(saved.some(n=>config.states[n]==="OK"))await enter();
   else txt("restoreMessage","Облако недоступно. Запусти локальную модель или проверь ключи.");
  }
 }
})();
$("credits").onclick=()=>{const box=modal("Astra OS · авторство и лицензии");
 const creator=node("p","© 2026 Николай Юрчик · Astra OS · Nikolay123d\nАвтор оригинальной программной оболочки. Сторонние компоненты сохраняют собственных правообладателей и лицензии.");creator.style.whiteSpace="pre-line";
 const credits=node("p","3D: Cat-Eared Maid Gunner - PNG to STL - Snapshapy\nBen Vidal (https://sketchfab.com/benvidal18)\nhttps://sketchfab.com/3d-models/cat-eared-maid-gunner-png-to-stl-snapshapy-f5ef3c1dab814f798a510010f5b2022e\nCC BY 4.0 · https://creativecommons.org/licenses/by/4.0/\nСетка упрощена, исходная текстура сохранена; добавлены анимация и рабочее место на Three.js. Автор исходной модели не связан с приложением.\n\nThree.js, meshoptimizer и fflate — MIT; исходные уведомления включены в пакет.\nVosk и vosk-model-small-ru-0.22 — Apache-2.0, Alpha Cephei.\nllama.cpp — MIT; модель Qwen3 и сторонние GGUF распространяются на условиях их авторов.");credits.style.cssText="white-space:pre-wrap;overflow-wrap:anywhere";
 box.append(creator,node("p","Пользовательское соглашение, конфиденциальность и права: https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/legal.html"),node("button","Открыть соглашение в браузере",()=>post("legal")),credits);
};
