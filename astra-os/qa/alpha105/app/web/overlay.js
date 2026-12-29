import * as T from './three.module.js';
if(parent!==window) document.body.classList.add('embedded');
const stage=document.getElementById('stage'),bridge=parent===window?window.chrome?.webview:null;
const colors={idle:0x58cfff,listening:0x67ffe0,thinking:0xb2f6ff,acting:0x65eaff,speaking:0x91eaff,working:0x65eaff,happy:0x76ffe0,surprised:0xffe6a1,playful:0xd9a4ff,sleeping:0x4768ae};
let state='idle',volume=0,walking=false,heading=1;
let office='dismiss',notice=0;
const badges={
  search:["◎","Ищу в сети"],look:["◉","Смотрю экран"],memory:["✧","Вспоминаю"],
  type:["⌨","Печатаю"],check:["✓","Проверяю"],think:["✦","Обдумываю"],
  edit:["✎","Вношу правки"],send:["↗","Передаю задачу"],finish:["✓","Завершаю"],
  speak:["♪","Говорю"],act:["➜","Выполняю"]
};
const bubble=document.createElement("aside");
bubble.id="activity";
bubble.innerHTML="<b></b><span></span><i></i>";
bubble.hidden=true;
document.body.append(bubble);
const patrol=document.createElement("button");
patrol.id="patrol";
patrol.type="button";
patrol.title="Патруль · ждать «Привет, Астра»";
patrol.setAttribute("aria-label",patrol.title);
patrol.innerHTML='<svg viewBox="0 0 36 36" aria-hidden="true"><path fill="currentColor" d="M3 13h4v-2h1v2h7v-2h2V9h5v2h-1v2h5l6-3v9l-7-2h-2l1 7h-4l-1-6h-3l-2 7-4-1 3-7H8v2H6v-3H3z"/><path fill="none" stroke="currentColor" stroke-width="1.5" d="M15 17v3h5"/></svg>';
if(window.astraLinuxDesktop){patrol.textContent="ЧАТ";patrol.title="Вернуться в чат";patrol.setAttribute("aria-label",patrol.title);patrol.classList.add("linux-chat")}
patrol.onclick=()=>bridge?.postMessage("patrol");
document.body.append(patrol);
function activity(name){
 const entry=badges[name];bubble.hidden=!entry;
 if(!entry)return;
 bubble.firstChild.textContent=entry[0];bubble.children[1].textContent=entry[1];
 bubble.dataset.phase=name;
}
const api=window.AstraOverlay={
 setState(name){if(Object.hasOwn(colors,name))state=name;},
 setAudioLevel(n){volume=Math.max(0,Math.min(1,Number(n)||0));},
 getState(){return state;}
};
(bridge||window).addEventListener('message',e=>{ if(!bridge && e.source!==parent)return;
 if(String(e.data).startsWith('mode ')){
   const mode=String(e.data).slice(5);
   patrol.dataset.mode=mode;patrol.setAttribute("aria-pressed",String(mode==="patrol"));
   patrol.title=mode==="patrol"?"Патрулирую · скажи «Привет, Астра»":"Перейти в патруль · свернуть чат";
   return;
 }
 if(String(e.data).startsWith("badge ")){activity(String(e.data).slice(6));return;}
 if(String(e.data).startsWith('office ')){
   const phase=String(e.data).slice(7);
   if(phase==='alert'||phase==='again'||phase==='sit')notice=performance.now();
   office=phase==='again'?'sit':phase;
   bubble.classList.toggle("seated",office==="sit");
   return;
 }
 if(e.data==='handles'||e.data==='clear-handles'){
   stage.classList.toggle('handles',e.data==='handles');return;
 }
 const [s,v,w,d]=String(e.data).split(' ');
 heading=Number(d)||1;
 api.setState(s);api.setAudioLevel(v);walking=w==='walk';
});
stage.onpointerdown=e=>{
 if(e.button===0){e.preventDefault();stage.setPointerCapture?.(e.pointerId);bridge?.postMessage(e.clientY>innerHeight*.905?'stretch':'drag');}
};
stage.onpointermove=e=>stage.style.cursor=e.clientY>innerHeight*.905?'nwse-resize':'grab';
stage.addEventListener('wheel',e=>{e.preventDefault();bridge?.postMessage(e.deltaY<0?'grow':'shrink');},{passive:false});
stage.oncontextmenu=e=>{e.preventDefault();bridge?.postMessage('talk');};
function init(){
 const renderer=new T.WebGLRenderer({alpha:true,antialias:true,powerPreference:'low-power'});
 renderer.setClearColor(0,0);stage.append(renderer.domElement);
 const scene=new T.Scene(),camera=new T.OrthographicCamera(-3,3,4.55,-4.55,.1,50);
 // Reserve room above the ears on the high step and below the floor rings.
 camera.position.set(0,4.30,17);
 function resize(){
  const w=stage.clientWidth,h=stage.clientHeight;
  if(!w||!h)return;
  renderer.setPixelRatio(Math.min(1,devicePixelRatio,760/h));
  renderer.setSize(w,h,false);
  camera.top=Math.max(4.65,3.28*h/w);camera.bottom=-camera.top;
  camera.right=camera.top*w/h;camera.left=-camera.right;camera.updateProjectionMatrix();
 }
 resize();addEventListener('resize',resize);
 new ResizeObserver(resize).observe(stage);
 document.addEventListener('visibilitychange',()=>{if(!document.hidden)resize();});
 const tone={value:new T.Color(colors.idle)},light={value:0},clock={value:0};
 function material(base,edge=1){
  return new T.ShaderMaterial({uniforms:{tone,light,clock,base:{value:base},edge:{value:edge}},transparent:true,
   vertexShader:'varying vec3 N;void main(){N=normalMatrix*normal;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
   fragmentShader:'varying vec3 N;uniform vec3 tone;uniform float base,edge,light,clock;void main(){vec3 n=normalize(N);float rim=pow(1.-abs(n.z),2.)*edge;float l=.68+.32*dot(n,normalize(vec3(-.6,.8,.55)));float line=.89+.11*cos(gl_FragCoord.y*2.35-clock*2.);float wave=pow(.5+.5*cos(gl_FragCoord.y*.025-clock*2.),18.);vec3 c=mix(tone,vec3(.85,1.,1.),min(1.,rim+.26*light));gl_FragColor=vec4((c*(base*l+rim*1.35+.10*wave+.15*light)+vec3(.0,.04,.10))*line,.89+.10*rim);}'});}
 const skin=material(1.15),suit=material(.52),coat=material(.96),trim=material(1.72),hair=material(.40),ink=material(.06,.08);
 function place(parent,o,x=0,y=0,z=0){parent.add(o);o.position.set(x,y,z);return o;}
 const group=(parent,...xyz)=>place(parent,new T.Group(),...xyz);
 const sphere=new T.SphereGeometry(1,24,16);
 function oval(parent,mat,x,y,z,w,h,d){
  const m=place(parent,new T.Mesh(sphere,mat),x,y,z);m.scale.set(w,h,d);return m;
 }
 const vec=p=>new T.Vector3(...p);
 function strand(parent,mat,r,...points){
  const curve=new T.CatmullRomCurve3(points.map(vec));
  return place(parent,new T.Mesh(new T.TubeGeometry(curve,Math.max(8,points.length*4),r,7,false),mat));
 }
 // Elliptical sections, increasing vertical position. Depth and sagittal offset vary independently.
 function form(parent,mat,rows){
  const g=new T.BufferGeometry(),pts=[],idx=[],count=32;
  rows.forEach(([y,w,d,z=0,x=0],i)=>{
   for(let j=0;j<count;j++){
    const a=2*Math.PI*j/count,k=i*count+j,next=i*count+(j+1)%count;
    pts.push(x+w*Math.sin(a),y,z+d*Math.cos(a));
    if(i)idx.push(k-count,next-count,k,k,next-count,next);
   }
  });
  g.setAttribute('position',new T.Float32BufferAttribute(pts,3));g.setIndex(idx);g.computeVertexNormals();
  return place(parent,new T.Mesh(g,mat));
 }
 const body=group(scene),head=group(body,0,7.31,0);
 form(body,skin,[[6.18,.38,.28],[6.68,.207,.19],[7.2,.226,.20]]);
 form(body,suit,[[3.71,.42,.26],[3.92,.68,.38],[4.32,.64,.36],[4.68,.46,.30],[5.16,.45,.28],[5.68,.58,.38,.07],[6.09,.64,.33],[6.37,.68,.27],[6.54,.25,.23],[6.7,.24,.21]]);
 form(body,coat,[[3.25,.84,.42,-.19],[4.3,.715,.36,-.09],[4.95,.49,.28,-.05],[5.6,.64,.35],[6.15,.72,.355],[6.35,.715,.31],[6.55,.30,.21],[6.64,.225,.21]]);
 form(body,suit,[[4.57,.58,.39],[4.78,.53,.36]]);
 oval(body,trim,0,4.665,.38,.16,.085,.025);
 form(head,skin,[[-.55,.035,.057,.225],[-.50,.175,.16,.17],[-.35,.329,.28,.09],[-.12,.42,.377,.045],[.07,.444,.415],[.29,.43,.423],[.48,.33,.31],[.59,.01,.01]]);
 oval(head,hair,0,.18,-.21,.565,.571,.44);
 oval(head,skin,0,-.098,.39,.066,.132,.068);
 const mouth=oval(head,ink,0,-.291,.37,.117,.012,.02);
 const jaw=strand(head,trim,.014,[-.115,-.275,.36],[0,-.31,.375],[.115,-.275,.36]);
 const eyes=[],brows=[],arms=[],legs=[],knees=[],elbows=[];
 for(const sign of [-1,1]){
  const side=group(body);side.scale.x=sign;
  const cheek=group(head);cheek.scale.x=sign;
  const eye=group(cheek,.167,.006,.392);eyes.push(eye);
  oval(eye,ink,0,0,0,.104,.043,.024).rotation.z=.15;
  oval(eye,trim,-.01,.003,.022,.037,.036,.009);
  oval(eye,ink,-.01,.006,.03,.017,.024,.009);
  brows.push(strand(cheek,ink,.016,[.054,.097,.424],[.179,.129,.406],[.303,.094,.311]));
  strand(cheek,ink,.009,[.076,.007,.415],[.166,.046,.404],[.277,.026,.338]);
  oval(cheek,trim,.157,.022,.431,.011,.011,.007);
  oval(cheek,trim,.402,-.245,.113,.024,.048,.025);
  strand(cheek,ink,.01,[0,-.29,.39],[.073,-.293,.375],[.138,-.264,.351]);
  for(let i=0;i<10;i++){
   const shift=i*.031;
   const offset=.055*Math.sin(i*1.35);
   strand(cheek,i%4?hair:suit,.052+i*.005,[-.084,.51,.28-shift],[.168,.607+shift*.49,.308-shift],[.42+shift*.28,.394,.226-shift],[.509+shift*.42+offset,.056,.154-shift],[.43+shift*.5,-.31+offset,.175-shift],[.548+shift*.42+offset,-.59,.197-shift],[.385+shift*.61,-.87-i*.012+offset,.243-shift]);
  }
  strand(side,trim,.035,[.224,6.65,.21],[.53,6.28,.25],[.39,6.16,.342],[.55,6.04,.278],[.20,5.25,.37],[.10,4.8,.34]);
  strand(side,trim,.019,[.10,4.55,.35],[.285,4.11,.36],[.48,3.3,.171],[.805,3.26,-.09]);
  const arm=group(side,.739,6.15,0);arms.push(arm);
  form(arm,coat,[[-1.42,.155,.16,0,.156],[-1.05,.159,.18,0,.12],[-.19,.23,.234],[.08,.212,.226],[.19,.12,.17],[.215,.01,.02]]);
  const fore=group(arm,.153,-1.31);fore.rotation.x=-.14;elbows.push(fore);
  form(fore,coat,[[-1.06,.144,.139,0,.06],[-.91,.145,.131,0,.052],[-.38,.177,.169],[-.02,.16,.16],[.09,.113,.11]]);
  oval(fore,trim,.06,-1.01,0,.163,.052,.154);
  oval(fore,skin,.068,-1.224,0,.111,.217,.092);
  for(let k=0;k<4;k++)oval(fore,skin,k*.047,-1.391,.02,.026,.13+Math.sin(k)*.04,.036);
  oval(fore,skin,-.041,-1.27,.063,.045,.146,.048).rotation.z=-.42;
  const leg=group(side,.351,4.02,0);legs.push(leg);
  form(leg,suit,[[-2.02,.18,.19,.05,.05],[-1.74,.214,.22,.036,.041],[-1.1,.283,.281,.012,.018],[-.45,.338,.331],[.12,.345,.33]]);
  const knee=group(leg,.05,-1.98,.05);knees.push(knee);
  oval(knee,suit,0,0,0,.18,.18,.185);
  form(knee,suit,[[-1.54,.141,.15,-.05,.048],[-1.13,.144,.16,-.05,.04],[-.65,.213,.232,-.107,.02],[-.36,.207,.218,-.094,.01],[.05,.175,.194,.008,.002]]);
  form(knee,hair,[[-1.96,.205,.384,.13,.05],[-1.82,.212,.398,.13,.05],[-1.67,.159,.232,.007,.048],[-1.21,.173,.198,-.05,.04]]);
  oval(knee,trim,.043,-1.24,-.05,.18,.034,.197);
  oval(knee,suit,.046,-1.964,.13,.217,.04,.39);
 }
 const hud=group(scene),rings=[];
 for(let i=0;i<4;i++){
  const m=new T.MeshBasicMaterial({color:0x75edff,transparent:true,opacity:.73-i*.13,side:T.DoubleSide});
  const ring=place(hud,new T.Mesh(new T.TorusGeometry(1.08+i*.18,.012,6,96,i%2?4.8:6.283),m),0,.05+i*.045);
  ring.rotation.x=Math.PI*.44;rings.push(ring);
 }
 const glyph=group(scene,1.54,5.3);
 const neon=new T.MeshBasicMaterial({color:0x9bffff,transparent:true,opacity:.86});
 const dial=place(glyph,new T.Mesh(new T.TorusGeometry(.35,.023,6,52,5.1),neon));
 const bars=[];
 for(let i=-6;i<=6;i++)bars.push(oval(glyph,neon,i*.041,0,0,.012,.09,.015));
 const dots=[];
 for(let i=0;i<132;i++)dots.push(Math.sin(i*12.7)*(1.26+i%7*.103),.5+i*.055,Math.cos(i));
 const mist=place(scene,new T.Points(new T.BufferGeometry().setAttribute('position',new T.Float32BufferAttribute(dots,3)),new T.PointsMaterial({color:0xadffff,size:.023,transparent:true,opacity:.68})));
 // Only the alpha of this WebGL canvas is sampled. Transparent pixels belong to the desktop.
 const stencil=document.createElement("canvas");stencil.width=window.astraLinuxDesktop?64:32;stencil.height=window.astraLinuxDesktop?96:48;
 const mask=stencil.getContext("2d",{willReadFrequently:true});
 let prev=-100,level=0,gesture=0,pace=0,lastMask=-500,oldMask='';
 function draw(ms){
  requestAnimationFrame(draw);
  if(document.hidden||ms-prev<(walking||state==='acting'||state==='speaking'?31:office!=='dismiss'||state==='listening'&&volume>.04?48:95))return;
  prev=ms;const t=ms*.001;clock.value=t;
  level+=(volume-level)*.53;
  const speech=state==='speaking'?level:0;
  gesture+=((['acting','working','surprised','playful'].includes(state)?1:0)-gesture)*.16;
  tone.value.lerp(new T.Color(colors[state]),.16);
  light.value=.06+level*.93+(state==='listening'?.26:0);
  body.position.y=.044*Math.sin(t*1.9)+(walking?.069*Math.abs(Math.sin(t*4.5)):0);
  pace+=((walking?1:0)-pace)*.16;
  body.rotation.y+=((.08*Math.sin(t*.53)+gesture*.15+heading*pace*.28)-body.rotation.y)*.12;
  head.rotation.y=.09*Math.sin(t*.84);head.rotation.z=.034*Math.sin(t*1.17)+(state==='playful'?.16:state==='sleeping'?.10:0);
  for(const eye of eyes)eye.scale.y=1-.92*Math.pow(Math.max(0,Math.cos(1.515*t)),520);
  for(const [i,brow] of brows.entries())brow.position.y=.008*Math.sin(t*1.8+i)+.046*speech+(state==="listening"?.024:0);
  mouth.scale.y=.011+speech*.078;mouth.scale.x=.119-.045*speech;
  jaw.position.y=-speech*.085;
  for(let i=0;i<2;i++){
   const phase=t*4.5+i*Math.PI,stride=Math.sin(phase)*.31*pace;
   knees[i].rotation.x=pace*(.08+.46*Math.max(0,-Math.cos(phase)));
   legs[i].rotation.x=stride-.10*pace;arms[i].rotation.x=-stride-(i?gesture*.85:0);
   elbows[i].rotation.x=-.16-.17*pace-.30*speech-(i?gesture*.50:0);
   arms[i].rotation.z=.067+.023*Math.sin(t*1.7)+(i?gesture*.73:0);
  }
  for(const [i,r] of rings.entries()){
   r.rotation.z+=.011*(1+i)*(i%2?1:-1)*(state==='thinking'?4:1);
   r.scale.setScalar(1+level*.112+.032*Math.sin(t*(state==='listening'?7:2)+i));
  }
  mist.position.y=.20*Math.sin(t);dial.rotation.z=t*(state==='thinking'?3:.62);
  for(const [i,b] of bars.entries())b.scale.y=.028+(.036+level*.212)*Math.abs(Math.sin(i*1.3+t*6));
  renderer.render(scene,camera);
  if(bridge && ms-lastMask>240){
    lastMask=ms;
    const mw=stencil.width,mh=stencil.height;
    mask.clearRect(0,0,mw,mh);mask.drawImage(renderer.domElement,0,0,mw,mh);
    if(window.astraLinuxDesktop){
      mask.fillStyle="#fff";for(const el of [patrol,bubble]){if(el.hidden)continue;const r=el.getBoundingClientRect();mask.fillRect(r.left/innerWidth*mw,r.top/innerHeight*mh,r.width/innerWidth*mw,r.height/innerHeight*mh)}
    }
    const bytes=mask.getImageData(0,0,mw,mh).data;
    let bits="";
    for(let i=3;i<bytes.length;i+=4)bits+=bytes[i]>44?"1":"0";
    if(bits!==oldMask&&bits.includes("1")){oldMask=bits;bridge.postMessage((window.astraLinuxDesktop?"linux-mask ":"mask ")+bits);}
  }
 }
 let avatar;
 const tick=()=>avatar?.update(state,level,pace,heading,gesture,office,notice);
 scene.onBeforeRender=tick;
 draw(0);
 import('./avatar.js').then(m=>m.mount(scene)).then(rig=>{
   avatar=rig;body.visible=false;
   window.AstraOverlay.mixamo=rig.motion;
   try{localStorage.setItem("astra-desk-scene",window.AstraOverlay.station||"other");}catch{}
   bridge?.postMessage('ready');
 }).catch(e=>{console.error(e);window.AstraOverlay.loadError=String(e);bridge?.postMessage('procedural');});
}
try{init();}catch(e){stage.className='portrait';window.AstraOverlay.loadError=String(e);bridge?.postMessage('fallback');console.error(e);}
