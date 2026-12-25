'use strict';
const $=s=>document.getElementById(s),canvas=$('screen'),gl=canvas.getContext('webgl2',{antialias:true,stencil:true});
if(!gl){$('phase').textContent='Enable WebGL 2 or open in Chrome';throw Error('WebGL 2 required')}
const vs=`#version 300 es
in vec3 p,n,c;
uniform vec3 right,up,eye,center,origin,offset;
uniform vec2 scale,turn;uniform float roll,persp,camDist,tanHalf;
uniform highp int pass;
out vec3 normal,pos,color;
out vec2 ndcXY;
vec3 rot(vec3 a){a.yz=mat2(cos(roll),sin(roll),-sin(roll),cos(roll))*a.yz;return vec3(turn.x*a.x+turn.y*a.z,a.y,turn.x*a.z-turn.y*a.x);}
void main(){
 if(pass==3){gl_Position=vec4(p.xy,.9999,1.);ndcXY=p.xy;pos=p;color=c;normal=vec3(0,0,1);return;}
 pos=rot(p-origin)+offset;normal=rot(n);color=c;
 if(pass==1){pos.xy+=pos.z*vec2(.44,.30);pos.z=.003;}
 vec3 d=pos-center;
 if(persp>.5){
  float zf=camDist-dot(d,eye);
  float aspect=scale.y/scale.x;
  float x=dot(d,right)/(tanHalf*aspect);
  float y=dot(d,up)/tanHalf;
  float zN=.05,zF=600.;
  float zClip=((zF+zN)*zf-2.*zF*zN)/(zF-zN);
  gl_Position=vec4(x,y,zClip,zf);
 }else{
  gl_Position=vec4(dot(d,right)*scale.x,dot(d,up)*scale.y,-dot(d,eye)/400.,1.);
 }
}`;
const fs=`#version 300 es
precision highp float;
in vec3 normal,pos,color;
in vec2 ndcXY;
uniform highp int pass;
uniform vec3 right,up,eye,origin,center;
uniform vec2 scale;
uniform float persp,tanHalf;
out vec4 frag;
float hash(vec2 v){vec3 a=fract(vec3(v.xyx)*vec3(.1031,.103,.0973));a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);}
void main(){
 if(pass==3){
  float sy=ndcXY.y;
  if(persp>.5&&origin.x<=.5){
   float aspect=scale.y/scale.x;
   vec3 ray=normalize(-eye+right*(ndcXY.x*tanHalf*aspect)+up*(ndcXY.y*tanHalf));
   sy=ray.z*2.4;
  }
  float t=clamp(ndcXY.y*.5+.5,0.,1.);
  vec3 sky=origin.x>.5
   ? mix(vec3(.062,.122,.166),vec3(.112,.210,.275),pow(t,.85))
   : (sy<0. ? mix(vec3(.24,.46,.30),vec3(.78,.86,.91),smoothstep(-.35,0.,sy)) : mix(vec3(.82,.89,.94),vec3(.46,.66,.83),pow(min(sy,1.),.72)));
  frag=vec4(sky,1.);return;
 }
 if(pass==1){frag=vec4(.022,.058,.066,.26);return;}
 if(pass==2){
  // Legal crease alignment: near stumps q.x=0 (x=-0.92m), popping crease q.x=1.22 (x=+0.30m), far stumps q.x=20.12 (x=+19.20m)
  vec2 q=pos.xy+vec2(.92,0.);
  float s=mod(floor(q.x/1.5),2.);
  vec3 base=mix(vec3(.225,.455,.292),vec3(.272,.512,.344),s);
  float noise=hash(floor(q*220.))-.5;
  if(abs(q.y)<1.525 && q.x>-2.1 && q.x<22.2){
   base=vec3(.788,.686,.496)+(.042*noise+.014*sin(q.y*43.)+.011*sin(q.y*73.+q.x));
   // Subtle realistic footmark wear right behind the popping creases
   float wear=exp(-pow((q.x-.95)/.45,2.)-pow(q.y/.55,2.))+exp(-pow((q.x-19.15)/.45,2.)-pow(q.y/.55,2.));
   base-=vec3(.055,.058,.045)*wear;
   float x=min(abs(q.x),abs(q.x-20.12));
   if((abs(x-1.22)<.018 && q.x>0. && q.x<20.12)||(x<.017 && abs(q.y)<1.32)||(abs(abs(q.y)-1.32)<.016 && (q.x<1.22||q.x>18.9)))base=vec3(.98,.97,.90);
   if(q.x<0.||q.x>20.12)base*=.93;
  }
  if(abs(q.y)<1.85&&min(abs(q.x-1.22),abs(q.x-18.90))<.025)base=vec3(1.);
  float distFade=smoothstep(28.,110.,length(pos.xy-center.xy));
  vec3 col=mix(base+noise*.038,vec3(.74,.84,.89),distFade*.52);
  frag=vec4(col,1.);return;
 }
 // Material-aware dual-light studio PBR-inspired shading
 vec3 N=normalize(normal);
 if(dot(N,eye)<0.)N=-N;
 vec3 V=normalize(eye);
 vec3 L1=normalize(vec3(-.44,-.36,.82));
 vec3 L2=normalize(vec3(.68,.52,.38));
 float maxC=max(color.r,max(color.g,color.b)),minC=min(color.r,min(color.g,color.b));
 float sat=(maxC-minC)/max(maxC,.001);
 float isMetal=smoothstep(.22,.08,sat)*smoothstep(.42,.68,maxC);
 float isOrange=smoothstep(.55,.78,color.r)*smoothstep(.20,.42,color.g)*smoothstep(.30,.12,color.b);
 float isMatte=smoothstep(.30,.16,maxC);
 float shininess=mix(mix(28.,68.,isMetal),11.,isMatte);
 float specAmt=mix(mix(.36,.64,isMetal),.11,isMatte)+isOrange*.14;
 float ndl1=max(dot(N,L1),0.),ndl2=max(dot(N,L2),0.);
 float hemi=.5+.5*N.z;
 vec3 ambient=mix(vec3(.30,.34,.31),vec3(.48,.54,.60),hemi);
 float ao=mix(.80,1.,smoothstep(0.,.14,pos.z));
 vec3 H1=normalize(L1+V),H2=normalize(L2+V);
 float spec1=pow(max(dot(N,H1),0.),shininess)*specAmt;
 float spec2=pow(max(dot(N,H2),0.),shininess*.5)*specAmt*.30;
 float fresnel=pow(1.-max(dot(N,V),0.),3.2)*mix(.10,.30,isMetal+isOrange*.45);
 vec3 specCol=mix(vec3(1.,.98,.95),color*.55+.45,isMetal*.58+isOrange*.50);
 vec3 lit=(color*(ambient+vec3(1.,.97,.92)*(.64*ndl1)+vec3(.74,.86,.98)*(.22*ndl2))+specCol*(spec1+spec2+fresnel))*ao;
 frag=vec4(lit,1.);
}`;
const prog=gl.createProgram();
for(let [kind,src] of [[gl.VERTEX_SHADER,vs],[gl.FRAGMENT_SHADER,fs]]){
 const sh=gl.createShader(kind);gl.shaderSource(sh,src);gl.compileShader(sh);
 if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(sh));gl.attachShader(prog,sh)}
