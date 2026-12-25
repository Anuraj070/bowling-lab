'use strict';
const $=s=>document.getElementById(s),canvas=$('screen'),gl=canvas.getContext('webgl2',{antialias:true,stencil:true});
if(!gl){$('phase').textContent='Enable WebGL 2 or open in Chrome';throw Error('WebGL 2 required')}
const vs=`#version 300 es
in vec3 p,n,c;
uniform vec3 right,up,eye,center,origin,offset;
uniform vec2 scale,turn;uniform float roll;
uniform highp int pass;
out vec3 normal,pos,color;
vec3 rot(vec3 a){a.yz=mat2(cos(roll),sin(roll),-sin(roll),cos(roll))*a.yz;return vec3(turn.x*a.x+turn.y*a.z,a.y,turn.x*a.z-turn.y*a.x);}
void main(){
 pos=rot(p-origin)+offset;normal=rot(n);color=c;
 if(pass==1){pos.xy+=pos.z*vec2(.46,.32);pos.z=.002;}
 vec3 d=pos-center;
 gl_Position=vec4(dot(d,right)*scale.x,dot(d,up)*scale.y,-dot(d,eye)/100.,1.);
}`;
const fs=`#version 300 es
precision highp float;
in vec3 normal,pos,color;
uniform highp int pass;
uniform vec3 eye;
out vec4 frag;
float hash(vec2 v){vec3 a=fract(vec3(v.xyx)*vec3(.1031,.103,.0973));a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);}
void main(){
 if(pass==1){frag=vec4(.024,.065,.07,.29);return;}
 if(pass==2){
 vec2 q=pos.xy+vec2(1.45,0.);
 float s=mod(floor(q.x/1.5),2.);
 vec3 base=mix(vec3(.235,.465,.305),vec3(.28,.52,.355),s);
 float noise=hash(floor(q*220.))-.5;
 if(abs(q.y)<1.525 && q.x> -2.1 && q.x<22.2){
 base=vec3(.794,.693,.50)+(.045*noise+.016*sin(q.y*43.)+.013*sin(q.y*73.+q.x));
 float x=min(abs(q.x),abs(q.x-20.12));
 if((abs(x-1.22)<.018 && q.x>0. && q.x<20.12)||(x<.017 && abs(q.y)<1.32)||(abs(abs(q.y)-1.32)<.016 && (q.x<1.22||q.x>18.9)))base=vec3(.98,.97,.89);
 if(q.x<0.||q.x>20.12)base*=.92;
 }
 if(abs(q.y)<1.85&&min(abs(q.x-1.22),abs(q.x-18.90))<.025)base=vec3(1.);
 frag=vec4(base+noise*.044,1.);return;}
 vec3 N=normalize(normal);
 if(dot(N,eye)<0.)N=-N;
 vec3 L=normalize(vec3(-.46,-.32,1.));
 float diffuse=.68+.32*max(dot(L,N),0.)+.10*N.z;
 float spec=pow(max(dot(N,normalize(L+eye)),0.),28.)*.34;
 float rim=pow(1.-abs(dot(N,eye)),3.)*.11;
 frag=vec4(color*diffuse+vec3(spec+rim),1.);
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
function batch(key,fn){let i=verts.length/9;fn();sets[key]=[i,verts.length/9-i]}
batch('ground',()=>{let p=[[-60,-60,0],[60,-60,0],[60,60,0],[-60,60,0]];triangle(p[0],p[1],p[2],zero);triangle(p[0],p[2],p[3],zero)});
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
 })});
function rod(a,b,r,col){
 let w=norm(sub(b,a)),u=norm(cross(w,Math.abs(w[2])>.9?[1,0,0]:[0,0,1])),v=cross(w,u);
 function ring(i){return add(mul(u,r*Math.cos(i*Math.PI/10)),mul(v,r*Math.sin(i*Math.PI/10)))}
 for(let i=0;i<20;i++){let A=add(a,ring(i)),B=add(a,ring(i+1)),C=add(b,ring(i)),E=add(b,ring(i+1));triangle(A,B,C,col);triangle(B,E,C,col);triangle(C,E,b,col)}
}
batch('pitch',()=>{
 let wood=[1,.86,.6],paint=[.1,.25,.38];
 for(let x of [-1.45]){
 for(let y of [-.095,0,.095]){rod([x,y,0],[x,y,.711],.018,wood);rod([x,y,.41],[x,y,.56],.0185,paint)}
 for(let y of [-.095,0])rod([x,y,.718],[x,y+.095,.718],.011,wood)
 }});
batch('sticks',()=>{
 for(let y of [-.095,0,.095]){
 let x=18.67;rod([x,y,0],[x,y,.711],.018,[1,.79,.45]);
 for(let [lo,hi] of [[.1,.15],[.41,.55],[.65,.675]])rod([x,y,lo],[x,y,hi],.0187,[.08,.2,.34])}
});
batch('cap',()=>{rod([0,-.0475,0],[0,.0475,0],.006,[1,.86,.6]);rod([0,-.029,0],[0,.029,0],.011,[1,.48,.09])});
gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(verts),gl.STATIC_DRAW);
['p','n','c'].forEach((k,i)=>{let id=gl.getAttribLocation(prog,k);gl.vertexAttribPointer(id,3,gl.FLOAT,false,36,12*i);gl.enableVertexAttribArray(id)});verts.length=0;
function render(key,o=zero,b=zero,t=0){
 u3('origin',o);u3('offset',b);gl.uniform2f(loc('turn'),Math.cos(t),Math.sin(t));gl.drawArrays(gl.TRIANGLES,...sets[key])
}
let view='pitch',yaw=-.16,tilt=.53,zoom=1,pan=[0,0,0],project,R,U,width,height,span;
// Exact V9 benchtop prototype pivot coordinates (m)
const shoulder=[0,0,.55],w0=[0,0,.87],pin0=[.046,0,.922],mot0=[-.175,0,.29],wSrv0=[.046,0,.608];
function scene(row){
 let a=row[5]*D,b=a+row[9]*D,c=b+row[6]*D;
 let W=add(shoulder,turn([0,0,radius/1000-.09],a)),H=add(W,turn(sub(pin0,w0),b)),ball=[row[1]/1000,0,row[2]/1000];
 let wsP=add(shoulder,turn(sub(wSrv0,shoulder),a));
 width=canvas.clientWidth;height=canvas.clientHeight;
 let ratio=Math.min(devicePixelRatio,2);
 if(canvas.width!==Math.round(width*ratio)||canvas.height!==Math.round(height*ratio)){canvas.width=Math.round(width*ratio);canvas.height=Math.round(height*ratio)}
 gl.viewport(0,0,canvas.width,canvas.height);
 let eye=[Math.sin(yaw)*Math.cos(tilt),-Math.cos(yaw)*Math.cos(tilt),Math.sin(tilt)];
 R=[Math.cos(yaw),Math.sin(yaw),0];U=cross(eye,R);
 let extent=Math.max(strike?20:2.1,rows.at(-1)[1]/1000,saved?.rows.at(-1)[1]/1000||0),cx=(extent-1.45)/2;
 let center=add(pan,view==='grip'?add(W,turn([0,0,.068],b)):view==='pitch'?[8.61,0,.55]:[cx,0,.56]);
 span=(view==='grip'?Math.max(.26,.28*height/width):view==='pitch'?Math.max(7.2,23*height/width):Math.max(1.75,(extent+1.7)*height/width))/zoom;
 function releaseTrain(){
 render('FINGER',[-.044,0,.942],add(W,turn([-.044,0,.072],b)),b+row[29]*D);
 let crank=add(W,turn([.046,0,.002],b));
 render('DRIVER',[.046,0,.872],crank,c);
 render('ROD',[.060,0,.886],add(crank,turn([.014,0,.014],c)),b)}
 if(view==='wicket'){
 let u=Math.max(0,Math.min(1,(clock-strike[0]-.025)/.41));u=u*u*(3-2*u);
 center=add(pan,[18.76+.24*u,0,.46]);
 span=Math.max(1.38+.7*u,(2.05+3*u)*height/width)/zoom;
 }
 if(view==='drive'){center=add(pan,[-.08,.08,.39]);span=Math.max(.58,.66*height/width)/zoom}
 if(view==='guide'){
 let d=Math.max(0,ball[0]-.15),g=d*d/(d*d+1.4);
 center=add(pan,[d*.88+g*.12*d,0,.58*(1-g)+g*(.46+.48*ball[2])]);
 span=Math.max(1.65+1.1*g,(2.1+1.2*g)*height/width)/zoom;
 }
 const mech=view==='mechanism', split=width>600?.57:.5;
 if(mech){
   gl.viewport(0,0,Math.round(canvas.width*split),canvas.height);
   span=Math.max(1.42,1.35*height/(width*split))/zoom;
   center=add(pan,[0,.05,.52]);
   width*=split;
 }
 let ppm=height/span;
 project=p=>[width/2+dot(sub(p,center),R)*ppm,height/2-dot(sub(p,center),U)*ppm];
 for(let [k,v] of Object.entries({right:R,up:U,eye,center}))u3(k,v);
 gl.uniform2f(loc('scale'),2*ppm/width,2/span);
 gl.clearColor(.8,.88,.9,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT|gl.STENCIL_BUFFER_BIT);
 gl.enable(gl.DEPTH_TEST);gl.uniform1i(loc('pass'),2);render('ground');
 function model(){
 render('pitch');wicket();render('FIX');
 render('PINION',mot0,mot0,3*a);
 render('ARM',shoulder,shoulder,a);render(String(radius),shoulder,shoulder,a);render('B'+radius,shoulder,shoulder,a);
 render('WSERVO',wSrv0,wsP,a+2*row[9]*D);
 render('FORK',w0,W,b);releaseTrain();render('WRIST',w0,W,b);render('GATE',pin0,H,c);render('BALL',[0,0,.96],ball,row[11])}
 gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);gl.enable(gl.STENCIL_TEST);gl.stencilFunc(gl.EQUAL,0,255);gl.stencilOp(gl.KEEP,gl.KEEP,gl.INCR);
 gl.uniform1i(loc('pass'),1);model();gl.disable(gl.STENCIL_TEST);gl.disable(gl.BLEND);gl.uniform1i(loc('pass'),0);model();
 overlay(row,ball);
 $('detail').hidden=!mech;$('hint').hidden=mech;
 if(view==='pitch'&&width>650){
 const ww=Math.round(canvas.width*.225),hh=Math.round(canvas.height*.265);
 gl.enable(gl.SCISSOR_TEST);gl.scissor(canvas.width-ww,canvas.height-hh,ww,hh);gl.viewport(canvas.width-ww,canvas.height-hh,ww,hh);
 gl.clearColor(.075,.15,.19,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
 const near=strike&&clock>strike[0]-.055,flying=exit&&clock>=exit[0],size=near?1.65:flying?.48:.28;
 u3('right',[1,0,0]);u3('up',[0,.16,.987]);u3('eye',[0,-.987,.16]);u3('center',flying?ball:add(W,turn([0,0,.068],b)));
 if(near){u3('right',[.70,-.714,0]);u3('up',[.214,.21,.954]);u3('eye',[-.681,-.668,.30]);u3('center',[18.95,0,.45])}
 gl.uniform2f(loc('scale'),2*hh/ww/size,2/size);
 gl.uniform1i(loc('pass'),2);render('ground');gl.uniform1i(loc('pass'),0);model();gl.disable(gl.SCISSOR_TEST);
 }
 if(mech){
   const X=Math.round(canvas.width*split), ww=canvas.width-X,hh=canvas.height;
   gl.enable(gl.SCISSOR_TEST);gl.scissor(X,0,ww,hh);gl.viewport(X,0,ww,hh);
   gl.clearColor(.082,.157,.208,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
   const size=Math.max(.24,.26*hh/ww);
   u3('right',turn([.98,.199,0],a));u3('up',turn([-.02,.098,.995],a));
   u3('eye',turn([.198,-.975,.1],a));u3('center',add(W,turn([.018,0,.060],a)));
   gl.uniform2f(loc('scale'),2*hh/ww/size,2/size);
   render(String(radius),shoulder,shoulder,a);render('B'+radius,shoulder,shoulder,a);releaseTrain();render('WRIST',w0,W,b);render('GATE',pin0,H,c);render('BALL',[0,0,.96],ball,row[11]);
   gl.disable(gl.SCISSOR_TEST);
   $('detail').style.left=(split*100)+'%';
   $('action').textContent=exit&&clock>=exit[0]?'Ball clear':row[6]>94.9?'Gate open · ball on fingers':row[6]>0?'Thumb rotating':'Closed grip';
   $('angles').textContent='Wrist '+num(row[9],1)+'°   ·   Thumb '+num(row[6],1)+'° · Fingers '+num(row[29],1)+'°';
   $('overlay').style.clipPath='inset(0 '+((1-split)*100)+'% 0 0)';
   let [sx,sy]=project(shoulder),r=height/span*.095;
   let pts=Array.from({length:41},(_,i)=>{let t=(-65+(65+row[5])*i/40)*D;return [sx+r*Math.sin(t),sy-r*Math.cos(t)].join(',')}).join(' ');
   $('overlay').insertAdjacentHTML('beforeend','<circle cx="'+sx+'" cy="'+sy+'" r="'+r+'" fill="none" stroke="white" stroke-dasharray="2 4"/><polyline points="'+pts+'" stroke="#ffbc57" stroke-width="4" fill="none"/>');
 }else $('overlay').style.clipPath='none';
}
let radius,wrist,omega,delay,idx,rows,exit,clock=0,playing=false,saved=null,dirty=true;
const opts=[['Arm radius',[380,410,440],1,x=>x+' mm'],['Wrist motion',[-10,0,10,99],3,x=>x===99?'Flick −10° → +10°':x+'° fixed'],['Peak angular speed',[7,9,11,13],1,x=>x+' rad/s'],['Thumb timing',[-60,0,60,120,999],1,x=>x===999?'Hold closed':x===0?'Nominal':(x>0?'+':'')+x+' ms']];
$('settings').innerHTML=opts.map(([label,a,i],k)=>`<div class="field"><div class="between"><label for="s${k}">${label}</label><output id="v${k}"></output></div><input id="s${k}" type="range" min="0" max="${a.length-1}" value="${i}"></div>`).join('');
const speed=p=>Math.hypot(p[3],p[4]),num=(x,d=2)=>x.toFixed(d), pair=(k,v)=>`<div class="between"><span>${k}</span><b>${v}</b></div>`;
const force=p=>.16*Math.hypot(p[7],p[8]),rpm=p=>p[10]*30/Math.PI;
const columns='time_s x_mm z_mm vx_m_s vz_m_s shoulder_deg thumb_deg ax_m_s2 az_m_s2 wrist_deg spin_rad_s spin_rad shoulder_rad_s shoulder_rad_s2 wrist_rad_s wrist_rad_s2 thumb_rad_s thumb_rad_s2 shoulder_Nm wrist_Nm thumb_Nm grip_x_N grip_z_N pitch_x_N pitch_z_N drive_W wrist_pivot_m_s thumb_pivot_m_s thumb_face_m_s finger_deg'.split(' ');
const extra=[
 ['Shoulder torque','N·m',p=>p[18]],['Wrist torque','N·m',p=>p[19]],['Thumb torque','N·m',p=>p[20]],
 ['Ball speed','m/s',speed],['Horizontal velocity','m/s',p=>p[3]],['Vertical velocity','m/s',p=>p[4]],
 ['Spin','rpm',rpm],['Ball height','m',p=>p[2]/1000],['Acceleration','m/s²',p=>Math.hypot(p[7],p[8])],
 ['Net force','N',force],['Grip force','N',p=>Math.hypot(p[21],p[22])],['Pitch force','N',p=>Math.hypot(p[23],p[24])],
 ['Total drive power','W',p=>p[25]],['Ball kinetic energy','J',p=>.08*(speed(p)**2+.4*(.036*p[10])**2)],
 ['Orbital momentum','kg·m²/s',p=>.16*((p[2]/1000-.55)*p[3]-p[1]/1000*p[4])],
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
 let x=18.616,z=h,a=0,w=impulse*h/I,dt=.001;
 let caps=[-1,1].map(s=>[18.67,s*.0475,.722,w*L*(.19+.012*s),s*.40,(.07+.009*s)*w,s*13+1.6,0]);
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
 const pose=strike?fall[k].map((v,i)=>v+(fall[Math.min(k+1,300)][i]-v)*(t-k)):[0,18.67,-.0475,.722,0,18.67,.0475,.722,0];
 render('sticks',[18.67,0,0],[18.67,0,.018*Math.sin(pose[0])],pose[0]);
 for(let j of [1,5]){
 gl.uniform1f(loc('roll'),pose[j+3]);render('cap',zero,pose.slice(j,j+3));}
 gl.uniform1f(loc('roll'),0)
}
// Manual delivery controls tuned for V9 410 mm benchtop release height (z ~ 0.96 m)
const sliders=[
 ['Release speed','km/h',65,145,1,100],['Elevation','°',-6,12,.1,1.5],['Spin','rpm',-1500,1500,10,-590],['Pitch restitution','',.2,.85,.01,.56],['Pitch friction','',0,.65,.01,.32]];
let manual=false,verdict='',wallTime=0;
$('controls').innerHTML=sliders.map(([label,unit,min,max,step,value],i)=>'<div class="dial"><label for="m'+i+'">'+label+' '+unit+'</label><input type="number" aria-label="'+label+' value" id="n'+i+'" min="'+min+'" max="'+max+'" step="'+step+'" value="'+value+'"><input type="range" id="m'+i+'" min="'+min+'" max="'+max+'" step="'+step+'" value="'+value+'"></div>').join('');
// Exact V9 Fusion B-Rep planar inertias [m, rx, rz, I_cm] for [ARM, WRIST, GATE, FINGER, DRIVER, ROD, PINION, WSERVO]
const inertias=[[2.18747931405223,0.0020098426469865064,0.0646310277007301,0.02258147565613824],[0.7179555179050006,0.0031542573172635103,0.03853374126858819,0.0013030690171745487],[0.12548195262397263,0.0017703655339996588,0.02989125802200965,8.424795993638993e-05],[0.0791605877794694,0.0056091773887581835,0.021372141774943315,5.530134676165519e-05],[0.017339453618982512,0.004767525257031942,0.004767525257032048,1.5477238543403532e-06],[0.017818346760131467,7.105427357601002e-18,0.025,5.605697157377507e-06],[0.09679844980829014,-2.842170943040401e-17,5.684341886080802e-17,7.629967332301599e-06],[0.007271355722939717,0.0,0.0,8.669572111033239e-08]];
// Planar inverse dynamics for V9 410 mm benchtop arm. SI units.
let releaseTime, driveTime, flickTime, effort;
function coupledArm([km,deg,rev]){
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
 const base=[0,.55,0,0,0,0],normV=p=>Math.hypot(p[2],p[3]);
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
   load(driver,C,4);load(rodPin,B,5);load([-.175,.29,0,0,0,0],A.map(v=>3*v),6);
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

function simulateFlight(values){
 coupledArm(values);
 const [km,deg,rev,e,mu]=values,ref=rows;
 rows=ref.slice(0,idx);exit=ref[idx].slice();rows.push(exit);impact=null;
 let x=exit[1]/1000,z=exit[2]/1000,vx=exit[3],vz=exit[4],w=exit[10],theta=exit[11],t=exit[0],j=idx;
 const R=.036,K=.5*1.2*Math.PI*R*R/.16;
 for(let i=1;i<=6000;i++){
 let dt=Math.min(.001,(18.616-x)/vx),speed=Math.hypot(vx,vz);
 let ax=K*(-.45*speed*vx+.6*R*w*vz),az=-9.81+K*(-.45*speed*vz-.6*R*w*vx);
 let end=dt<.001||x+vx*dt>=18.616;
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
 const reached=x>=18.615,hit=reached&&z<=.747;
 verdict=(hit?'Wicket hit':reached?'Over the wicket':'Short of wicket')+' · '+(impact?'Bounce at '+num(impact[1]/1000+1.45)+' m':'No bounce')+' · '+num(z*100,1)+' cm high';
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
$('bowl').onclick=()=>{preset('mechanism');clock=0;play(true)};

function change(){
 [radius,wrist,omega,delay]=opts.map(([,a,,fmt],k)=>{let v=a[$('s'+k).value];$('v'+k).textContent=fmt(v);return v});
 manual=$('mode').value==='100';$('manual').hidden=!manual;const fast=manual?58:+$('mode').value;
 $('settings').hidden=!!fast;
 if(fast){radius=410;wrist=99;omega=fast;delay=-21}
 $('warning').textContent=fast?'High-speed preset · '+fast+' rad/s on 410 mm arm (3:1 belt drive). Anchor chassis to bench.':'Benchtop lab mode · 240 forward-contact NumPy runs on V9 CAD.';
 const trial=fast?runs[fast]:runs[[radius,wrist,omega,delay].join(',')];idx=trial[0];bounce=trial[1];rows=unpack(trial[2]);exit=rows[idx];impact=rows[bounce];strike=null;fall=[];if(manual){
 simulateFlight(sliders.map((s,i)=>+$('m'+i).value));$('outcome').innerHTML=verdict+'<br>Release '+num(exit[0],3)+' s · '+num(omega,1)+' rad/s<br>Peak shoulder torque '+num(effort,0)+' N·m (motor '+num(effort/3,0)+' N·m)';
 $('warning').textContent='Required loads for ideal motion on V9 CAD. Anchor benchtop rig for high pace.';
 }else if(fast)collide();$('closeup').disabled=!strike;
 const open=rows.find(p=>p[6]>.1)?.[0];
 lessons=[
 [0,'Ready','The TPU-lined thumb holds the red ball against the fingers. Press Play or choose a step below.'],
 [.06,'Backswing','The CNC I-beam arm rotates back around the straddle-mounted 6204 bearings.'],
 [.42,'Forward swing','The NEMA 34 motor drives the 3:1 HTD-5M belt while the wrist servo drives the 2:1 wrist belt. Select Drive to inspect.'],
 [open,'Thumb opens','The MG996R servo and billet 4-bar pushrod swing the orange thumb open. Select Split view for the grip close-up.'],
 [exit?.[0],'Release','The ball clears the TPU pads with its release velocity and spin while the arm follows through.'],
 [impact?.[0],'Bounce','The pitch pushes the ball upward. Turf friction couples horizontal speed and spin.']];
 $('steps').replaceChildren(...lessons.map(([t,n],i)=>{let el=document.createElement('button');el.disabled=t==null;el.innerHTML='<span>'+(i+1)+' · '+n+'</span><small>'+(t==null?'—':num(t,3)+' s')+'</small>';el.onclick=()=>{preset(fast?'pitch':i===3?'mechanism':'guide');jump(i===3&&exit?(t+exit[0])/2:t)};return el}));
 $('seek').max=rows.at(-1)[0];
 const T=1.5*125*D/omega;
 marks={wind:.38,drive:manual?releaseTime:.42+T/2,flick:manual?releaseTime:wrist===99?.45+T*.30/.65:null,leave:exit?.[0],hit:impact?.[0],rise:impact&&!fast?impact[0]+impact[4]/9.81:null};
 for(const [id,t] of Object.entries(marks)){$(id).disabled=t==null;$(id).onclick=()=>jump(t)}
 const peak=Math.max(...rows.map(p=>Math.abs(p[18])));
 $('results').innerHTML='<h3>Predicted delivery</h3>'+pair('Peak |shoulder torque|',num(peak,1)+' N·m')+pair('Peak |motor torque|',num(peak/3,1)+' N·m')+(exit?pair('Release',num(exit[0],3)+' s')+pair('Exit speed',num(speed(exit))+' m/s')+pair('Launch angle',num(Math.atan2(exit[4],exit[3])/D,1)+'°')+pair('Exit spin',num(rpm(exit),1)+' rpm')+pair('Bounce from near wicket',impact?num(1.45+impact[1]/1000)+' m':'None')+(fast?pair('Stump contact height',strike?num(strike[2]/1000)+' m':'Miss'):pair('Rebound height',num(impact[4]**2/19.62+(impact[2]-36)/1000)+' m')):'Ball held through the full swing.');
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
 function line(points,color,w,dash=''){let pts=points.map(v=>project(v).join(',')).join(' ');out+=`<polyline points="${pts}" fill="none" stroke="${color}" stroke-linecap="round" stroke-width="${w}" stroke-dasharray="${dash}"/>`}
 function track(a,col,dash){let pts=a.map(r=>[r[1]/1000,0,r[2]/1000]);line(pts,'#0e232d45',5,dash);line(pts,col,2.6,dash)}
 if(view!=='grip'&&$('path').classList.contains('on')){
 if(manual&&!playing&&clock<=exit[0]+.001&&['pitch','orbit','side'].includes(view))track(rows.filter(r=>r[0]>=exit[0]&&r[0]<=wallTime),'#fff','5 6');
 if(saved)track(saved.rows,'#dab1ff','6 4');
 track(rows.filter(r=>r[0]<=clock),'#ffdfac','4 5');
 if(exit&&clock>=exit[0])track(rows.filter(r=>r[0]>=exit[0]&&r[0]<=Math.min(clock,impact?.[0]??Infinity,strike?.[0]??Infinity)),'#f33349','');
 if(impact&&clock>=impact[0])track(rows.filter(r=>r[0]>=impact[0]&&r[0]<=clock&&(!strike||r[0]<=strike[0])),'#56edff','');
 if(strike&&clock>strike[0])track(rows.filter(r=>r[0]>=strike[0]&&r[0]<=clock),'#ffbb42','');
 }
 if(view!=='wicket'&&view!=='grip'&&view!=='pitch'&&view!=='mechanism'&&view!=='drive'){
 for(let i=1;i<=Math.floor(rows.at(-1)[1]/1000+.3);i++){let [x,y]=project([i-1.45,-.71,.005]);out+=`<text x="${x}" y="${y+13}" text-anchor="middle" font-size="12" fill="#493e28">${i} m</text>`}}
 function arrow(v,z,label,col,scale){
 let m=Math.hypot(v,z);if(m<.05)return;
 let [x,y]=project(ball),[u,h]=project(add(ball,[v,0,z])),theta=Math.atan2(h-y,u-x),len=Math.min(90,24+m*scale);
 let X=x+len*Math.cos(theta),Y=y+len*Math.sin(theta);
 out+=`<g transform="translate(${x} ${y}) rotate(${theta/D})"><path d="M0 0H${len}" stroke="#142838" stroke-width="4"/><path d="M0 0H${len}" stroke="${col}" stroke-width="2.6"/><path d="M${len+6} 0l-10 -5v10Z" fill="${col}"/></g><text x="${X+12*Math.cos(theta)}" y="${Y+14*Math.sin(theta)}" fill="${col}" stroke="#132b36" stroke-width="3" paint-order="stroke" font-size="14" font-weight="bold">${label}</text>`
 }
 if($('vec').classList.contains('on')){arrow(p[3],p[4],'v','#66faff',10);arrow(.16*p[7],.16*p[8],'F','#ffe058',19)}
 if(view==='guide'){
 function tag(pt,label,dx,dy){
 let [x,y]=project(pt),w=label.length*7+22,X=Math.max(w/2+5,Math.min(width-w/2-5,x+dx)),Y=Math.max(23,Math.min(height-25,y+dy));
 out+='<path stroke="#152f40" stroke-width="1.6" d="M'+x+' '+y+' L'+X+' '+Y+'"/><circle cx="'+x+'" cy="'+y+'" r="4" fill="#ff7434" stroke="white"/><rect x="'+(X-w/2)+'" y="'+(Y-13)+'" width="'+w+'" height="26" rx="7" fill="#122f40"/><text text-anchor="middle" x="'+X+'" y="'+(Y+4)+'" fill="white" font-size="12">'+label+'</text>'
 }
 if(!exit||clock<exit[0]){tag([0,-.05,.55],'Shoulder pivot',-105,45);tag(ball,p[6]>0?'Thumb opens':'Ball in grip',100,-35)}
 else{let [x,y]=project(ball);out+='<circle cx="'+x+'" cy="'+y+'" r="13" stroke="white" stroke-width="2" fill="none"/>';tag(ball,clock<(impact?.[0]??Infinity)?'Free flight':'After impact',75,-57)}
 }
 if(view==='pitch'){
 function label(x,y,str,bg='#112d3e'){
 let w=str.length*6.7+18;x=Math.max(w/2+3,Math.min(width-w/2-3,x));
 out+='<rect x="'+(x-w/2)+'" y="'+(y-12)+'" rx="6" width="'+w+'" height="24" fill="'+bg+'"/><text x="'+x+'" y="'+(y+4)+'" fill="white" font-size="12" text-anchor="middle">'+str+'</text>'}
 let [l,h]=project([-1.45,-1.85,0]),[r,k]=project([18.67,-1.85,0]);
 out+='<path d="M'+l+' '+h+' L'+r+' '+k+'" stroke="white" stroke-width="1.5"/>';
 for(let m of [0,5,10,15,20.12]){let [x,y]=project([m-1.45,-1.85,0]);out+='<circle cx="'+x+'" cy="'+y+'" r="3" fill="white"/>';if(width>610||m===0||m>20)label(x,y+18,m+' m')}
 let [x,y]=project(ball);
 out+='<circle cx="'+x+'" cy="'+y+'" r="8" fill="#c22032" stroke="#fff" stroke-width="2"/>';
 if(impact&&clock>=impact[0]){let [u,v]=project([impact[1]/1000,0,.036]);out+='<ellipse cx="'+u+'" cy="'+v+'" rx="11" ry="5" fill="none" stroke="#ffdb54" stroke-width="3"/>';label(u,v-54,'Bounce · '+num(impact[1]/1000+1.45)+' m','#8d421b')}
 label(width/2,height-22,'20.12 m  ·  Wicket to wicket');
 if(width>650){
 out+='<rect x="'+(width*.775+1)+'" y="1" width="'+(width*.225-2)+'" height="'+(height*.265-2)+'" fill="none" stroke="white" stroke-width="2"/>';
 label(width*.8875,height*.265+13,strike&&clock>strike[0]-.055?'Wicket camera':exit&&clock>=exit[0]?'Ball camera':'Grip camera');
 }
 if(width>800)label(width*.44,28,num(speed(p)*3.6,1)+' km/h  ·  '+(strike&&clock>=strike[0]?'After contact':num(Math.max(0,18.616-ball[0]),2)+' m to wicket'));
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
 if(view==='wicket')$('phase').textContent=(clock<strike[0]?'Approach':phase)+' · '+num((clock-strike[0])*1000,0)+' ms';
 if(view==='pitch')$('phase').textContent=phase+(slow()?' · Slow motion':'');
 if(view==='guide'&&strike&&clock>=strike[0])$('phase').textContent=phase;else if(view==='guide')$('phase').textContent=clock>=rows.at(-1)[0]?'Finished':lessons[i][1]+(slow()?' · Slow motion':'');
 dirty=false
}
function play(b){wait=0;last=null;playing=b;$('play').textContent=b?'Ⅱ Pause':'▶ Play';if(b&&view==='mechanism'&&exit&&clock>=exit[0]+.169)preset('guide');if(b&&clock>=rows.at(-1)[0])clock=view==='wicket'?strike[0]-.065:0;dirty=true}
$('play').onclick=()=>play(!playing);$('back').onclick=()=>{clock=0;preset('pitch');play(true)};
$('seek').oninput=e=>{play(false);clock=+e.target.value;if(view==='mechanism'&&exit&&clock>exit[0]+.16)preset('orbit');if(rows.at(-1)[0]-clock<.001)clock=rows.at(-1)[0]};
for(let k=0;k<4;k++)$('s'+k).oninput=()=>{change();play(true)};
$('pin').onclick=()=>{saved=saved?null:{rows,x:impact?impact[1]/1000:null,label:manual?$('m0').value+' km/h, '+$('m1').value+'°, '+$('m2').value+' rpm':radius+' mm, '+$('v1').textContent+', '+omega+' rad/s, '+$('v3').textContent};$('pin').textContent=saved?'Clear comparison':'＋ Compare with this run';change();play(true)};
function preset(v){
 if(v==='mechanism'&&exit&&clock>exit[0]+.16)clock=0;view=v;[yaw,tilt]=({wicket:[-.78,.31],guide:[-.13,.12],drive:[-2.35,.26],mechanism:[-.48,.28],orbit:[-.48,.28],side:[0,.035],grip:[.58,.20],pitch:[-.16,.53]})[v];pan=zero;zoom=1;dirty=true;
 document.querySelectorAll('[data-view]').forEach(b=>b.classList.toggle('on',b.dataset.view===v))
}
document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>preset(b.dataset.view));
$('reset').onclick=()=>{opts.forEach((a,k)=>$('s'+k).value=a[2]);saved=null;$('metric').value='0';$('rate').value='.25';for(let id of ['vec','path'])$(id).classList.add('on');$('pin').textContent='＋ Compare with this run';$('mode').value='100';sliders.forEach((s,i)=>$('m'+i).value=$('n'+i).value=s[5]);preset('pitch');$('vec').classList.remove('on');change();play(false)};
for(let id of ['vec','path'])$(id).onclick=()=>{$(id).classList.toggle('on');dirty=true};
$('info').onclick=()=>{$('notes').showModal();play(false)};
$('csv').onclick=()=>{let blob=new Blob([[...columns,...extra.map(a=>a[0]+' ('+a[1]+')')].join(',')+'\n'+rows.map(p=>[...p,...extra.map(a=>a[2](p))].join(',')).join('\n')],{type:'text/csv'});let e=document.createElement('a');e.href=URL.createObjectURL(blob);e.download='V9_'+[radius,wrist,omega,delay].join('_')+'.csv';e.click();setTimeout(()=>URL.revokeObjectURL(e.href),1000)};
canvas.onpointerdown=e=>canvas.setPointerCapture(e.pointerId);
canvas.onpointermove=e=>{if(!canvas.hasPointerCapture(e.pointerId))return;
 if(e.shiftKey)pan=add(pan,mul(sub(mul(U,e.movementY),mul(R,e.movementX)),span/height));
 else{yaw+=e.movementX*.008;tilt=Math.min(1.48,Math.max(.03,tilt+e.movementY*.008))}dirty=true};
canvas.onwheel=e=>{e.preventDefault();zoom=Math.min(6,Math.max(.5,zoom*Math.exp(-.001*e.deltaY)));dirty=true};
window.onresize=()=>dirty=true;
window.onkeydown=e=>{if(e.code==='Space'&&!$('notes').open&&e.target.tagName!=='BUTTON'){e.preventDefault();play(!playing)}};
let last=null,wait=0;
let lessons=[];
$('more').onclick=()=>{$('more').textContent=document.body.classList.toggle('expert')?'Hide settings & graphs':'Show settings & graphs';dirty=true};
function slow(){return (strike&&clock>strike[0]-.06&&clock<strike[0]+.19)||(manual||['mechanism','guide','pitch'].includes(view))&&exit&&clock>exit[0]-(manual?driveTime:.125)&&clock<exit[0]+(manual?.105:.06)}
function frame(now){
 if(playing){
 clock+=(slow()?.2:1)*Math.min(.08,Math.max(0,(now-(last??now))/1000))*Number($('rate').value);
 if(manual&&view==='mechanism'&&clock>exit[0]+.035)preset('pitch');let end=view==='mechanism'&&exit?exit[0]+.17:rows.at(-1)[0];
 if(clock>=end){clock=end;play(false)}dirty=true}
 last=now;if(dirty)update();requestAnimationFrame(frame)}
$('closeup').onclick=()=>{preset('wicket');clock=strike[0]-.068;play(true)};
$('mode').onchange=()=>{preset('pitch');change();play(true)};
change();preset('mechanism');play(true);requestAnimationFrame(frame);
