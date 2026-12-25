const D=Math.PI/180,num=(x,d=2)=>x.toFixed(d);
let omega,rows,exit,idx,impact,strike,fall,wallTime,verdict,mountDz=.90;
let noMagnusPts=[],vacuumPts=[],aeroSummary='';
let src=require('fs').readFileSync('lab.js','utf8');
eval(src.slice(src.indexOf('function collide()'),src.indexOf('function wicket()'))+src.slice(src.indexOf('const inertias='),src.indexOf('function tune()'))+`
let worst=0,n=0
for(let dz of [0.90, 0.00]){
 mountDz=dz;
 for(let km of [65,100,130,145])for(let deg of [-6,-2.6,1.5,8])for(let rev of [-1500,-590,1500]){
  let vals=[km,deg,rev,.56,.32];strike=null;
  let sample=coupledArm(vals,dz),err=0;
  for(let t of [.19,.42+.28*driveTime,releaseTime-.4*driveTime,releaseTime+.008]){
   let dE=(sample(t+.000001)[30]-sample(t-.000001)[30])/.000002;
   err=Math.max(err,Math.abs(dE-sample(t)[25])/Math.max(1,Math.abs(dE)));
  }
  worst=Math.max(err,worst);
  simulateFlight(vals,dz);
  if(Math.abs(Math.hypot(exit[3],exit[4])*3.6-km)>1e-7||Math.abs(Math.atan2(exit[4],exit[3])/D-deg)>1e-7||rows.some((p,i)=>p.length!==30||!p.every(Number.isFinite)||i&&p[0]<=rows[i-1][0]))throw Error(vals);
  if(!noMagnusPts.length||!vacuumPts.length||!aeroSummary)throw Error('Missing aero refs');
  n++;
  if(rev===-590&&((dz===0.90&&[100,130].includes(km)&&[-6,-2.6,8].includes(deg))||(dz===0&&km===100&&deg===1.5))){
   console.log('dz='+dz.toFixed(2), km, deg, exit[0].toFixed(4), 'T_sh='+effort.toFixed(1)+'Nm', 'T_mot='+(effort/3).toFixed(1)+'Nm', verdict);
  }
 }
}
console.log('Verified cases:',n,'Max rel work-energy residual:',worst)
if(worst>1e-7)throw Error('Energy residual too high: '+worst)
`)