gl.linkProgram(prog);if(!gl.getProgramParameter(prog,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(prog));gl.useProgram(prog);
const loc=k=>gl.getUniformLocation(prog,k),u3=(k,a)=>gl.uniform3fv(loc(k),a),zero=[0,0,0],D=Math.PI/180;
const sub=(a,b)=>a.map((x,i)=>x-b[i]),add=(a,b)=>a.map((x,i)=>x+b[i]),mul=(a,s)=>a.map(v=>v*s),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),cross=([a,b,c],[d,e,f])=>[b*f-c*e,c*d-a*f,a*e-b*d],norm=a=>mul(a,1/(Math.hypot(...a)||1)),turn=([x,y,z],t)=>[x*Math.cos(t)+z*Math.sin(t),y,z*Math.cos(t)-x*Math.sin(t)];
const verts=[],sets={};
function triangle(a,b,c,col,sphere=false){
 let n=norm(cross(sub(b,a),sub(c,a)));
 for(let p of [a,b,c])verts.push(...p,...(sphere?norm(sub(p,[0,0,.96])):n),...col)
}
function box(x0,y0,z0,x1,y1,z1,col){
 let p=[[x0,y0,z0],[x1,y0,z0],[x1,y1,z0],[x0,y1,z0],[x0,y0,z1],[x1,y0,z1],[x1,y1,z1],[x0,y1,z1]];
 for(let [a,b,c,d] of [[4,5,6,7],[1,0,3,2],[0,1,5,4],[2,3,7,6],[1,2,6,5],[3,0,4,7]]){triangle(p[a],p[b],p[c],col);triangle(p[a],p[c],p[d],col)}
}
function rod(a,b,r,col,seg=16){
 let w=norm(sub(b,a)),u=norm(cross(w,Math.abs(w[2])>.9?[1,0,0]:[0,0,1])),v=cross(w,u);
 function ring(i){return add(mul(u,r*Math.cos(i*2*Math.PI/seg)),mul(v,r*Math.sin(i*2*Math.PI/seg)))}
 for(let i=0;i<seg;i++){let A=add(a,ring(i)),B=add(a,ring(i+1)),C=add(b,ring(i)),E=add(b,ring(i+1));triangle(A,B,C,col);triangle(B,E,C,col);triangle(C,E,b,col);triangle(B,A,a,col)}
}
function batch(key,fn){let i=verts.length/9;fn();sets[key]=[i,verts.length/9-i]}
batch('sky',()=>{let p=[[-1,-1,0],[1,-1,0],[1,1,0],[-1,1,0]];triangle(p[0],p[1],p[2],zero);triangle(p[0],p[2],p[3],zero)});
batch('ground',()=>{let p=[[-320,-320,0],[320,-320,0],[320,320,0],[-320,320,0]];triangle(p[0],p[1],p[2],zero);triangle(p[0],p[2],p[3],zero)});
// Group all 179 V9 parts + 4 arm-length variant meshes cleanly by exact component tag
const groups=['FINGER','DRIVER','ROD','PINION','WSERVO','FORK','FIX','ARM','WRIST','GATE','BALL','380','410','440','B380','B410','B440'];
function partGroup(name){
 let tag=name.includes('  ')?name.split('  ')[1]:name;
 if(tag==='WRIST_NearFork')return 'FORK';
 if(tag==='ARM_Beam_IBeam')return '410';
 if(tag==='380_Beam')return '380';
 if(tag==='440_Beam')return '440';
 if(tag==='ARM_WristBelt_GT3')return 'B410';
 if(tag==='380_Belt')return 'B380';
 if(tag==='440_Belt')return 'B440';
 if(tag==='ARM_WristPulley_16T'||tag==='ARM_WristServoShaft')return 'WSERVO';
 return tag.split('_')[0];
}
function timingBar(cx,cz,y,r0,r1,ang,hw,col){
 let sa=Math.sin(ang),ca=Math.cos(ang),nx=ca*hw,nz=-sa*hw;
 let p0=[cx+sa*r0-nx,y,cz+ca*r0-nz],p1=[cx+sa*r0+nx,y,cz+ca*r0+nz];
 let p2=[cx+sa*r1+nx,y,cz+ca*r1+nz],p3=[cx+sa*r1-nx,y,cz+ca*r1-nz];
 triangle(p0,p1,p2,col);triangle(p0,p2,p3,col);
}
for(let g of groups)batch(g,()=>{
 meshes.forEach(([name,hex,xyz,indices])=>{
 if(partGroup(name)!==g)return;
 let tag=name.includes('  ')?name.split('  ')[1]:name;
 let isBall=tag==='BALL_Cricket';
 let points=[];for(let j=0;j<xyz.length;j+=3)points.push(xyz.slice(j,j+3).map(x=>x*.001));
 let col=hex.match(/../g).map(h=>parseInt(h,16)/255);
 if(isBall)col=[.80,.07,.14];
 for(let j=0;j<indices.length;j+=3){
 let tri=indices.slice(j,j+3).map(k=>points[k]);
 triangle(...tri,col,isBall)}
 });
 // High-contrast pulley rotation markers so 3:1 and 2:1 belt ratios are visibly clear at slow motion
 if(g==='PINION'){
  for(let y of [.1018,.1262]){timingBar(-.175,.290,y,.0055,.0185,0,.0022,[.96,.40,.12]);timingBar(-.175,.290,y,.0055,.0165,Math.PI,.0016,[.92,.94,.96])}
 }
 if(g==='ARM'){
  for(let y of [.1018,.1262]){
   timingBar(0,.550,y,.028,.0505,0,.0042,[.96,.40,.12]);
   for(let k of [1,2])timingBar(0,.550,y,.030,.049,k*2*Math.PI/3,.0028,[.94,.96,.98])
  }
 }
 if(g==='WSERVO')timingBar(.046,.608,.0337,.002,.0070,0,.0013,[.96,.40,.12]);
 if(g==='WRIST'){timingBar(0,.870,.0378,.004,.0165,0,.0018,[.96,.40,.12]);timingBar(0,.870,.0378,.004,.015,Math.PI,.0013,[.92,.94,.96])}
});
// Engineered 0.90 m steel pitch stand (sits cleanly inside legal crease box X[-0.360,+0.289] < +0.300 popping crease)
batch('stand',()=>{
 const deck=[.19,.24,.29],tube=[.24,.29,.35],collar=[.94,.36,.11],pad=[.10,.12,.14],alum=[.76,.80,.84];
 // Top mounting plate + perimeter reinforcement rail matching V9's 528x370 mm base
 box(-.278,-.122,.876,.278,.282,.900,deck);
 box(-.268,-.112,.856,.268,.272,.876,tube);
 // 4 orange locator rings cradling V9's 4 leveling feet at (±0.220, -0.080) & (±0.220, +0.240)
 for(let fx of [-.220,.220])for(let fy of [-.080,.240])rod([fx,fy,.898],[fx,fy,.905],.025,collar,18);
 // 4 splayed steel legs (front pads strictly behind +0.300 popping crease; rear pads splayed back for anti-tipping)
 const legs=[
  [[-.235,-.090,.868],[-.355,-.178,.018]],
  [[ .235,-.090,.868],[ .262,-.178,.018]],
  [[-.235, .248,.868],[-.355, .336,.018]],
  [[ .235, .248,.868],[ .262, .336,.018]]
 ];
 for(let [a,b] of legs){
  rod(a,b,.017,tube,14);
  // Telescopic height-lock collar + inner silver extension sleeve
  let mid=add(mul(a,.54),mul(b,.46)),hi=add(mul(a,.58),mul(b,.42));
  rod(hi,mid,.022,collar,14);
  let foot=[b[0],b[1],0];
  rod(foot,[b[0],b[1],.022],.025,pad,16);
 }
 // Horizontal tie-bars at Z = 0.30 m + rear/side diagonal cross-bracing
 const lerp=(a,b,t)=>add(mul(a,1-t),mul(b,t));
 const p30=legs.map(([a,b])=>lerp(a,b,.66));
 const p78=legs.map(([a,b])=>lerp(a,b,.14));
 for(let [i,j] of [[0,1],[1,3],[3,2],[2,0]])rod(p30[i],p30[j],.011,alum,12);
 // Diagonal shear braces on rear and sides
 rod(p30[0],p78[2],.009,tube,10);rod(p30[2],p78[0],.009,tube,10);
 rod(p30[1],p78[3],.009,tube,10);rod(p30[3],p78[1],.009,tube,10);
});
// Cricket pitch wickets: near stumps at X = -0.92 m, far stumps at X = +19.20 m (exact 20.12 m pitch)
batch('pitch',()=>{
 let wood=[.98,.84,.58],paint=[.10,.25,.38];
 for(let x of [-.92]){
  for(let y of [-.095,0,.095]){rod([x,y,0],[x,y,.711],.018,wood,18);rod([x,y,.41],[x,y,.56],.0185,paint,18)}
  for(let y of [-.095,0])rod([x,y,.718],[x,y+.095,.718],.011,wood,14)
 }
});
batch('sticks',()=>{
 for(let y of [-.095,0,.095]){
  let x=19.20;rod([x,y,0],[x,y,.711],.018,[.98,.78,.44],18);
  for(let [lo,hi] of [[.1,.15],[.41,.55],[.65,.675]])rod([x,y,lo],[x,y,hi],.0187,[.08,.20,.34],18)
 }
});
batch('cap',()=>{rod([0,-.0475,0],[0,.0475,0],.006,[.98,.85,.58],12);rod([0,-.029,0],[0,.029,0],.011,[.98,.48,.09],14)});
gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(verts),gl.STATIC_DRAW);
['p','n','c'].forEach((k,i)=>{let id=gl.getAttribLocation(prog,k);gl.vertexAttribPointer(id,3,gl.FLOAT,false,36,12*i);gl.enableVertexAttribArray(id)});verts.length=0;
function render(key,o=zero,b=zero,t=0){
 u3('origin',o);u3('offset',b);gl.uniform2f(loc('turn'),Math.cos(t),Math.sin(t));gl.drawArrays(gl.TRIANGLES,...sets[key])
}
function drawBackdrop(dark){
 gl.disable(gl.DEPTH_TEST);gl.depthMask(false);gl.uniform1i(loc('pass'),3);
 u3('origin',[dark?1:0,0,0]);gl.drawArrays(gl.TRIANGLES,...sets['sky']);
 gl.depthMask(true);gl.enable(gl.DEPTH_TEST);
}
const TAN_HALF=Math.tan(21*D);
const CAM_PRESETS={
 pitch:    {yaw:-.16, tilt:.48, target:'pitch',   persp:true},
 guide:    {yaw:-.14, tilt:.14, target:'ball',    persp:true},
 mechanism:{yaw: .50, tilt:.26, target:'machine', persp:true},
 bowler:   {yaw:-1.49,tilt:.085,target:'bowler',  persp:true},
 batter:   {yaw: 1.545,tilt:.045,target:'batter', persp:true},
 bounce:   {yaw:-.26, tilt:.13, target:'bounce',  persp:true},
 wicket:   {yaw:-.78, tilt:.28, target:'wicket',  persp:true},
 drive:    {yaw:-2.35,tilt:.26, target:'drive',   persp:true},
 grip:     {yaw: .58, tilt:.20, target:'wrist',   persp:true},
 hero:     {yaw: .58, tilt:.30, target:'machine', persp:true},
 front:    {yaw: 1.5708,tilt:.04,target:'machine',persp:false},
 rear:     {yaw:-2.54,tilt:.32, target:'machine', persp:true},
 side:     {yaw: .00, tilt:.025,target:'machine', persp:false},
 sideR:    {yaw: 3.1416,tilt:.025,target:'machine',persp:false},
 pitchSide:{yaw: .00, tilt:.035,target:'pitch',   persp:false},
 top:      {yaw: .00, tilt:1.545,target:'machine',persp:false},
 low:      {yaw: .42, tilt:.02, target:'machine', persp:true},
};
const CYCLE_VIEWS=['pitch','bowler','batter','pitchSide','bounce','wicket','guide','mechanism','hero','front','side','rear','sideR','top','low','drive','grip'];
let view='pitch',focusTarget='pitch',usePersp=true,yaw=-.16,tilt=.48,zoom=1,pan=[0,0,0],project,R,U,width,height,span;
let mechYaw=.20,mechTilt=.10,mechZoom=1;
let mountDz=.90,manualDz=.90;
let activeCamDist=1,activePersp=false,activeSplit=.57,activeWidth=1,activeHeight=1;
// Exact V9 benchtop prototype pivot coordinates (m, relative to V9 base Z=0; shifted vertically by mountDz)
const shoulder0=[0,0,.55],w0=[0,0,.87],pin0=[.046,0,.922],mot0=[-.175,0,.29],wSrv0=[.046,0,.608];
function setProjUniforms(pFlag,dist){
 gl.uniform1f(loc('persp'),pFlag?1:0);
 gl.uniform1f(loc('camDist'),dist);
 gl.uniform1f(loc('tanHalf'),TAN_HALF);
}
function minTiltFor(cz,baseSpan){
 const dist=Math.max(.2,(baseSpan/zoom)*.5/TAN_HALF);
 if(!usePersp)return .005;
 const s=(.06-cz)/dist;
 return s>=.99?1.5:Math.max(-.24,Math.asin(Math.max(-1,s)));
}
function drawGizmo(){
 const g=$('gizmo');if(!g)return;
 const mech=view==='mechanism';
 g.classList.toggle('mech',mech);
 const eye=[Math.sin(yaw)*Math.cos(tilt),-Math.cos(yaw)*Math.cos(tilt),Math.sin(tilt)];
 const rV=[Math.cos(yaw),Math.sin(yaw),0],uV=cross(eye,rV);
 const axes=[
  {v:[1,0,0],  lbl:'+X', col:'#e85b3a', view:'batter', tip:'Batter POV (+X)'},
  {v:[-1,0,0], lbl:'−X', col:'#8c4b3c', view:'bowler', tip:'Bowler POV (−X)'},
  {v:[0,1,0],  lbl:'+Y', col:'#3db87a', view:'sideR',  tip:'Side R · Belt (+Y)'},
  {v:[0,-1,0], lbl:'−Y', col:'#2b7d59', view:'side',   tip:'Side L · Front (−Y)'},
  {v:[0,0,1],  lbl:'+Z', col:'#4aa3f0', view:'top',    tip:'Top Plan (+Z)'},
 ].map(a=>({...a,sx:dot(a.v,rV)*28,sy:-dot(a.v,uV)*28,sz:dot(a.v,eye)})).sort((a,b)=>a.sz-b.sz);
 let s='';
 for(const a of axes){
  const main=a.lbl[0]==='+';
  s+=`<line x1="0" y1="0" x2="${a.sx.toFixed(1)}" y2="${a.sy.toFixed(1)}" stroke="${a.col}" stroke-width="${main?2.2:1.4}" stroke-opacity="${a.sz<-.1?.45:.95}"/>`;
  const rad=main?8.4:6.6;
  s+=`<g class="axis-btn" data-gview="${a.view}"><title>${a.tip}</title><circle cx="${a.sx.toFixed(1)}" cy="${a.sy.toFixed(1)}" r="${rad}" fill="${a.col}" fill-opacity="${a.sz<-.15?.52:.98}" stroke="#0d2230" stroke-width="1"/><text x="${a.sx.toFixed(1)}" y="${(a.sy+2.8).toFixed(1)}" text-anchor="middle" fill="#fff" font-size="${main?7.4:6.6}" font-weight="700">${a.lbl}</text></g>`;
 }
 s+=`<g class="axis-btn" data-gview="hero"><title>Hero 3/4 Isometric</title><circle cx="0" cy="0" r="5.2" fill="#eef4f7" stroke="#0d2230" stroke-width="1.2"/></g>`;
 g.innerHTML=s;
 g.querySelectorAll('[data-gview]').forEach(el=>el.onclick=e=>{e.stopPropagation();preset(el.dataset.gview)});
}
function syncCamUI(){
 const yawDeg=Math.round(((yaw/D)%360+540)%360-180);
 const tiltDeg=Math.round(tilt/D);
 const ro=$('camReadout');if(ro)ro.textContent=`${yawDeg}° · ${tiltDeg}° · ${zoom.toFixed(1)}×`;
 const ft=$('focusTarget');if(ft&&ft.value!==focusTarget)ft.value=focusTarget;
 const pb=$('projBtn');if(pb){pb.textContent=usePersp?'3D Persp':'Ortho';pb.classList.toggle('on',usePersp)}
 drawGizmo();
}
function scene(row){
 const dz=mountDz, sh=[0,0,.55+dz], mot=[-.175,0,.29+dz], lift=[0,0,dz];
 let a=row[5]*D,b=a+row[9]*D,c=b+row[6]*D;
 let W=add(sh,turn([0,0,radius/1000-.09],a)),H=add(W,turn(sub(pin0,w0),b)),ball=[row[1]/1000,0,row[2]/1000];
 let wsP=add(sh,turn(sub(wSrv0,shoulder0),a));
 width=canvas.clientWidth;height=canvas.clientHeight;
 let ratio=Math.min(devicePixelRatio,2);
 if(canvas.width!==Math.round(width*ratio)||canvas.height!==Math.round(height*ratio)){canvas.width=Math.round(width*ratio);canvas.height=Math.round(height*ratio)}
 activeWidth=width;activeHeight=height;
 gl.viewport(0,0,canvas.width,canvas.height);
 const mech=view==='mechanism', split=width>600?.57:.5;
 activeSplit=split;
 let vw=mech?width*split:width;
 let baseCenter=[0,.05,.52+dz*.52], baseSpan=Math.max(1.38+dz*.82,(1.32+dz*.78)*height/vw);
 const bx=(impact?impact[1]/1000:14.2);
 if(view==='bowler'){
  baseCenter=[6.6,0,.78+dz*.26];baseSpan=Math.max(10.0,8.8*height/vw);
 }else if(view==='batter'){
  baseCenter=[9.9,0,.72];baseSpan=Math.max(9.8,8.8*height/vw);
 }else if(focusTarget==='pitch'){
  const ext=Math.max(strike||manual?20.5:Math.max(3.6,rows.at(-1)[1]/1000+.8),saved?.rows.at(-1)[1]/1000||0);
  baseCenter=strike||manual?[9.25,0,.56+dz*.28]:[(ext-.92)/2,0,.56+dz*.35];
  baseSpan=strike||manual?Math.max(7.2,24.6*height/vw):Math.max(2.0+dz*.6,(ext+1.4)*height/vw);
 }else if(focusTarget==='machine'){
  baseCenter=[0,.04,.48+dz*.50];
  baseSpan=Math.max(1.56+dz*.95,(1.44+dz*.88)*height/vw);
 }else if(focusTarget==='drive'){
  baseCenter=[-.08,.08,.39+dz];
  baseSpan=Math.max(.58,.66*height/vw);
 }else if(focusTarget==='wrist'){
  baseCenter=add(W,turn([0,0,.068],b));
  baseSpan=Math.max(.26,.28*height/vw);
 }else if(focusTarget==='bounce'){
  baseCenter=[bx,0,.22];
  baseSpan=Math.max(2.1,2.4*height/vw);
 }else if(focusTarget==='wicket'){
  const u=strike?Math.max(0,Math.min(1,(clock-strike[0]-.025)/.41)):0,sm=u*u*(3-2*u);
  baseCenter=[19.29+.22*sm,0,.46];
  baseSpan=Math.max(1.38+.62*sm,(2.05+2.6*sm)*height/vw);
 }else if(focusTarget==='ball'){
  const d=Math.max(0,ball[0]-.15),g=d*d/(d*d+1.4);
  baseCenter=[d*.88+g*.12*d,0,(.58+dz*.7)*(1-g)+g*(.46+.48*ball[2])];
  baseSpan=Math.max(1.65+dz*.55+1.1*g,(2.1+dz*.4+1.2*g)*height/vw);
 }
 if(mech){
  gl.viewport(0,0,Math.round(canvas.width*split),canvas.height);
  width*=split;
 }
 span=baseSpan/zoom;
 const mt=minTiltFor(baseCenter[2]+pan[2],baseSpan);
 if(tilt<mt)tilt=mt;
 let eye=[Math.sin(yaw)*Math.cos(tilt),-Math.cos(yaw)*Math.cos(tilt),Math.sin(tilt)];
 R=[Math.cos(yaw),Math.sin(yaw),0];U=cross(eye,R);
 let center=add(pan,baseCenter);
 const camDist=Math.max(.22,span*.5/TAN_HALF);
 activePersp=usePersp;activeCamDist=camDist;
 let ppm=height/span;
 project=p=>{
  const d=sub(p,center);
  if(usePersp){
   const zf=camDist-dot(d,eye);
   if(zf<=.08)return null;
   const sx=dot(d,R)/(zf*TAN_HALF*(width/height));
   const sy=dot(d,U)/(zf*TAN_HALF);
   return [width*(.5+.5*sx),height*(.5-.5*sy)];
  }
  return [width/2+dot(d,R)*ppm,height/2-dot(d,U)*ppm];
 };
 for(let [k,v] of Object.entries({right:R,up:U,eye,center}))u3(k,v);
 gl.uniform2f(loc('scale'),2*ppm/width,2/span);
 setProjUniforms(usePersp,camDist);
 gl.clear(gl.DEPTH_BUFFER_BIT|gl.STENCIL_BUFFER_BIT);
 drawBackdrop(false);
 gl.uniform1i(loc('pass'),2);render('ground');
 function releaseTrain(){
  render('FINGER',[-.044,0,.942],add(W,turn([-.044,0,.072],b)),b+row[29]*D);
  let crank=add(W,turn([.046,0,.002],b));
  render('DRIVER',[.046,0,.872],crank,c);
  render('ROD',[.060,0,.886],add(crank,turn([.014,0,.014],c)),b)
 }
 function model(){
  render('pitch');wicket();
  if(dz>.01)render('stand');
  render('FIX',zero,lift,0);
  render('PINION',mot0,mot,3*a);
  render('ARM',shoulder0,sh,a);render(String(radius),shoulder0,sh,a);render('B'+radius,shoulder0,sh,a);
  render('WSERVO',wSrv0,wsP,a+2*row[9]*D);
  render('FORK',w0,W,b);releaseTrain();render('WRIST',w0,W,b);render('GATE',pin0,H,c);render('BALL',[0,0,.96],ball,row[11])
 }
 gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);gl.enable(gl.STENCIL_TEST);gl.stencilFunc(gl.EQUAL,0,255);gl.stencilOp(gl.KEEP,gl.KEEP,gl.INCR);
 gl.uniform1i(loc('pass'),1);model();gl.disable(gl.STENCIL_TEST);gl.disable(gl.BLEND);gl.uniform1i(loc('pass'),0);model();
 overlay(row,ball);
 syncCamUI();
 $('detail').hidden=!mech;$('hint').hidden=mech;
 if(view==='pitch'&&width>650){
  const ww=Math.round(canvas.width*.225),hh=Math.round(canvas.height*.265);
  gl.enable(gl.SCISSOR_TEST);gl.scissor(canvas.width-ww,canvas.height-hh,ww,hh);gl.viewport(canvas.width-ww,canvas.height-hh,ww,hh);
  gl.clear(gl.DEPTH_BUFFER_BIT);
  setProjUniforms(false,1);
  drawBackdrop(true);
  const near=strike&&clock>strike[0]-.055,flying=exit&&clock>=exit[0],size=near?1.65:flying?.48:.28;
  u3('right',[1,0,0]);u3('up',[0,.16,.987]);u3('eye',[0,-.987,.16]);u3('center',flying?ball:add(W,turn([0,0,.068],b)));
  if(near){u3('right',[.70,-.714,0]);u3('up',[.214,.21,.954]);u3('eye',[-.681,-.668,.30]);u3('center',[19.48,0,.45])}
  gl.uniform2f(loc('scale'),2*hh/ww/size,2/size);
  gl.uniform1i(loc('pass'),2);render('ground');gl.uniform1i(loc('pass'),0);model();gl.disable(gl.SCISSOR_TEST);
 }
 if(mech){
  const X=Math.round(canvas.width*split), ww=canvas.width-X,hh=canvas.height;
  gl.enable(gl.SCISSOR_TEST);gl.scissor(X,0,ww,hh);gl.viewport(X,0,ww,hh);
  gl.clear(gl.DEPTH_BUFFER_BIT);
  const size=Math.max(.24,.26*hh/ww)/mechZoom;
  const mr=turn([Math.cos(mechYaw),Math.sin(mechYaw),0],a);
  const me=turn([Math.sin(mechYaw)*Math.cos(mechTilt),-Math.cos(mechYaw)*Math.cos(mechTilt),Math.sin(mechTilt)],a);
  const mu=cross(me,mr);
  const mDist=Math.max(.18,size*.5/TAN_HALF);
  u3('right',mr);u3('up',mu);u3('eye',me);u3('center',add(W,turn([.014,0,.060],a)));
  gl.uniform2f(loc('scale'),2*hh/ww/size,2/size);
  setProjUniforms(usePersp,mDist);
  drawBackdrop(true);
  gl.uniform1i(loc('pass'),0);
  render(String(radius),shoulder0,sh,a);render('B'+radius,shoulder0,sh,a);releaseTrain();render('WRIST',w0,W,b);render('GATE',pin0,H,c);render('BALL',[0,0,.96],ball,row[11]);
  gl.disable(gl.SCISSOR_TEST);
  $('detail').style.left=(split*100)+'%';
  $('action').textContent=exit&&clock>=exit[0]?'Ball clear':row[6]>94.9?'Gate open · ball on fingers':row[6]>0?'Thumb rotating':'Closed grip';
  $('angles').textContent='Wrist '+num(row[9],1)+'°   ·   Thumb '+num(row[6],1)+'° · Fingers '+num(row[29],1)+'°';
  $('overlay').style.clipPath='inset(0 '+((1-split)*100)+'% 0 0)';
  let sp=project(sh),r=activePersp?height/(2*mDist*TAN_HALF)*.095:height/span*.095;
  if(sp){
   let [sx,sy]=sp,pr=height/span*.095;
   let pts=Array.from({length:41},(_,i)=>{let t=(-65+(65+row[5])*i/40)*D;return [sx+pr*Math.sin(t),sy-pr*Math.cos(t)].join(',')}).join(' ');
   $('overlay').insertAdjacentHTML('beforeend','<circle cx="'+sx+'" cy="'+sy+'" r="'+pr+'" fill="none" stroke="white" stroke-dasharray="2 4"/><polyline points="'+pts+'" stroke="#ffbc57" stroke-width="4" fill="none"/>');
  }
 }else $('overlay').style.clipPath='none';
}
let radius,wrist,omega,delay,idx,rows,exit,clock=0,playing=false,saved=null,dirty=true;
let noMagnusPts=[],vacuumPts=[],aeroSummary='';
const opts=[['Arm radius',[380,410,440],1,x=>x+' mm'],['Wrist motion',[-10,0,10,99],3,x=>x===99?'Flick −10° → +10°':x+'° fixed'],['Peak angular speed',[7,9,11,13],1,x=>x+' rad/s'],['Thumb timing',[-60,0,60,120,999],1,x=>x===999?'Hold closed':x===0?'Nominal':(x>0?'+':'')+x+' ms']];
$('settings').innerHTML=opts.map(([label,a,i],k)=>`<div class="field"><div class="between"><label for="s${k}">${label}</label><output id="v${k}"></output></div><input id="s${k}" type="range" min="0" max="${a.length-1}" value="${i}"></div>`).join('');
const speed=p=>Math.hypot(p[3],p[4]),num=(x,d=2)=>x.toFixed(d), pair=(k,v)=>`<div class="between"><span>${k}</span><b>${v}</b></div>`;
const force=p=>.16*Math.hypot(p[7],p[8]),rpm=p=>p[10]*30/Math.PI;
function motorMeter(tMot){
 const cls=tMot<=12?'ok':tMot<=20?'warn':'over';
 const pct=Math.min(100,tMot/12*100);
 const txt=tMot<=12?'NEMA 34 direct-drive feasible ('+num(tMot,1)+' / 12 N·m rated)':tMot<=20?'NEMA 34 short-pulse zone ('+num(tMot,1)+' / 20 N·m peak)':'Exceeds benchtop NEMA 34 ('+num(tMot,0)+' vs. 12 N·m) — needs flywheel / spring assist';
 return '<div class="meter '+cls+'"><div class="meter-bar"><div class="meter-fill" style="width:'+pct.toFixed(0)+'%"></div></div>'+txt+'</div>';
}
const columns='time_s x_mm z_mm vx_m_s vz_m_s shoulder_deg thumb_deg ax_m_s2 az_m_s2 wrist_deg spin_rad_s spin_rad shoulder_rad_s shoulder_rad_s2 wrist_rad_s wrist_rad_s2 thumb_rad_s thumb_rad_s2 shoulder_Nm wrist_Nm thumb_Nm grip_x_N grip_z_N pitch_x_N pitch_z_N drive_W wrist_pivot_m_s thumb_pivot_m_s thumb_face_m_s finger_deg'.split(' ');
const extra=[
 ['Shoulder torque','N·m',p=>p[18]],['Wrist torque','N·m',p=>p[19]],['Thumb torque','N·m',p=>p[20]],
 ['Ball speed','m/s',speed],['Horizontal velocity','m/s',p=>p[3]],['Vertical velocity','m/s',p=>p[4]],
 ['Spin','rpm',rpm],['Ball height','m',p=>p[2]/1000],['Acceleration','m/s²',p=>Math.hypot(p[7],p[8])],
 ['Net force','N',force],['Grip force','N',p=>Math.hypot(p[21],p[22])],['Pitch force','N',p=>Math.hypot(p[23],p[24])],
 ['Total drive power','W',p=>p[25]],['Ball kinetic energy','J',p=>.08*(speed(p)**2+.4*(.036*p[10])**2)],
 ['Orbital momentum','kg·m²/s',p=>.16*((p[2]/1000-.55-mountDz)*p[3]-p[1]/1000*p[4])],
 ...['Shoulder','Wrist','Thumb'].flatMap((name,i)=>[[name+' angle','°',p=>p[[5,9,6][i]]],[name+' rate','rad/s',p=>p[12+2*i]],[name+' acceleration','rad/s²',p=>p[13+2*i]],[name+' power','W',p=>p[18+i]*p[12+2*i]]]),
 ['NEMA 34 speed','rpm',p=>3*p[12]*30/Math.PI],['Finger rotation','°',p=>p[29]],['Ideal motor torque','N·m',p=>p[18]/3]];
