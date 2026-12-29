// Self-contained desktop rig. Only local embedded GLB/VRM assets are accepted.
import * as T from './three.module.js';
import {GLTFLoader} from './GLTFLoader.js';
import {MeshoptDecoder} from './meshopt_decoder.module.js';
import {FBXLoader} from './FBXLoader.js';
const V=T.Vector3,Q=T.Quaternion;
const world=o=>o.getWorldPosition(new V());
const pairs=[['LeftArm','LeftForeArm'],['RightArm','RightForeArm'],['LeftForeArm','LeftHand'],['RightForeArm','RightHand'],
 ['LeftUpLeg','LeftLeg'],['RightUpLeg','RightLeg'],['LeftLeg','LeftFoot'],['RightLeg','RightFoot']];
function skeleton(root){
 const joints={};
 root.traverse(n=>{
   let key=n.name.replace(/^mixamorig\d*:?/i,'');
   const b=key.match(/^Bip01_([LR])_(UpperArm|Forearm|Hand|Thigh|Calf|Foot)$/);
   if(b)key=(b[1]==='L'?'Left':'Right')+({UpperArm:'Arm',Forearm:'ForeArm',Thigh:'UpLeg',Calf:'Leg'}[b[2]]||b[2]);
   const vr=key.match(/^J_Bip_([LR])_(UpperArm|LowerArm|Hand|UpperLeg|LowerLeg|Foot)$/);
   if(vr)key=(vr[1]==='L'?'Left':'Right')+({UpperArm:'Arm',LowerArm:'ForeArm',UpperLeg:'UpLeg',LowerLeg:'Leg'}[vr[2]]||vr[2]);
   joints[key]=n;
 });
 return joints;
}
// Retarget by directions, independent of FBX units, bone roll and T/A bind pose.
function aim(joint,child,direction){
 const inv=joint.parent.getWorldQuaternion(new Q()).invert();
 const from=world(child).sub(world(joint)).normalize().applyQuaternion(inv);
 const to=direction.normalize().applyQuaternion(inv);
 joint.quaternion.premultiply(new Q().setFromUnitVectors(from,to)).normalize();
 joint.updateMatrixWorld(true);
}
function pose(binding,t,mode){
 for(const [a,b] of pairs){
  const n=binding[a],end=binding[b];if(!n||!end)continue;
  const left=a.startsWith('Left'),side=left?1:-1;
  let dir;
  if(a.endsWith('Arm')){
   dir=new V(side*.14,-1,a.includes('Fore')?.14:-.04);
   if(left&&mode==='acting')dir=a.includes('Fore')?new V(.72,.58,.67):new V(.55,-.80,.42);
   if(!left&&mode==='talking')dir=a.includes('Fore')?new V(.13,.16+Math.sin(t)*.18,.92):new V(-.22,-.92,.17);
   if(!left&&mode==='thinking')dir=a.includes('Fore')?new V(.44,.9,-.35):new V(-.08,-.43,.68);
  }else if(mode==='walking'){
   dir=new V(0,-1,.3*side*Math.sin(t)-(a.includes('Up')?0:.48*Math.max(0,side*Math.cos(t))));
  }
  if(dir)aim(n,end,dir);
 }
}
function clipFor(root,rig,mode,input,custom){
 const src=input?.scene,raw=custom||input?.animations?.[0];
 const duration=raw?.duration||2.8;
 const mixer=src&&raw?new T.AnimationMixer(src):null;
 if(mixer)mixer.clipAction(raw).play();
 const srcRig=src?skeleton(src):null;
 const tracks=[],items=pairs.filter(([a,b])=>rig[a]&&rig[b]).map(([a,b])=>({a,b,q:rig[a].quaternion.clone(),values:[]}));
 const count=src?32:12,times=[];
 for(let i=0;i<=count;i++){
   const t=i/count;times.push(t*duration);
   for(const j of items)rig[j.a].quaternion.copy(j.q);
   root.updateMatrixWorld(true);
   pose(rig,t*Math.PI*2,mode);
   if(mixer){
    mixer.setTime(t*duration);src.updateMatrixWorld(true);
    for(const {a,b} of items)if(srcRig[a]&&srcRig[b])aim(rig[a],rig[b],world(srcRig[b]).sub(world(srcRig[a])));
   }
   for(const j of items)j.values.push(...rig[j.a].quaternion.toArray());
 }
 for(const j of items){
   rig[j.a].quaternion.copy(j.q);
   tracks.push(new T.QuaternionKeyframeTrack(rig[j.a].uuid+'.quaternion',times,j.values));
 }
 if(mixer)mixer.stopAllAction();
 return new T.AnimationClip(mode,duration,tracks);
}
const keep=/^(jawOpen|mouthSmileLeft|mouthSmileRight|mouthFunnel|eyeBlinkLeft|eyeBlinkRight|browInnerUp|viseme_aa|A|Blink|Fcl_MTH_A|Fcl_EYE_Close)$/i;
function faceParts(mesh){
 const dict=mesh.morphTargetDictionary;
 if(!dict)return;
 const ids=Object.keys(dict).filter(k=>keep.test(k)).map(k=>dict[k]);
 if(!ids.length)return;
 const geom=mesh.geometry;
 for(const [type,attrs] of Object.entries(geom.morphAttributes))geom.morphAttributes[type]=ids.map(i=>attrs[i]);
 mesh.updateMorphTargets();
 mesh.morphTargetDictionary=Object.fromEntries(Object.keys(dict).filter(k=>keep.test(k)).map(k=>[k,ids.indexOf(dict[k])]));
}
function hologram(mat,power){
 const m=new T.MeshStandardMaterial({map:mat.map,color:mat.color||0xffffff,roughness:.74,metalness:.06,
  side:T.DoubleSide,alphaTest:mat.alphaTest||.08,transparent:true,opacity:.94});
 m.onBeforeCompile=shader=>{
   shader.uniforms.pulse=power;
   shader.fragmentShader='uniform float pulse;\n'+shader.fragmentShader.replace('#include <opaque_fragment>',[
    'float rim=pow(1.-clamp(abs(normal.z),0.,1.),2.5);',
    'float lum=dot(outgoingLight,vec3(.23,.66,.11));',
    'vec3 ice=vec3(.045,.65,1.)*(.10+lum*1.03)+outgoingLight*.25;',
    'float scan=.94+.06*sin(gl_FragCoord.y*2.7);',
    'vec3 edge=mix(vec3(.24,.91,1.),vec3(1.,.72,.24),.26+.26*normal.x);',
    'outgoingLight=ice*scan+edge*(rim*(.77+.34*pulse)+.035*pulse);',
    '#include <opaque_fragment>'].join('\n'));
 };
 return m;
}
function makeHair(root,head,power){
 const hair=new T.Group();
 root.add(hair);
 hair.position.copy(root.worldToLocal(world(head)));
 const materials=[0x132339,0x243b51,0x142232,0x405a64].map(color=>hologram({color:new T.Color(color)},power));
 const cap=new T.Mesh(new T.SphereGeometry(1,28,20),materials[0]);
 cap.scale.set(.103,.127,.089);cap.position.set(0,.086,-.037);hair.add(cap);
 const back=new T.Mesh(cap.geometry,materials[1]);
 back.scale.set(.122,.144,.069);back.position.set(0,.042,-.067);hair.add(back);
 for(const side of [-1,1]){
  for(let i=0;i<13;i++){
   const z=.104-i*.014,w=.075+.026*Math.sin(i*.42),d=.008*Math.cos(i*.95);
   const curve=new T.CatmullRomCurve3([
    new V(-.026,.179-i*.001,z*.91),
    new V(side*.04,.19-i*.003,z*.96),
    new V(side*w,.148+d,z*.89),
    new V(side*(w+.014),.096,z*.91),
    new V(side*(w+.006),.058+d,z*.92),
    new V(side*(w+.026),.012+d*3,z),
    new V(side*(w+.005),-.042,z*.94),
    new V(side*(w+.019),-.079-d*1.8,z*.88),
    new V(side*(w-.004),-.112+d*3,z*.72)]);
   const geo=new T.TubeGeometry(curve,24,.0135,6,false);
   const p=geo.attributes.position;
   for(let j=18;j<=24;j++){
    const center=curve.getPointAt(j/24);
    for(let k=0;k<7;k++){
     const idx=j*7+k,v=new V().fromBufferAttribute(p,idx).lerp(center,(j-18)/6*.96);
     p.setXYZ(idx,v.x,v.y,v.z);
    }
   }
   hair.add(new T.Mesh(geo,materials[i%4]));
  }
  const jewel=new T.Mesh(new T.OctahedronGeometry(.009),new T.MeshBasicMaterial({color:0xffdd94}));
  jewel.position.set(side*.077,.026,.067);jewel.scale.y=1.6;hair.add(jewel);
 }
 root.updateMatrixWorld(true);head.attach(hair);
 head.scale.multiplyScalar(1.075);
}
// Sculpted cross-sections of Astra's portrait. Each row gives the silhouette
// in texture pixels, the front and back depths of the skull in rig metres.
async function portrait(root,head,power){
 const tex=await new T.TextureLoader().loadAsync('/astra.png');
 tex.colorSpace=T.SRGBColorSpace;tex.anisotropy=4;
 const node=new T.Group();root.add(node);node.position.set(0,1.486,-.037);
 const knots=[[.027,.023,.003,.008],[.06,.107,.066,.059],[.112,.178,.098,.103],
 [.2,.25,.121,.133],[.303,.28,.128,.145],[.38,.268,.122,.147],[.42,.253,.118,.145],
 [.49,.234,.122,.131],[.54,.21,.122,.116],[.573,.181,.122,.103],[.625,.17,.12,.08],
 [.661,.147,.117,.06],[.703,.088,.109,.029],[.73,.038,.102,-.052],[.736,.001,.099,-.098]];
 const face=new T.MeshBasicMaterial({map:tex,color:new T.Color(1.05,1.49,1.76),side:T.DoubleSide});
 const points=[],uv=[],tri=[],jaw=[],lids=[],brows=[];
 const cols=88,rows=76;
 const bump=(u,w)=>Math.exp(-((u/w)**2));
 for(let row=0;row<=rows;row++){
   const y=.027+row/rows*.709;
   let j=1;while(j<knots.length-1&&knots[j][0]<y)j++;
   const a=knots[j-1],b=knots[j],p=(y-a[0])/(b[0]-a[0]);
   const [,w,f,back]=a.map((v,i)=>v+(b[i]-v)*p);
   for(let i=0;i<=cols;i++){
     const theta=(i/cols-.5)*Math.PI*2,c=Math.cos(theta);
     const x=w*Math.sin(theta),dx=Math.abs(x)-.1;
     const front=Math.max(0,c),eye=bump(dx,.045)*front;
     const nose=.027*bump(x,.036)*bump(y-.517,.043)+.013*bump(x,.023)*bump(y-.466,.082);
     const depth=(f-back)/2+(f+back)/2*c+
       front*(nose-.011*eye*bump(y-.401,.035)+.007*bump(x,.078)*bump(y-.61,.024));
     points.push(.391*x,(.736-y)*.381,depth-.037);
     // Keep the portrait on the front hemisphere. Sample hair at the back.
     const hair=Math.min(1,Math.max(0,(.25-c)*3.2));
     uv.push(.49+x*(1-hair)+Math.sign(x)*(.174+.018*Math.sin(theta*9))*hair,
       1-y+(y-.19-.04*Math.cos(theta*12))*hair);
     const lip=bump(x,.063)*front;
     jaw.push(0,y>=.616?-.016*lip-.005*front:-.002*lip*bump(y-.61,.02),-.002*lip);
     lids.push(0,-.013*eye*bump(y-.385,.015)+.005*eye*bump(y-.416,.011),.001*eye);
     brows.push(0,.006*eye*bump(y-.35,.018),0);
     if(row<rows&&i<cols){
       const k=row*(cols+1)+i,l=k+cols+1;
       tri.push(k,l,k+1,k+1,l,l+1);
     }
   }
 }
 const g=new T.BufferGeometry();
 g.setAttribute('position',new T.Float32BufferAttribute(points,3));
 g.setAttribute('uv',new T.Float32BufferAttribute(uv,2));g.setIndex(tri);
 g.morphTargetsRelative=true;
 g.morphAttributes.position=[jaw,lids,brows].map(v=>new T.Float32BufferAttribute(v,3));
 const skull=new T.Mesh(g,face);node.add(skull);
 const mouth=new T.Mesh(new T.SphereGeometry(1,28,12),new T.MeshBasicMaterial({color:0x03232c}));
 mouth.position.set(0,.046,.09);node.add(mouth);
 const neck=new T.Mesh(new T.CylinderGeometry(.047,.06,.134,32),hologram({color:new T.Color(0x428da1)},power));
 neck.position.set(0,1.466,-.046);root.add(neck);
 for(const side of [-1,1]){
   const drop=new T.Mesh(new T.OctahedronGeometry(.006),new T.MeshBasicMaterial({color:0xffdb82}));
   drop.position.set(side*.084,.066,.012);drop.scale.y=1.75;node.add(drop);
 }
 root.updateMatrixWorld(true);head.attach(node);
 return (speech,blink)=>{
    skull.morphTargetInfluences[0]=speech;
    skull.morphTargetInfluences[1]=blink;
    skull.morphTargetInfluences[2]=speech*.84;
    mouth.visible=speech>.06;mouth.scale.set(.021-.006*speech,.001+.007*speech,.003);
    mouth.position.y=.046-.009*speech;
 };
}
function silk(root,rig,power){
 const gown=new T.Group();root.add(gown);
 const profile=[[1.155,.124,.112,0],[1.113,.134,.118,0],[1.06,.151,.13,.004],
  [.984,.179,.154,.005],[.936,.191,.157,.007],[.855,.2,.153,.008],
  [.78,.207,.158,.012],[.684,.227,.18,.018],[.588,.247,.199,.022],[.525,.265,.208,.026]];
 const trim=new T.MeshBasicMaterial({color:0xffd184});
 const fabric=hologram({color:new T.Color(0x10526a)},power);fabric.transparent=false;fabric.opacity=1;
 const rings=104,verts=[],idx=[],tints=[];
 for(const [j,[y,w,d,fold]] of profile.entries()){
  for(let i=0;i<=rings;i++){
   const t=i/rings*Math.PI*2,r=fold*Math.cos(t*13);
   const fall=(1.155-y)/.63;
   verts.push((w+r)*Math.sin(t),y-fall**3*(.041-.039*Math.cos(t)),(d+r)*Math.cos(t)-.012);
   const shade=.32+.68*Math.pow(fall,2);
   tints.push(.8,shade,.32+shade*.9);
   if(i<rings&&j<profile.length-1){
     const k=j*(rings+1)+i,l=k+rings+1;idx.push(k,l,k+1,k+1,l,l+1);
   }
  }
 }
 const geom=new T.BufferGeometry();
 const pos=new T.Float32BufferAttribute(verts,3);
 geom.setAttribute('position',pos);geom.setAttribute('color',new T.Float32BufferAttribute(tints,3));fabric.vertexColors=true;
 geom.setIndex(idx);geom.computeVertexNormals();
 const skirt=new T.Mesh(geom,fabric);gown.add(skirt);
 function band(y,w,d,h,material){
   const loop=new T.Mesh(new T.TorusGeometry(1,h,8,64),material);
   loop.rotation.x=Math.PI/2;loop.scale.set(w,d,.13);loop.position.set(0,y,-.012);gown.add(loop);
 }
 band(1.132,.134,.119,.065,trim);band(1.108,.138,.123,.017,trim);
 const gem=new T.Mesh(new T.OctahedronGeometry(.019),new T.MeshBasicMaterial({color:0x92fffa}));
 gem.position.set(0,1.12,.112);gem.scale.y=1.35;gown.add(gem);
 const hem=new T.LineLoop(new T.BufferGeometry(),new T.LineBasicMaterial({color:0xffdc98}));
 const edge=new T.Float32BufferAttribute(new Float32Array(rings*3),3);
 hem.geometry.setAttribute('position',edge);hem.frustumCulled=false;gown.add(hem);
 return (t,pace)=>{
  const stride=pace>.005?['LeftLeg','RightLeg'].map(n=>rig[n]?root.worldToLocal(world(rig[n])).z:0):[0,0];
  for(let i=0;i<pos.count;i++){
   const k=i*3,fall=Math.max(0,(1.13-verts[k+1])/.61),x=verts[k];
   const swing=stride[x>0?0:1];
   pos.setXYZ(i,x+.012*fall*pace*Math.sin(t*5),verts[k+1],
    verts[k+2]+fall*fall*(swing*.82+pace*.035*Math.sin(t*5+10*x)));
  }
  for(let i=0;i<rings;i++)edge.copyAt(i,pos,pos.count-rings-1+i);
  edge.needsUpdate=pos.needsUpdate=true;
 };
}
function station(scene){
 const desk=new T.Group();scene.add(desk);desk.visible=false;
 const light=color=>new T.MeshBasicMaterial({color});
 const shell=color=>new T.MeshStandardMaterial({color,metalness:.27,roughness:.46});
 const obsidian=shell(0x161b36),edge=shell(0x495287),frost=light(0x73faff),gold=light(0xffcd6b),velvet=shell(0x392952);
 function add(parent,geo,mat,x,y,z){const o=new T.Mesh(geo,mat);parent.add(o);o.position.set(x,y,z);return o;}
 const prism=(p,m,x,y,z,w,h,d)=>add(p,new T.BoxGeometry(w,h,d),m,x,y,z);
 const slab=(p,m,x,y,z,w,h,d,r=.075)=>{
   const s=new T.Shape(),a=w/2,b=h/2;
   s.moveTo(-a+r,-b);s.lineTo(a-r,-b);s.quadraticCurveTo(a,-b,a,-b+r);s.lineTo(a,b-r);
   s.quadraticCurveTo(a,b,a-r,b);s.lineTo(-a+r,b);s.quadraticCurveTo(-a,b,-a,b-r);
   s.lineTo(-a,-b+r);s.quadraticCurveTo(-a,-b,-a+r,-b);
   return add(p,new T.ExtrudeGeometry(s,{depth:d,bevelEnabled:false,curveSegments:4}),m,x,y,z);
 };
// Astra OS: independent three.js studio. Local axes +Y up, +Z toward viewer.
 const ivory=shell(0xd0e3f2),silver=shell(0x7794ad),ink=shell(0x101b31);
 const glow=light(0x29dddb);
 // Rounded wraparound worktop, open kneehole and two offset pedestals.
 slab(desk,ivory,0,2.93,.40,5.30,.20,1.96,.09);
 slab(desk,ink,0,2.80,.53,5.18,.11,1.79,.05);
 prism(desk,frost,0,2.84,2.38,4.91,.026,.025);
 for(const side of [-1,1]){
   const x=side*2.08;
   slab(desk,ink,x,1.49,.62,1.01,2.63,1.58,.16);
   slab(desk,silver,x,.19,.68,.85,.16,1.42,.06);
   for(let j=0;j<3;j++){
     const y=.67+.797*j;
     slab(desk,ivory,x,y,2.19,.96,.754,.105,.09);
     slab(desk,ink,x,y+.18,2.30,.45,.063,.01,.03);
   }
   prism(desk,glow,x-side*.49,1.50,2.23,.022,2.22,.04);
 }
 slab(desk,ivory,0,2.33,2.06,3.54,.9,.20,.14);
 slab(desk,ink,0,2.34,2.27,2.08,.54,.055,.16);
 for(const [w,z,m] of [[.205,2.34,frost],[.098,2.36,ink]])prism(desk,m,-.73,2.34,z,w,w,.016).rotation.z=Math.PI/4;
 const bars=new T.Group();bars.name='Activity';desk.add(bars);
 for(let i=0;i<13;i++)prism(bars,i<10?frost:gold,-.42+.101*i,2.34,2.37,.052,.25,.024);
 // Padded high-back chair on a swivel base.
 slab(desk,ink,0,3.56,-1.62,2.34,3.20,.36,.38);
 slab(desk,edge,0,3.59,-1.24,2.11,3.01,.18,.33);
 slab(desk,ink,0,1.96,-1.44,2.42,.26,1.61,.12);
 add(desk,new T.CylinderGeometry(.13,.17,1.45,16),silver,0,1.13,-.65);
 for(let j=0;j<5;j++){
   const a=j*Math.PI*.4;
   prism(desk,silver,.52*Math.sin(a),.40,-.65+.52*Math.cos(a),.115,.11,1.17).rotation.y=a;
   add(desk,new T.CylinderGeometry(.14,.14,.12,16),ink,Math.sin(a),.23,-.65+Math.cos(a)).rotation.z=1.57;
 }
 // Monitor, VESA arm, keyboard and mouse.
 const pc=new T.Group();desk.add(pc);pc.position.set(-1.04,3.04,1.97);pc.rotation.y=-.17;
 prism(pc,ink,0,.043,0,.86,.08,.56);
 prism(pc,silver,0,.33,0,.22,.52,.15);
 slab(pc,ink,0,.89,-.10,1.91,1.13,.19,.10);
 slab(pc,edge,0,.89,.091,1.78,1,.024,.08);
 prism(pc,frost,0,.89,.13,.24,.24,.021).rotation.z=.785;
 prism(pc,ink,0,.89,.15,.117,.117,.021).rotation.z=.785;
 const led=prism(pc,gold,0,.49,.125,1.40,.025,.018);
 prism(desk,ink,.19,3.07,1.14,1.67,.07,.53);
 for(let j=0;j<4;j++)prism(desk,silver,.19,3.117,.97+j*.115,1.56,.034,.072);
 add(desk,new T.SphereGeometry(.19,12,8),ivory,1.32,3.07,1.15).scale.set(.82,.5,1.25);
 slab(desk,ink,2.09,3.80,.8,.69,1.54,1.27,.09);
 slab(desk,edge,2.09,3.80,2.075,.615,1.43,.04,.075);
 for(let j=0;j<2;j++){
    const y=3.45+j*.54;
    add(desk,new T.CircleGeometry(.227,32),obsidian,2.09,y,2.12);
    add(desk,new T.TorusGeometry(.181,.017,5,32),j?gold:frost,2.09,y,2.14);
    add(desk,new T.CircleGeometry(.058,16),silver,2.09,y,2.15);
 }
 prism(desk,glow,2.09,4.34,2.14,.28,.029,.03);

 const note=new T.Group();scene.add(note);note.position.set(-1.85,5.65,2.7);
 slab(note,obsidian,0,0,0,1.18,.87,.07,.17);
 slab(note,gold,0,0,.08,.91,.58,.02);
 for(const k of [-1,1])prism(note,obsidian,.2*k,.06,.12,.55,.055,.02).rotation.z=k*.58;
 const cloud=new T.Group();desk.add(cloud);
 for(let i=0;i<27;i++){
  const spark=add(cloud,new T.OctahedronGeometry(.043+(i%4)*.009),i%3?frost:gold,0,0,0);
  spark.position.set(Math.sin(2.4*i)*2.56,0,1.65+Math.cos(i*2.4)*.84);
 }
 const smooth=x=>x*x*(3-2*x);
 const speech=new T.Group();scene.add(speech);
 slab(speech,obsidian,0,0,0,1.78,.74,.05,.22);
 for(let i=0;i<11;i++)prism(speech,i===5?gold:frost,(i-5)*.127,0,.066,.071,.45,.02);
 const mats=new Set();
 desk.traverse(m=>{if(m.isMesh)mats.add(m.material);});
 const sweep=prism(scene,frost,0,0,2.64,5.44,.028,.028);
 let amount=0;
 return function tick(t,dt,phase,notice,voice){
   amount=T.MathUtils.clamp(amount+(phase==='sit'?1:-1)*dt*1.52,0,1);
   const p=smooth(amount),age=(t-notice/1000);
   const surprise=notice&&age>=0&&age<2.5?Math.sin(age*Math.PI/2.5)**2:0;
   desk.visible=p>0;
   // Keep the full dimensions while the surface materialises in front of the chair.
   const alpha=smooth(Math.min(1,p*2));
   for(const m of mats){
     m.opacity=alpha;
     if(m.transparent!==(alpha<1)){m.transparent=alpha<1;m.depthWrite=!m.transparent;m.needsUpdate=true;}
   }
   sweep.visible=amount>0&&amount<1;sweep.position.y=p*4.74;
   speech.visible=voice>0;
   speech.position.set(-1.98,7.44-p*1.74,2.56);
   if(speech.visible)for(let i=1;i<speech.children.length;i++)
     speech.children[i].scale.y=.14+voice*(.4+.66*Math.cos(i*.77+t*10)**2);
   const bars=desk.getObjectByName('Activity');
   if(bars&&desk.visible)bars.children.forEach((bar,i)=>bar.scale.y=.25+.92*Math.sin(t*4+i*.52)**2);
   window.AstraOverlay.seated=p===1;
   window.AstraOverlay.standing=p===0;
   note.visible=surprise>.01&&!speech.visible;note.scale.setScalar(.72+surprise*.42);
   note.position.y=7.39-p*1.75+.11*Math.sin(t*7);
   led.scale.x=.1+.9*(t*.42%1);
   cloud.children.forEach((s,i)=>{const a=(t*.44+i*.717)%1;s.position.y=a*4.8;s.scale.setScalar(Math.sin(a*Math.PI)*(.25+1.6*(1-p)));});
   return [p,surprise];
 };
}
// The supplied Snapshapy asset has no skin. Articulate in normalized model space.
function scout(scene,root){
 const actor=new T.Group();actor.add(root);scene.add(actor);
 const work=station(scene);
 window.AstraOverlay.station='AstraStudio';
 const sun=new T.DirectionalLight(0xffeed9,2.06);sun.position.set(-4,7,6);
 const rim=new T.DirectionalLight(0x84e8ff,2.6);rim.position.set(1,5,-4);
 const sky=new T.HemisphereLight(0xfffbff,0xa9a5df,1.52);
 scene.add(sun,rim,sky);
 const drive={value:new T.Vector4()},motion={value:new T.Vector4()};
 root.traverse(mesh=>{
   if(!mesh.isMesh)return;
   mesh.frustumCulled=false;
   const mat=mesh.material;
   mat.side=T.DoubleSide;
   mat.onBeforeCompile=s=>{
    s.uniforms.uA=drive;s.uniforms.uB=motion;
    s.vertexShader='uniform vec4 uA,uB; varying float stow; mat2 spin(float a){float c=cos(a),s=sin(a);return mat2(c,s,-s,c);}\n'+s.vertexShader.replace('#include <begin_vertex>',`
     vec3 q=position;
     float time=uA.x, sit=uA.y, alert=uA.z, walk=uA.w;
     float side=sign(q.x+.013), h=q.y;
     float phase=uB.x, voice=uB.y;
     float stepCycle=side*sin(phase)*walk;
     float isTail=smoothstep(.10,.145,q.x)*(1.-smoothstep(-.025,.012,q.z))*smoothstep(.55,.65,h);
     float head=smoothstep(.817,.855,h)*(1.-smoothstep(.079,.111,abs(q.x)))*(1.-isTail);
     float sleeve=q.x<0.?smoothstep(.071,.125,-q.x):smoothstep(.085,.135,q.x);
     sleeve*=smoothstep(.415,.55,h)*(1.-isTail);
     if(q.x>0. && h<.62)sleeve*=smoothstep(.13,.185,q.x);
     if(q.x>0.)sleeve*=1.-smoothstep(.674,.728,h)*smoothstep(.123,.153,q.x);
     float grip=smoothstep(.088,.156,-q.x)*smoothstep(.747,.782,h);
     stow=step(.748,h)*step(.133,-q.x)*smoothstep(.08,.38,sit);
     vec3 v=q;
     // Hip and knee bends are composed in a two-link chain.
     if(h<.59){
       float thigh=smoothstep(.0,.105,.585-h);
       float shin=1.-smoothstep(.202,.275,h);
       float knee=shin*(sit*1.35+walk*max(0.,side*cos(phase))*.57);
       float lift=thigh*(sit*1.35+stepCycle*.40);
       v.yz=spin(knee)*(v.yz-vec2(.237,.045))+vec2(.237,.045);
       v.yz=spin(-lift)*(v.yz-vec2(.547,.028))+vec2(.547,.028);
       v.x-=.31*sit*thigh*q.x;
       v.x+=.048*sit*thigh;
     }
     if(sleeve>0.){
       vec3 shoulder=vec3(.09*side,.792,.016);
       vec3 arm=q-shoulder;
       float fold=smoothstep(.015,.075,length(arm));
       float type=sin(time*10.+side*1.9);
       float wrist=q.x<0.?smoothstep(.127,.18,-q.x):1.-smoothstep(.558,.698,h);
       vec3 elbow=vec3(.123*side,.627,.064);
       vec3 keys=vec3(.078*side,.649+.007*type,.211);
       vec3 working=mix(mix(shoulder,elbow,fold),keys,wrist);
       working+=.39*(q-vec3(q.x<0.?-.173:.198,q.x<0.?.772:.558,.079))*wrist;
       arm.yz=spin(stepCycle*.27+alert*side*.17)*arm.yz;
       arm.xy=spin(.035*sin(time*1.8)*side)*arm.xy;
       v=mix(v,mix(arm+shoulder,working,sit*fold),sleeve);
       if(stow>.5){
          vec3 prop=q-vec3(-.2,.82,.13);
          v=vec3(-.028,.72,-.18)+vec3(prop.y,prop.x,-prop.z);
       }
     }
     if(head>0.){
       vec3 face=q-vec3(.0,.824,.008);
       face.yz=spin(.028*sin(time*1.65)-alert*.19+sit*.15+.018*voice)*face.yz;
       face.xz=spin(.054*sin(time*.95)+alert*.32+sit*(.035*sin(time*2.7)))*face.xz;
       v=mix(v,face+vec3(.0,.824,.008),head);
     }
     v.z+=isTail*(.04*sin(time*2.3)+alert*.053);
     v.x+=isTail*.014*cos(time*2.);
     v.y+=.003*sin(time*2.)*smoothstep(.55,.78,h);
     vec3 transformed=v;
    `);
    s.fragmentShader='varying float stow;\n'+s.fragmentShader.replace('#include <opaque_fragment>',`
      if(stow>.004 && stow<.994)discard;
      outgoingLight+=vec3(.03,.13,.16)*pow(1.-abs(normal.z),3.);
      #include <opaque_fragment>
    `);
   };
 });
 let last=0,stride=0,turn=0;
 window.AstraOverlay.model='AstraScout';
 return {motion:true,update(state,level,pace,heading,gesture,office,notice){
   const t=performance.now()/1000,dt=Math.min(.12,t-last);last=t;
   const [seat,alert]=work(t,dt,office,notice,state==='speaking'?.36+.64*level:0);
   const walking=pace*(1-seat);
   stride+=dt*(6.55+walking*1.32);
   turn+=(heading*walking-turn)*(1-Math.exp(-dt*5));
   drive.value.set(t,seat,alert,walking);
   motion.value.set(stride,state==='speaking'?level:0,turn,gesture);
   actor.scale.setScalar(7.84);
   actor.position.set(-.03+walking*.075*Math.sin(stride)+seat*.14,.12-seat*2.02+alert*.13+.083*walking*Math.abs(Math.sin(stride*2)),.07-seat*1.07-.7*Math.sin(seat*Math.PI));
   actor.rotation.set(.02+seat*.025+(state==='sleeping'?.13:state==='surprised'?-.08:0),.10+.029*Math.sin(t*.86)+turn*.38+alert*.17-seat*.31+(state==='speaking'?seat*.24:0),.012*Math.sin(t*1.32)+walking*.025*Math.sin(stride)+(state==='playful'?.12:state==='happy'?.05:0));
   actor.updateMatrixWorld(true);
 }};
}
export async function mount(scene){
 const files={model:'astra.glb',clips:[]};
 const loader=new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
 const model=await loader.loadAsync(new URL(files.model,import.meta.url).href);
 if(model.scene.getObjectByName('AstraScout'))return scout(scene,model.scene);
 const root=model.scene,rig=skeleton(root),faces=[],power={value:0};
 root.traverse(m=>{
  if(!m.isMesh)return;
  m.frustumCulled=false;
  faceParts(m);
  if(m.morphTargetInfluences)faces.push(m);
  m.material=Array.isArray(m.material)?m.material.map(mat=>hologram(mat,power)):hologram(m.material,power);
 });
 const group=new T.Group();
 group.add(root);
 if(model.parser.json.extensions?.VRM)root.rotation.y=Math.PI;
 root.updateMatrixWorld(true);
 const bounds=new T.Box3().setFromObject(root,true);
 const scale=7.92/(bounds.max.y-bounds.min.y);
 if(!isFinite(scale)||scale<=0||!faces.length&&!root.children.length)throw Error('Empty GLB');
 root.position.y-=bounds.min.y;
 root.position.x-=(bounds.min.x+bounds.max.x)/2;
 group.scale.setScalar(scale);group.updateMatrixWorld(true);
 const clips={},mix=new T.AnimationMixer(root);
 let walk;
 try{
  const data=await new FBXLoader().loadAsync('/walking.fbx');
  walk={scene:data,animations:data.animations};
 }catch(e){console.warn('Use built-in gait',e);}
 for(const key of ['idle','walking','talking','thinking','acting']){
  let embedded=model.animations.find(c=>c.name.toLowerCase().includes(key));
  let input=key==='walking'?walk:null;
  if(files.clips.includes(key)){
   try{input=await loader.loadAsync('/mixamo-'+key+'.glb');}catch(e){console.warn('Invalid motion clip',key);}
  }
  clips[key]=mix.clipAction(embedded||clipFor(root,rig,key,input));
 }
 scene.add(new T.HemisphereLight(0xe4f6ff,0x7094a1,1.8));
 const keyLight=new T.DirectionalLight(0xfff0da,2.1);
 keyLight.position.set(-2,4,5);scene.add(keyLight,group);
 let prev,now=performance.now(),turn=0,voice=0;
 const head=rig.Head||rig.J_Bip_C_Head,rest=head?.quaternion.clone();
 let expression,dress;
 if(files.model==='avatar.glb'&&head){
   dress=silk(root,rig,power);
   try{
    expression=await portrait(root,head,power);
    root.traverse(m=>{if(/^mesh_0_(1|3|5|6|8)$/.test(m.name))m.visible=false;});
   }catch(e){console.warn('Portrait unavailable',e);makeHair(root,head,power);}
 }
 return {
  update(state,level,pace,heading,gesture){
   const t=performance.now()/1000,dt=Math.max(0,Math.min(.15,t-now/1000));now=t*1000;
   const key=pace>.42?'walking':state==='speaking'?'talking':state==='working'||state==='surprised'||state==='playful'?'acting':state==='listening'||state==='happy'||state==='sleeping'?'idle':state;
   const action=clips[key]||clips.idle;
   if(action!==prev){prev?.fadeOut(.38);action.reset().fadeIn(prev?.38:0).play();prev=action;}
   if(head)head.quaternion.copy(rest);
   mix.update(dt);
   const amplitude=state==='speaking'?Math.min(1,level*1.48):0;
   voice+=(amplitude-voice)*(1-Math.exp(-dt*(amplitude>voice?26:13)));
   const speaking=voice;
   turn+=(heading*pace-turn)*(1-Math.exp(-dt*4));
   const blink=Math.pow(Math.max(0,Math.cos(t*1.46)),510);
   power.value=level+gesture*.43;
   expression?.(speaking,blink);
   dress?.(t,pace);
   if(head){
    const basis=head.parent.getWorldQuaternion(new Q()).invert();
    head.quaternion.premultiply(new Q().setFromAxisAngle(new V(0,1,0).applyQuaternion(basis),.055*Math.sin(t*.85)-turn*.20));
    head.quaternion.premultiply(new Q().setFromAxisAngle(new V(1,0,0).applyQuaternion(basis),.037*Math.sin(t*2.15)+speaking*.059));
   }
   for(const f of faces){
    for(const [name,index] of Object.entries(f.morphTargetDictionary)){
     f.morphTargetInfluences[index]=/blink|close/i.test(name)?blink:/brow/i.test(name)?.16+.52*speaking:/smile/i.test(name)?(state==='happy'||state==='playful'?.70:state==='sleeping'?.02:.24):/funnel/i.test(name)?.25*speaking:/viseme/i.test(name)?.22*speaking:.86*speaking;
    }
   }
   const phase=2*Math.PI*action.time/Math.max(.1,action.getClip().duration);
   group.position.x=.037*pace*Math.sin(phase);
   group.position.y=.095+.018*Math.sin(t*1.76)*(1-pace)-pace*.024*Math.cos(phase*2);
   group.rotation.y=.048*Math.sin(t*.66)+turn*.32;
   group.rotation.z=.008*Math.sin(t*1.16)+pace*.012*Math.sin(phase)+(state==='playful'?.12:state==='happy'?.05:state==='sleeping'?.08:0);
   group.updateMatrixWorld(true);
  },motion:!!walk
 };
}