$('metric').innerHTML=extra.map(([name,u],i)=>`<option value="${i}">${name} (${u})</option>`).join('');
$('metric').onchange=()=>{chart();dirty=true};
function unpack(str){
 const raw=Uint8Array.from(atob(str),c=>c.charCodeAt(0)),a=new Float32Array(raw.buffer);
 return Array.from({length:a.length/30},(_,i)=>Array.from(a.subarray(i*30,(i+1)*30)))
}
let impact,bounce,marks;
let strike=null,fall=[];
function collide(){
 strike=rows.at(-1);
 const m=.16,R=.036,L=.711,I=1.05*L*L/3,h=strike[2]/1000;
 const impulse=1.45*strike[3]/(1/m+h*h/I);
 let vx=strike[3]-impulse/m,spin=strike[10],angle=strike[11];
 const slip=strike[4]-R*spin,fr=Math.max(-.24*impulse,Math.min(.24*impulse,-m*slip/3.5));
 let vz=strike[4]+fr/m;spin-=fr/(.4*m*R);
 let x=19.146,z=h,a=0,w=impulse*h/I,dt=.001;
 let caps=[-1,1].map(s=>[19.20,s*.0475,.722,w*L*(.19+.012*s),s*.40,(.07+.009*s)*w,s*13+1.6,0]);
 fall=[[0,...caps.flatMap(b=>[...b.slice(0,3),0])]];
 for(let i=1;i<=1200;i++){
  w+=dt*(1.5*9.81/L*Math.sin(a)-1.6*w);a+=w*dt;
  if(a>Math.PI/2){a=Math.PI/2;w=w>1?-.105*w:0}
  for(let b of caps){
   b[5]-=9.81*dt;b[7]+=b[6]*dt;
   for(let j=0;j<3;j++)b[j]+=dt*b[j+3];
   let floor=.011+.0475*Math.abs(Math.sin(b[7]));
   if(b[2]<floor){b[2]=floor;b[5]=Math.max(0,-b[5]*.26);b[3]*=.67;b[4]*=.67;b[6]*=.45;
    if(b[5]<.3){b[7]+=(Math.round(b[7]/Math.PI)*Math.PI-b[7])*.09;b[2]=.011+.0475*Math.abs(Math.sin(b[7]))}}
  }
  vz-=9.81*dt;x+=vx*dt;z+=vz*dt;angle+=spin*dt;
  if(z<R){z=R;vz=vz<-.18?-.49*vz:0;let dv=Math.max(-.32*9.81*dt-.32*vz,Math.min(.32*9.81*dt+.32*vz,-(vx-spin*R)/3.5));vx+=dv;spin-=dv/(.4*R)}
  if(i%4===0){
   let p=strike.slice();p[0]+=dt*i;p[1]=1000*x;p[2]=1000*z;p[3]=vx;p[4]=vz;p[10]=spin;p[11]=angle;
   p[21]=p[22]=0;rows.push(p);
   fall.push([a,...caps.flatMap(b=>[...b.slice(0,3),b[7]])])
  }
 }
 let k=rows.indexOf(strike);
 for(let i=k-1;i<rows.length;i++){
  let p=rows[i],b=rows[Math.min(rows.length-1,i+1)],c=rows[Math.max(0,i-2)];
  p[7]=(b[3]-c[3])/(b[0]-c[0]);p[8]=(b[4]-c[4])/(b[0]-c[0]);
  p[23]=i<=k+2?0:.16*p[7];p[24]=i<=k+2?0:.16*(p[8]+9.81)
 }
}
function wicket(){
 let t=strike?Math.max(0,Math.min(300,(clock-strike[0])*250)):0,k=Math.floor(t);
 const pose=strike?fall[k].map((v,i)=>v+(fall[Math.min(k+1,300)][i]-v)*(t-k)):[0,19.20,-.0475,.722,0,19.20,.0475,.722,0];
 render('sticks',[19.20,0,0],[19.20,0,.018*Math.sin(pose[0])],pose[0]);
 for(let j of [1,5]){
  gl.uniform1f(loc('roll'),pose[j+3]);render('cap',zero,pose.slice(j,j+3));}
 gl.uniform1f(loc('roll'),0)
}
// Manual delivery controls tuned for V9 Pitch Stand (1.45 m shoulder -> 1.86 m release) with live Benchtop (0.55 m) toggle
const sliders=[
 ['Release speed','km/h',65,145,1,100],['Elevation','°',-8,10,.1,-2.6],['Spin','rpm',-1500,1500,10,-590],['Pitch restitution','',.2,.85,.01,.56],['Pitch friction','',0,.65,.01,.32]];
let manual=false,verdict='',wallTime=0;
$('controls').innerHTML=sliders.map(([label,unit,min,max,step,value],i)=>'<div class="dial"><label for="m'+i+'">'+label+' '+unit+'</label><input type="number" aria-label="'+label+' value" id="n'+i+'" min="'+min+'" max="'+max+'" step="'+step+'" value="'+value+'"><input type="range" id="m'+i+'" min="'+min+'" max="'+max+'" step="'+step+'" value="'+value+'"></div>').join('');
// Exact V9 Fusion B-Rep planar inertias [m, rx, rz, I_cm] for [ARM, WRIST, GATE, FINGER, DRIVER, ROD, PINION, WSERVO]
const inertias=[[2.18747931405223,0.0020098426469865064,0.0646310277007301,0.02258147565613824],[0.7179555179050006,0.0031542573172635103,0.03853374126858819,0.0013030690171745487],[0.12548195262397263,0.0017703655339996588,0.02989125802200965,8.424795993638993e-05],[0.0791605877794694,0.0056091773887581835,0.021372141774943315,5.530134676165519e-05],[0.017339453618982512,0.004767525257031942,0.004767525257032048,1.5477238543403532e-06],[0.017818346760131467,7.105427357601002e-18,0.025,5.605697157377507e-06],[0.09679844980829014,-2.842170943040401e-17,5.684341886080802e-17,7.629967332301599e-06],[0.007271355722939717,0.0,0.0,8.669572111033239e-08]];
// Planar inverse dynamics for V9 410 mm arm at shoulder height (0.55 + dz). SI units.
let releaseTime, driveTime, flickTime, effort;
function coupledArm([km,deg,rev],dz=mountDz){
 const target=-deg*D, spin=rev*Math.PI/30, span=(10+rev/375)*D;
 const before=65*D+target,after=60*D-target;
 const ratio=2.4*span/before;
 omega=(km/3.6)/(.41+.09*ratio);
 driveTime=2*before/omega;
 releaseTime=.42+driveTime;
 const follow=2*after/omega,fw=driveTime/2.4;
 flickTime=releaseTime-fw;
 const gateTime=fw*1.24;
 function ramp(t,start,dur){
  let u=Math.min(1,Math.max(0,(t-start)/dur)),c=Math.PI*u;
  return [(1-Math.cos(c))/2,Math.PI*Math.sin(c)/(2*dur)]
 }
 function smooth(t,start,dur,size){
  let u=Math.min(1,Math.max(0,(t-start)/dur));
  return [size*u**3*(10-15*u+6*u*u),30*size*u*u*(1-u)**2/dur,60*size*u*(1-u)*(1-2*u)/(dur*dur)]
 }
 function arc(t,lo,hi,peak,at){
  let s=t-releaseTime,d=s<0?lo:hi,u=Math.min(1,Math.abs(s)/d),c=Math.PI*u;
  return [at+Math.sign(s)*peak*d*(u+Math.sin(c)/Math.PI)/2,peak*(1+Math.cos(c))/2,-Math.sign(s)*peak*Math.sin(c)*Math.PI/(2*d)]
 }
 const plus=(a,b)=>a.map((v,i)=>v+b[i]);
 const base=[0,.55+dz,0,0,0,0],normV=p=>Math.hypot(p[2],p[3]);
 function point(p,[q,w,a],x,z){
  let u=x*Math.cos(q)+z*Math.sin(q),v=z*Math.cos(q)-x*Math.sin(q);
  return [p[0]+u,p[1]+v,p[2]+w*v,p[3]-w*u,p[4]+a*v-w*w*u,p[5]-a*u-w*w*v]
 }
 function sample(t){
  let A=plus(arc(t,driveTime,follow,omega,target),smooth(t,.06,.32,-35*D));A[0]+=35*D;
  const W=arc(t,fw,fw,ratio*omega,0),G=smooth(t,releaseTime-gateTime,gateTime,95*D);
  const F=plus(smooth(t,releaseTime-gateTime,gateTime,-11*D),smooth(t,releaseTime+.03,.105,11*D));
  const B=plus(A,W),C=plus(B,G),H=plus(B,F);
  const wrist=point(base,A,0,.32),thumb=point(wrist,B,.046,.052),finger=point(wrist,B,-.044,.072);
  const driver=point(wrist,B,.046,.002),rodPin=point(driver,C,.014,.014),wSrv=point(base,A,.046,.058);
  const ball=point(wrist,B,0,.09),face=point(thumb,C,-.012,.048);
  let torque=[0,0,0],fp=0,energy=0;
  function load(p,q,n){
   let [m,x,z,I]=inertias[n],cm=point(p,q,x,z);
   let X=m*cm[4],Z=m*(cm[5]+9.81),T=I*q[2];
   energy+=.5*m*normV(cm)**2+.5*I*q[1]**2+m*9.81*cm[1];
   let mom=o=>T+(cm[1]-o[1])*X-(cm[0]-o[0])*Z;
   if(n===6){torque[0]+=3*mom(p);return}
   if(n===7){torque[0]+=mom(base);torque[1]+=2*T;return}
   torque[0]+=mom(base);
   if(n>0&&n<6)torque[1]+=mom(wrist);
   if(n===3)fp=mom(p)*F[1];
   if(n===2||n===4)torque[2]+=mom(p);
   if(n===5)torque[2]+=(rodPin[1]-driver[1])*X-(rodPin[0]-driver[0])*Z
  }
  load(base,A,0);load(wrist,B,1);load(thumb,C,2);load(finger,H,3);
  load(driver,C,4);load(rodPin,B,5);load([-.175,.29+dz,0,0,0,0],A.map(v=>3*v),6);
  load(wSrv,plus(A,W.map(v=>2*v)),7);
  let [frac,rate]=ramp(t,flickTime,fw),u=Math.min(1,Math.max(0,(t-flickTime)/fw));
  let rot=spin*fw*(u-Math.sin(Math.PI*u)/Math.PI)/2;
  let X=0,Z=0,spinPower=0;
  if(t<=releaseTime){
   X=.16*ball[4];Z=.16*(ball[5]+9.81);
   let M=.4*.16*.036**2*spin*rate;
   for(let [j,o] of [base,wrist].entries())torque[j]+=(ball[1]-o[1])*X-(ball[0]-o[0])*Z+M;
   spinPower=M*(spin*frac-B[1]);
   energy+=.16*(.5*normV(ball)**2+9.81*ball[1])+.5*.4*.16*.036**2*(spin*frac)**2
  }
  let power=torque[0]*A[1]+torque[1]*W[1]+torque[2]*G[1]+fp+spinPower;
  return [t,ball[0]*1000,ball[1]*1000,ball[2],ball[3],A[0]/D,G[0]/D,ball[4],ball[5],W[0]/D,spin*frac,rot,A[1],A[2],W[1],W[2],G[1],G[2],...torque,X,Z,0,0,power,normV(wrist),normV(thumb),normV(face),F[0]/D,energy]
 }
 rows=[];
 let N=Math.ceil(releaseTime/.001);
 for(let i=0;i<=N;i++)rows.push(sample(i===N?releaseTime:i*releaseTime/N));
 idx=N;exit=rows[N];
 for(let i=1;i<=185;i++)rows.push(sample(releaseTime+i*.001));
 effort=Math.max(...rows.map(p=>Math.abs(p[18])));
 rows.forEach(p=>p.pop());
 return sample
}
function traceAero(st,e,mu,cd,cl){
 let x=st[1]/1000,z=st[2]/1000,vx=st[3],vz=st[4],w=st[10],bx=null;
 const R=.036,K=.5*1.2*Math.PI*R*R/.16,pts=[[x,0,z]];
 for(let i=1;i<=6000;i++){
  let dt=Math.min(.001,(19.146-x)/Math.max(.05,vx)),spd=Math.hypot(vx,vz);
  let ax=K*(-cd*spd*vx+cl*R*w*vz),az=-9.81+K*(-cd*spd*vz-cl*R*w*vx);
  let end=dt<.001||x+vx*dt>=19.146;
  x+=vx*dt;z+=vz*dt+.5*dt*dt*az;vx+=ax*dt;vz+=az*dt;
  if(z<=R&&vz<0){
   z=R;if(bx===null)bx=x;
   let normal=-(1+e)*vz,dv=Math.max(-mu*normal,Math.min(mu*normal,-(vx-R*w)/3.5));
   vx+=dv;w-=dv/(.4*R);vz=vz<-.18?-e*vz:0;
  }
  if(i%6===0||end)pts.push([x,0,z]);
  if(end)break;
 }
 return {pts,bx,zEnd:z,vEnd:Math.hypot(vx,vz)};
}
function computeAeroRefs(st,e,mu,realImp,realEnd){
 const nm=traceAero(st,e,mu,.45,0), vac=traceAero(st,e,mu,0,0);
 noMagnusPts=nm.pts;vacuumPts=vac.pts;
 const vVacEnd=vac.vEnd*3.6;
 const vRealEnd=Math.hypot(realEnd[3],realEnd[4])*3.6;
 const dragLoss=Math.max(0,vVacEnd-vRealEnd);
 const magDz=(realEnd[2]/1000-nm.zEnd)*100;
 const magDx=(realImp&&nm.bx!==null)?(realImp[1]/1000-nm.bx):null;
 const sign=v=>v>=0?'+':'−';
 const spinRpm=st[10]*30/Math.PI;
 aeroSummary='<b>Aerodynamics (Air compare)</b><br>'
  +'Air drag loss: <b>−'+num(dragLoss,1)+' km/h</b> ('+num(vRealEnd,1)+' vs '+num(vVacEnd,1)+' km/h vac)<br>'
  +'Magnus ('+num(spinRpm,0)+' rpm): '+(magDx!==null?'<b>'+sign(magDx)+num(Math.abs(magDx),2)+' m</b> carry · ':'')
  +'<b>'+sign(magDz)+num(Math.abs(magDz),1)+' cm</b> at stumps';
}
function simulateFlight(values,dz=mountDz){
 coupledArm(values,dz);
 const [km,deg,rev,e,mu]=values,ref=rows;
 rows=ref.slice(0,idx);exit=ref[idx].slice();rows.push(exit);impact=null;
 let x=exit[1]/1000,z=exit[2]/1000,vx=exit[3],vz=exit[4],w=exit[10],theta=exit[11],t=exit[0],j=idx;
 const R=.036,K=.5*1.2*Math.PI*R*R/.16;
 for(let i=1;i<=6000;i++){
  let dt=Math.min(.001,(19.146-x)/vx),spd=Math.hypot(vx,vz);
  let ax=K*(-.45*spd*vx+.6*R*w*vz),az=-9.81+K*(-.45*spd*vz-.6*R*w*vx);
  let end=dt<.001||x+vx*dt>=19.146;
  x+=vx*dt;z+=vz*dt+.5*dt*dt*az;vx+=ax*dt;vz+=az*dt;theta+=w*dt;t+=dt;
  let hit=z<=R&&vz<0;
  if(hit){
   z=R;let normal=-(1+e)*vz,dv=Math.max(-mu*normal,Math.min(mu*normal,-(vx-R*w)/3.5));
   vx+=dv;w-=dv/(.4*R);vz=vz<-.18?-e*vz:0;
  }
  if(i<=185||i%4===0||(hit&&!impact)||end){
   while(j<ref.length-1&&ref[j+1][0]<=t)j++;
   let p=ref[j].slice();p[0]=t;p[1]=x*1000;p[2]=z*1000;p[3]=vx;p[4]=vz;p[10]=w;p[11]=theta;
   rows.push(p);if(hit&&!impact)impact=p;
  }
  if(end)break;
 }
 for(let i=idx;i<rows.length;i++){
  let p=rows[i],a=rows[Math.max(idx,i-1)],b=rows[Math.min(rows.length-1,i+2)];
  p[7]=(b[3]-a[3])/(b[0]-a[0]);p[8]=(b[4]-a[4])/(b[0]-a[0]);p[21]=p[22]=p[23]=p[24]=0;
  if(p[2]<80){p[23]=.16*p[7];p[24]=.16*(p[8]+9.81)}
 }
 wallTime=t;
 computeAeroRefs(exit,e,mu,impact,rows.at(-1));
 const reached=x>=19.145,hit=reached&&z<=.747;
 verdict=(hit?'Wicket hit':reached?'Over the wicket':'Short of wicket')+' · '+(impact?'Bounce at '+num(impact[1]/1000+.92)+' m':'No bounce')+' · '+num(z*100,1)+' cm high';
 if(hit)collide();
}
function tune(){
 if(view==='wicket')preset('pitch');change();play(false);clock=exit[0]-.42*driveTime;dirty=true
}
sliders.forEach((s,i)=>{
 let r=$('m'+i),n=$('n'+i);
 r.oninput=()=>{n.value=r.value;tune()};
 n.onchange=()=>{r.value=n.value===''?s[5]:n.value;n.value=r.value;tune()}
});
document.querySelectorAll('#mountSeg button').forEach(btn=>{
 btn.onclick=()=>{
  manualDz=+btn.dataset.dz;
  document.querySelectorAll('#mountSeg button').forEach(b=>b.classList.toggle('on',b===btn));
  // Auto-select matching clean good-length default angle when toggling mount height if at other mount's default
  let el=+$('m1').value;
  if(manualDz>.5&&Math.abs(el-1.5)<.05){$('m1').value=$('n1').value=-2.6}
  else if(manualDz<.1&&Math.abs(el+2.6)<.05){$('m1').value=$('n1').value=1.5}
  tune();
 };
});
$('bowl').onclick=()=>{preset('mechanism');clock=0;play(true)};

function change(){
 [radius,wrist,omega,delay]=opts.map(([,a,,fmt],k)=>{let v=a[$('s'+k).value];$('v'+k).textContent=fmt(v);return v});
 manual=$('mode').value==='100';$('manual').hidden=!manual;const fast=manual?58:+$('mode').value;
 $('settings').hidden=!!fast;
 mountDz=manual?manualDz:(fast?.90:0);
 if(fast){radius=410;wrist=99;omega=fast;delay=-15}
 $('warning').textContent=fast?'High-speed preset · '+fast+' rad/s on 1.45 m Pitch Stand (3:1 belt drive).':'Benchtop lab mode · 240 forward-contact NumPy runs at Z = 0.55 m.';
 const trial=fast?runs[fast]:runs[[radius,wrist,omega,delay].join(',')];idx=trial[0];bounce=trial[1];rows=unpack(trial[2]);exit=rows[idx];impact=rows[bounce];strike=null;fall=[];
 noMagnusPts=[];vacuumPts=[];aeroSummary='';
 if(manual){
  simulateFlight(sliders.map((s,i)=>+$('m'+i).value),mountDz);
  $('outcome').innerHTML=verdict+'<br>Release '+num(exit[0],3)+' s · '+num(omega,1)+' rad/s · Z = '+num(exit[2]/1000,2)+' m<br>Peak shoulder '+num(effort,0)+' N·m (motor '+num(effort/3,0)+' N·m)'+motorMeter(effort/3);
  $('aero').innerHTML=aeroSummary;$('aeroPreset').hidden=true;
  $('warning').textContent='Required loads for ideal motion on V9 CAD ('+(mountDz>.5?'1.45 m Pitch Stand':'0.55 m Benchtop')+').';
 }else if(fast){
  computeAeroRefs(exit,.56,.32,impact,rows.at(-1));
  const peakFast=Math.max(...rows.map(p=>Math.abs(p[18])));
  $('aeroPreset').hidden=false;$('aeroPreset').innerHTML=aeroSummary+motorMeter(peakFast/3);
  collide();
 }else{
  $('aeroPreset').hidden=true;
 }
 $('closeup').disabled=!strike;
 const open=rows.find(p=>p[6]>.1)?.[0];
 lessons=[
  [0,'Ready','The V9 frame sits cleanly behind the popping crease. The TPU-lined thumb holds the ball against the fingers.'],
  [.06,'Backswing','The CNC I-beam arm rotates back around the straddle-mounted 6204 bearings.'],
  [.42,'Forward swing','The NEMA 34 motor drives the 3:1 HTD-5M belt while the wrist servo drives the 2:1 wrist belt. Select Drive to watch the pulley markers.'],
  [open,'Thumb opens','The MG996R servo and billet 4-bar pushrod swing the orange thumb open. Select Split view for the grip close-up.'],
  [exit?.[0],'Release','The ball clears the TPU pads with its release velocity and spin while the arm follows through.'],
  [impact?.[0],'Bounce','The pitch pushes the ball upward. Turf friction couples horizontal speed and spin.']];
 $('steps').replaceChildren(...lessons.map(([t,n],i)=>{let el=document.createElement('button');el.disabled=t==null;el.innerHTML='<span>'+(i+1)+' · '+n+'</span><small>'+(t==null?'—':num(t,3)+' s')+'</small>';el.onclick=()=>{preset(fast?'pitch':i===3?'mechanism':'guide');jump(i===3&&exit?(t+exit[0])/2:t)};return el}));
 $('seek').max=rows.at(-1)[0];
 const T=1.5*125*D/omega;
 marks={wind:.38,drive:manual?releaseTime:.42+T/2,flick:manual?releaseTime:wrist===99?.45+T*.30/.65:null,leave:exit?.[0],hit:impact?.[0],rise:impact&&!fast?impact[0]+impact[4]/9.81:null};
 for(const [id,t] of Object.entries(marks)){$(id).disabled=t==null;$(id).onclick=()=>jump(t)}
 const peak=Math.max(...rows.map(p=>Math.abs(p[18])));
 $('results').innerHTML='<h3>Predicted delivery</h3>'+pair('Peak |shoulder torque|',num(peak,1)+' N·m')+pair('Peak |motor torque|',num(peak/3,1)+' N·m')+(exit?pair('Release',num(exit[0],3)+' s')+pair('Exit speed',num(speed(exit))+' m/s')+pair('Launch angle',num(Math.atan2(exit[4],exit[3])/D,1)+'°')+pair('Exit spin',num(rpm(exit),1)+' rpm')+pair('Bounce from near wicket',impact?num(.92+impact[1]/1000)+' m':'None')+(fast?pair('Stump contact height',strike?num(strike[2]/1000)+' m':'Miss'):pair('Rebound height',num(impact[4]**2/19.62+(impact[2]-36)/1000)+' m')):'Ball held through the full swing.')+motorMeter(peak/3);
 $('status').textContent=saved?'Pinned: '+saved.label+' · '+(saved.x===null?'held':num(saved.x)+' m to bounce'):'Click a graph to inspect any instant. Torques use exact V9 Fusion CAD inertias.';
 chart();clock=0;dirty=true;
}
function jump(t){if(exit&&t>exit[0]+.16&&view==='mechanism')preset('orbit');play(false);clock=Math.min(t,rows.at(-1)[0]);dirty=true}
function chart(){
 const all=saved?[rows,saved.rows]:[rows],tmax=Math.max(...all.map(a=>a.at(-1)[0])),fn=extra[+$('metric').value][2],values=all.flat().map(fn);
 const high=Math.max(...values,0),low=Math.min(...values,0),pad=Math.max(.01,(high-low)*.06),vmax=high+pad,vmin=low-pad;
 let x=t=>37+235*t/tmax,y=v=>87-(v-vmin)*78/(vmax-vmin);
 let lines=[0,.5,1].map(f=>`<path d="M37 ${y(low+(high-low)*f)}h235" stroke="#dbe5e9"/><text x="0" y="${y(low+(high-low)*f)+3}">${num(low+(high-low)*f,high-low<2?2:1)}</text><text x="${x(tmax*f)-9}" y="105">${num(tmax*f,1)}s</text>`).join('');
 $('chart').innerHTML='<g font-size="10" fill="#59717e">'+lines+'</g>'+[exit,impact].filter(Boolean).map(r=>`<path d="M${x(r[0])} 5v85" stroke="#d27244" stroke-dasharray="3 3"/>`).join('')+all.map((a,k)=>`<polyline fill="none" stroke="${k?'#9666ce':'#007d7a'}" stroke-width="1.8" points="${a.map(p=>x(p[0])+','+y(fn(p))).join(' ')}"/>`).join('')+'<circle id="cursor" r="4" fill="#ec6226"/>';
 $('legend').innerHTML='<b style="color:#007d7a">━ Current</b>'+(saved?' &nbsp; <b style="color:#9666ce">━ Pinned</b>':'')+'<b id="reading" style="float:right"></b>';
 $('cursor').move=p=>{$('cursor').setAttribute('cx',x(p[0]));$('cursor').setAttribute('cy',y(fn(p)));$('reading').textContent=num(fn(p))+' '+extra[+$('metric').value][1]};
 $('chart').style.cursor='crosshair';$('chart').onclick=e=>{let box=$('chart').getBoundingClientRect();jump(Math.max(0,((e.clientX-box.left)/box.width*284-37)*tmax/235))};
}
function overlay(p,ball){
 let out='';
 const okPt=pt=>pt&&Number.isFinite(pt[0])&&Number.isFinite(pt[1])&&Math.abs(pt[0])<8000&&Math.abs(pt[1])<8000;
 function line(points,color,w,dash=''){
  let seg=[];
  function flush(){if(seg.length>1)out+=`<polyline points="${seg.join(' ')}" fill="none" stroke="${color}" stroke-linecap="round" stroke-width="${w}" stroke-dasharray="${dash}"/>`;seg=[];}
  for(const v of points){const pr=project(v);if(okPt(pr))seg.push(pr[0].toFixed(1)+','+pr[1].toFixed(1));else flush();}
  flush();
 }
 function track(a,col,dash){let pts=a.map(r=>[r[1]/1000,0,r[2]/1000]);line(pts,'#0e232d45',5,dash);line(pts,col,2.6,dash)}
 const showAero=['pitch','pitchSide','bowler','batter','bounce','guide'].includes(view)||focusTarget==='pitch';
 if(view!=='grip'&&view!=='drive'&&$('path').classList.contains('on')){
  // Aerodynamic comparison ghost trajectories (Vacuum & No-Magnus drag-only)
  if($('aeroBtn').classList.contains('on')&&noMagnusPts.length&&showAero){
   line(vacuumPts,'#ffffff99',1.8,'2 5');
   line(noMagnusPts,'#0e232d50',4,'7 5');
   line(noMagnusPts,'#c8a6ff',2.2,'7 5');
  }
  if(manual&&!playing&&clock<=exit[0]+.001&&showAero)track(rows.filter(r=>r[0]>=exit[0]&&r[0]<=wallTime),'#fff','5 6');
  if(saved)track(saved.rows,'#dab1ff','6 4');
  track(rows.filter(r=>r[0]<=clock),'#ffdfac','4 5');
  if(exit&&clock>=exit[0])track(rows.filter(r=>r[0]>=exit[0]&&r[0]<=Math.min(clock,impact?.[0]??Infinity,strike?.[0]??Infinity)),'#f33349','');
  if(impact&&clock>=impact[0])track(rows.filter(r=>r[0]>=impact[0]&&r[0]<=clock&&(!strike||r[0]<=strike[0])),'#56edff','');
  if(strike&&clock>strike[0])track(rows.filter(r=>r[0]>=strike[0]&&r[0]<=clock),'#ffbb42','');
 }
 if(view==='pitchSide'||(focusTarget==='pitch'&&view!=='pitch'&&view!=='bowler'&&view!=='batter')){
  const step=manual||strike?2:1;
  for(let i=step;i<=Math.floor(rows.at(-1)[1]/1000+.3);i+=step){let pr=project([i-.92,-.71,.005]);if(okPt(pr))out+=`<text x="${pr[0]}" y="${pr[1]+13}" text-anchor="middle" font-size="11.5" fill="#3a3220">${i} m</text>`}
 }
 function arrow(v,z,label,col,scale){
  let m=Math.hypot(v,z);if(m<.05)return;
  let pr=project(ball),ph=project(add(ball,[v,0,z]));if(!okPt(pr)||!okPt(ph))return;
  let [x,y]=pr,[u,h]=ph,theta=Math.atan2(h-y,u-x),len=Math.min(90,24+m*scale);
  let X=x+len*Math.cos(theta),Y=y+len*Math.sin(theta);
  out+=`<g transform="translate(${x} ${y}) rotate(${theta/D})"><path d="M0 0H${len}" stroke="#142838" stroke-width="4"/><path d="M0 0H${len}" stroke="${col}" stroke-width="2.6"/><path d="M${len+6} 0l-10 -5v10Z" fill="${col}"/></g><text x="${X+12*Math.cos(theta)}" y="${Y+14*Math.sin(theta)}" fill="${col}" stroke="#132b36" stroke-width="3" paint-order="stroke" font-size="14" font-weight="bold">${label}</text>`
 }
 if($('vec').classList.contains('on')){arrow(p[3],p[4],'v','#66faff',10);arrow(.16*p[7],.16*p[8],'F','#ffe058',19)}
 if(view==='guide'){
  function tag(pt,label,dx,dy){
   let pr=project(pt);if(!okPt(pr))return;
   let [x,y]=pr,w=label.length*7+22,X=Math.max(w/2+5,Math.min(width-w/2-5,x+dx)),Y=Math.max(23,Math.min(height-25,y+dy));
   out+='<path stroke="#152f40" stroke-width="1.6" d="M'+x+' '+y+' L'+X+' '+Y+'"/><circle cx="'+x+'" cy="'+y+'" r="4" fill="#ff7434" stroke="white"/><rect x="'+(X-w/2)+'" y="'+(Y-13)+'" width="'+w+'" height="26" rx="7" fill="#122f40"/><text text-anchor="middle" x="'+X+'" y="'+(Y+4)+'" fill="white" font-size="12">'+label+'</text>'
  }
  if(!exit||clock<exit[0]){tag([0,-.05,.55+mountDz],'Shoulder pivot',-105,45);tag(ball,p[6]>0?'Thumb opens':'Ball in grip',100,-35)}
  else{let pr=project(ball);if(okPt(pr))out+='<circle cx="'+pr[0]+'" cy="'+pr[1]+'" r="13" stroke="white" stroke-width="2" fill="none"/>';tag(ball,clock<(impact?.[0]??Infinity)?'Free flight':'After impact',75,-57)}
 }
 function legendBar(yOff){
  if($('aeroBtn').classList.contains('on')&&noMagnusPts.length&&width>640){
   out+='<g transform="translate(16 '+yOff+')"><rect width="268" height="24" rx="6" fill="#112d3ed9"/><line x1="10" y1="12" x2="28" y2="12" stroke="#f33349" stroke-width="2.6"/><text x="33" y="16" fill="#fff" font-size="11">Real</text><line x1="68" y1="12" x2="88" y2="12" stroke="#c8a6ff" stroke-width="2.2" stroke-dasharray="5 3"/><text x="93" y="16" fill="#e5d7ff" font-size="11">No Magnus</text><line x1="164" y1="12" x2="184" y2="12" stroke="#ffffffcc" stroke-width="1.8" stroke-dasharray="2 4"/><text x="189" y="16" fill="#dce7ee" font-size="11">Vacuum</text></g>';
  }
 }
 if(['pitchSide','bowler','batter','bounce'].includes(view))legendBar(54);
 if(view==='pitch'){
  function label(x,y,str,bg='#112d3e'){
   let w=str.length*6.7+18;x=Math.max(w/2+3,Math.min(width-w/2-3,x));
   out+='<rect x="'+(x-w/2)+'" y="'+(y-12)+'" rx="6" width="'+w+'" height="24" fill="'+bg+'"/><text x="'+x+'" y="'+(y+4)+'" fill="white" font-size="12" text-anchor="middle">'+str+'</text>'
  }
  let pl=project([-.92,-1.85,0]),pr=project([19.20,-1.85,0]);
  if(okPt(pl)&&okPt(pr))out+='<path d="M'+pl[0]+' '+pl[1]+' L'+pr[0]+' '+pr[1]+'" stroke="white" stroke-width="1.5"/>';
  for(let m of [0,5,10,15,20.12]){let pm=project([m-.92,-1.85,0]);if(!okPt(pm))continue;out+='<circle cx="'+pm[0]+'" cy="'+pm[1]+'" r="3" fill="white"/>';if(width>610||m===0||m>20)label(pm[0],pm[1]+18,m+' m')}
  let pb=project(ball);
  if(okPt(pb))out+='<circle cx="'+pb[0]+'" cy="'+pb[1]+'" r="8" fill="#c22032" stroke="#fff" stroke-width="2"/>';
  if(impact&&clock>=impact[0]){let pi=project([impact[1]/1000,0,.036]);if(okPt(pi)){out+='<ellipse cx="'+pi[0]+'" cy="'+pi[1]+'" rx="11" ry="5" fill="none" stroke="#ffdb54" stroke-width="3"/>';label(pi[0],pi[1]-54,'Bounce · '+num(impact[1]/1000+.92)+' m','#8d421b')}}
  label(width/2,height-22,'20.12 m  ·  Wicket to wicket');
  legendBar(52);
  if(width>650){
   out+='<rect x="'+(width*.775+1)+'" y="1" width="'+(width*.225-2)+'" height="'+(height*.265-2)+'" fill="none" stroke="white" stroke-width="2"/>';
   label(width*.8875,height*.265+13,strike&&clock>strike[0]-.055?'Wicket camera':exit&&clock>=exit[0]?'Ball camera':'Grip camera');
  }
  if(width>800)label(width*.44,28,num(speed(p)*3.6,1)+' km/h  ·  '+(strike&&clock>=strike[0]?'After contact':num(Math.max(0,19.146-ball[0]),2)+' m to wicket'));
 }
 if(view==='bounce'&&impact){
  let pi=project([impact[1]/1000,0,.036]);
  if(okPt(pi)){out+='<ellipse cx="'+pi[0]+'" cy="'+pi[1]+'" rx="18" ry="8" fill="none" stroke="#ffdb54" stroke-width="2.5"/><text x="'+pi[0]+'" y="'+(pi[1]-22)+'" text-anchor="middle" font-size="12" font-weight="700" fill="#fff" stroke="#102938" stroke-width="3" paint-order="stroke">Bounce · '+num(impact[1]/1000+.92)+' m</text>'}
 }
 $('overlay').innerHTML=out;
}
function update(){
 clock=Math.max(0,Math.min(rows.at(-1)[0],clock));
 let k=Math.max(0,Math.min(rows.length-2,Math.floor(clock/.008)));
 while(k>0&&rows[k][0]>clock)k--;while(k<rows.length-2&&rows[k+1][0]<clock)k++;
 let p=rows[k],q=rows[k+1],f=(clock-p[0])/(q[0]-p[0]);p=p.map((v,i)=>v+f*(q[i]-v));
 $('loads').hidden=!manual;
 if(manual)$('loads').textContent='Shoulder  '+num(p[5],1)+'°   ·   '+num(p[12],1)+' rad/s   ·   '+num(p[18],0)+' N·m';
 scene(p);$('cursor').move(p);$('seek').value=clock;$('clock').textContent=num(clock,3)+' s';
 let phase=clock<.06?'Set':clock<.38?'Backswing':clock<.42?'Transition':!exit?'Held closed':clock>=rows.at(-1)[0]?'Second contact':clock>=(impact?.[0]??Infinity)?(clock-impact[0]<.016?'Bounce':'Rebound'):clock>=exit[0]?'Free flight':p[6]>94.999?'Thumb open':p[6]>0?'Thumb opening':'Forward swing';
 $('phase').textContent=phase+'   /   '+num(p[5],1)+'°';
 $('rpm').textContent=num(rpm(p),1)+' rpm';$('rotor').style.transform='rotate('+p[11]+'rad)';
 $('stats').innerHTML=[['Ball speed',speed(p),'m/s'],['Horizontal Vx',p[3],'m/s'],['Vertical Vz',p[4],'m/s'],['Net force',force(p),'N']].map(([l,v,u])=>`<div><small>${l}</small><b>${num(v)} <small>${u}</small></b></div>`).join('');
 $('joints').innerHTML=['Shoulder','Wrist','Thumb'].map((n,i)=>'<tr><td>'+n+'</td>'+[p[[5,9,6][i]],p[12+2*i],p[13+2*i],p[18+i],p[18+i]*p[12+2*i],p[26+i]].map((v,k)=>'<td>'+num(v,k===3?3:2)+'</td>').join('')+'</tr>').join('');
 let i=lessons.reduce((k,[t],j)=>t!=null&&clock>=t?j:k,0);
 $('lesson').textContent=lessons[i][1];$('explain').textContent=lessons[i][2];
 Array.from($('steps').children).forEach((el,j)=>el.classList.toggle('on',j===i));
 if(clock>=rows.at(-1)[0]){$('lesson').textContent=exit?'Second contact':'Ball retained';$('explain').textContent=exit?'The ball has touched down again. Replay the delivery or pick a step to inspect.':'The grip stayed closed throughout this run.'}
 if(manual&&!strike&&clock>=wallTime){phase='Miss';$('lesson').textContent=phase;$('explain').textContent=verdict}
 if(strike&&clock>=strike[0]){
  phase=clock-strike[0]<.045?'Middle stump hit':fall[Math.min(300,Math.floor((clock-strike[0])*250))][0]<1.54?'Stumps falling':'Wicket down';
  $('lesson').textContent=phase;$('explain').textContent='Impact at '+num(strike[2]/10,1)+' cm. The hinged wicket tips, both bails lift off and the ball '+(rows[rows.indexOf(strike)+1][3]<0?'rebounds toward the machine.':'continues forward at reduced speed.');
  Array.from($('steps').children).forEach(el=>el.classList.remove('on'))
 }
 if(view==='wicket'&&strike)$('phase').textContent=(clock<strike[0]?'Approach':phase)+' · '+num((clock-strike[0])*1000,0)+' ms';
 if(view==='wicket'&&!strike)$('phase').textContent='Far wicket · '+(exit?'Miss':'No delivery');
 if(view==='bowler')$('phase').textContent='Bowler POV · '+phase+(slow()?' · Slow motion':'');
 if(view==='batter')$('phase').textContent='Batter POV · '+phase+(slow()?' · Slow motion':'');
 if(view==='bounce')$('phase').textContent='Bounce cam · '+(impact?num(impact[1]/1000+.92)+' m':'No bounce');
 if(view==='pitch'||view==='pitchSide')$('phase').textContent=phase+(slow()?' · Slow motion':'');
 if(view==='guide'&&strike&&clock>=strike[0])$('phase').textContent=phase;else if(view==='guide')$('phase').textContent=clock>=rows.at(-1)[0]?'Finished':lessons[i][1]+(slow()?' · Slow motion':'');
 dirty=false
}
function play(b){wait=0;last=null;playing=b;$('play').textContent=b?'Ⅱ Pause':'▶ Play';if(b&&view==='mechanism'&&exit&&clock>=exit[0]+.169)preset('guide');if(b&&clock>=rows.at(-1)[0])clock=(view==='wicket'&&strike)?strike[0]-.065:0;dirty=true}
$('play').onclick=()=>play(!playing);$('back').onclick=()=>{clock=0;preset('pitch');play(true)};
$('seek').oninput=e=>{play(false);clock=+e.target.value;if(view==='mechanism'&&exit&&clock>exit[0]+.16)preset('hero');if(rows.at(-1)[0]-clock<.001)clock=rows.at(-1)[0]};
for(let k=0;k<4;k++)$('s'+k).oninput=()=>{change();play(true)};
$('pin').onclick=()=>{saved=saved?null:{rows,x:impact?impact[1]/1000:null,label:manual?$('m0').value+' km/h, '+$('m1').value+'°, '+$('m2').value+' rpm':radius+' mm, '+$('v1').textContent+', '+omega+' rad/s, '+$('v3').textContent};$('pin').textContent=saved?'Clear comparison':'＋ Compare with this run';change();play(true)};
function preset(v){
 if(!CAM_PRESETS[v])v='pitch';
 if(v==='mechanism'&&exit&&clock>exit[0]+.16)clock=0;
 if(v==='bounce'&&impact&&clock<impact[0]-.08)clock=Math.max(0,impact[0]-.02);
 const p=CAM_PRESETS[v];
 view=v;yaw=p.yaw;tilt=p.tilt;focusTarget=(p.target==='bowler'||p.target==='batter')?'pitch':p.target;
 usePersp=p.persp;pan=zero;zoom=1;
 if(v==='mechanism'){mechYaw=.20;mechTilt=.10;mechZoom=1}
 dirty=true;
 document.querySelectorAll('[data-view]').forEach(b=>b.classList.toggle('on',b.dataset.view===v));
 syncCamUI();
}
function stepPreset(dir){
 const i=CYCLE_VIEWS.indexOf(view);
 const next=CYCLE_VIEWS[((i<0?0:i)+dir+CYCLE_VIEWS.length)%CYCLE_VIEWS.length];
 preset(next);
}
document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>preset(b.dataset.view));
$('prevView').onclick=()=>stepPreset(-1);
$('nextView').onclick=()=>stepPreset(1);
$('projBtn').onclick=()=>{usePersp=!usePersp;dirty=true;syncCamUI()};
$('focusTarget').onchange=e=>{focusTarget=e.target.value;if(view==='bowler'||view==='batter')view='hero';pan=zero;zoom=1;dirty=true;syncCamUI()};
$('reset').onclick=()=>{opts.forEach((a,k)=>$('s'+k).value=a[2]);saved=null;$('metric').value='0';$('rate').value='.25';manualDz=.90;document.querySelectorAll('#mountSeg button').forEach(b=>b.classList.toggle('on',+b.dataset.dz===.9));for(let id of ['path','aeroBtn'])$(id).classList.add('on');$('vec').classList.remove('on');$('pin').textContent='＋ Compare with this run';$('mode').value='100';sliders.forEach((s,i)=>$('m'+i).value=$('n'+i).value=s[5]);preset('pitch');change();play(false)};
for(let id of ['vec','path','aeroBtn'])$(id).onclick=()=>{$(id).classList.toggle('on');dirty=true};
$('info').onclick=()=>{$('notes').showModal();play(false)};
$('csv').onclick=()=>{let blob=new Blob([[...columns,...extra.map(a=>a[0]+' ('+a[1]+')')].join(',')+'\n'+rows.map(p=>[...p,...extra.map(a=>a[2](p))].join(',')).join('\n')],{type:'text/csv'});let e=document.createElement('a');e.href=URL.createObjectURL(blob);e.download='V9_'+[radius,wrist,omega,delay].join('_')+'.csv';e.click();setTimeout(()=>URL.revokeObjectURL(e.href),1000)};
// Pointer controls: left-drag orbit (independent right-pane wrist orbit in Split view!), right-drag/Shift-drag pan, pinch zoom, dblclick re-center
const pointers=new Map();let dragRightPane=false,lastPinch=null,dragButton=0;
canvas.addEventListener('contextmenu',e=>e.preventDefault());
canvas.ondblclick=()=>{pan=zero;zoom=1;if(view==='mechanism'){mechYaw=.20;mechTilt=.10;mechZoom=1}dirty=true};
canvas.onpointerdown=e=>{
 e.preventDefault();
 canvas.setPointerCapture(e.pointerId);
 pointers.set(e.pointerId,[e.clientX,e.clientY]);
 const box=canvas.getBoundingClientRect();
 dragRightPane=view==='mechanism'&&((e.clientX-box.left)/box.width>activeSplit);
 dragButton=e.button;
 if(pointers.size===2){
  const pts=[...pointers.values()];lastPinch=Math.hypot(pts[0][0]-pts[1][0],pts[0][1]-pts[1][1]);
 }
};
canvas.onpointermove=e=>{
 if(!pointers.has(e.pointerId))return;
 pointers.set(e.pointerId,[e.clientX,e.clientY]);
 if(pointers.size===2){
  const pts=[...pointers.values()],d=Math.hypot(pts[0][0]-pts[1][0],pts[0][1]-pts[1][1]);
  if(lastPinch>0){
   const f=d/lastPinch;
   if(dragRightPane)mechZoom=Math.min(5,Math.max(.4,mechZoom*f));
   else zoom=Math.min(10,Math.max(.35,zoom*f));
   dirty=true;
  }
  lastPinch=d;return;
 }
 if(dragRightPane){
  mechYaw+=e.movementX*.010;mechTilt=Math.min(1.45,Math.max(-1.2,mechTilt+e.movementY*.010));
 }else if(e.shiftKey||dragButton===2){
  pan=add(pan,mul(sub(mul(U,e.movementY),mul(R,e.movementX)),span/height));
 }else{
  yaw+=e.movementX*.008;
  tilt=Math.min(1.545,Math.max(-.24,tilt+e.movementY*.008));
 }
 dirty=true;
};
const endPtr=e=>{pointers.delete(e.pointerId);if(pointers.size<2)lastPinch=null};
canvas.onpointerup=endPtr;canvas.onpointercancel=endPtr;
canvas.onwheel=e=>{
 e.preventDefault();
 const box=canvas.getBoundingClientRect();
 const inRight=view==='mechanism'&&((e.clientX-box.left)/box.width>activeSplit);
 const f=Math.exp(-.0012*e.deltaY);
 if(inRight)mechZoom=Math.min(5,Math.max(.4,mechZoom*f));
 else zoom=Math.min(10,Math.max(.35,zoom*f));
 dirty=true;
};
window.onresize=()=>dirty=true;
window.onkeydown=e=>{
 if($('notes').open||['INPUT','SELECT','TEXTAREA'].includes(e.target.tagName))return;
 if(e.code==='Space'&&e.target.tagName!=='BUTTON'){e.preventDefault();play(!playing);return}
 const step=e.shiftKey?.02:.08;
 if(e.key==='['){e.preventDefault();stepPreset(-1)}
 else if(e.key===']'){e.preventDefault();stepPreset(1)}
 else if(e.key==='p'||e.key==='P'){usePersp=!usePersp;dirty=true;syncCamUI()}
 else if(e.key==='r'||e.key==='R'){preset(view)}
 else if(e.key==='ArrowLeft'||e.key==='a'||e.key==='A'){e.preventDefault();yaw-=step;dirty=true}
 else if(e.key==='ArrowRight'||e.key==='d'||e.key==='D'){e.preventDefault();yaw+=step;dirty=true}
 else if(e.key==='ArrowUp'||e.key==='w'||e.key==='W'){e.preventDefault();tilt=Math.min(1.545,tilt+step);dirty=true}
 else if(e.key==='ArrowDown'||e.key==='s'||e.key==='S'){e.preventDefault();tilt=Math.max(-.24,tilt-step);dirty=true}
 else if(e.key==='+'||e.key==='='){zoom=Math.min(10,zoom*1.16);dirty=true}
 else if(e.key==='-'||e.key==='_'){zoom=Math.max(.35,zoom/1.16);dirty=true}
};
let last=null,wait=0;
let lessons=[];
$('more').onclick=()=>{$('more').textContent=document.body.classList.toggle('expert')?'Hide settings & graphs':'Show settings & graphs';dirty=true};
function slow(){return (strike&&clock>strike[0]-.06&&clock<strike[0]+.19)||(manual||['mechanism','guide','pitch','bowler','batter','bounce'].includes(view))&&exit&&clock>exit[0]-(manual?driveTime:.125)&&clock<exit[0]+(manual?.105:.06)}
function frame(now){
 if(playing){
  clock+=(slow()?.2:1)*Math.min(.08,Math.max(0,(now-(last??now))/1000))*Number($('rate').value);
  if(manual&&view==='mechanism'&&clock>exit[0]+.035)preset('pitch');let end=view==='mechanism'&&exit?exit[0]+.17:rows.at(-1)[0];
  if(clock>=end){clock=end;play(false)}dirty=true}
 last=now;if(dirty)update();requestAnimationFrame(frame)}
$('closeup').onclick=()=>{preset('wicket');if(strike)clock=strike[0]-.068;play(true)};
$('mode').onchange=()=>{preset('pitch');change();play(true)};
change();preset('mechanism');play(true);requestAnimationFrame(frame);
