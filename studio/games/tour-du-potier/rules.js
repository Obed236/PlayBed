(function(root,factory){
  const api=factory();
  if(typeof module==='object'&&module.exports)module.exports=api;
  else root.TourDuPotier=api;
})(typeof globalThis==='object'?globalThis:this,function(){
  'use strict';
  const levels=[
    {name:'Le gobelet',knots:[52,57,62,67,72,77,82,87,92,97,102]},
    {name:'Le bol haut',knots:[48,59,75,92,109,117,121,118,112,104,96]},
    {name:'La cruche',knots:[55,65,91,112,123,118,96,68,54,49,60]},
    {name:'Le sablier',knots:[92,110,102,79,59,48,59,80,103,112,94]},
    {name:'L’amphore',knots:[49,70,111,126,117,91,59,46,49,67,55]},
    {name:'La double courbe',knots:[65,105,126,92,54,67,109,115,74,45,73]}
  ];
  const MIN=34,MAX=128,RADIAL=78,SAMPLES=101,QUANTIZATION=1.5;
  const speeds={slow:22,normal:14,fast:9};
  const clamp=(n,lo,hi)=>Math.max(lo,Math.min(hi,n));
  const axis=n=>n<0?-1:n>0?1:0;
  function target(index,h){
    const l=levels[index].knots,p=clamp(h,0,1)*(l.length-1),i=Math.min(Math.floor(p),l.length-2),t=p-i;
    return l[i]+(l[i+1]-l[i])*t;
  }
  function initial(index=0){const radius=target(index,0);return {index,height:0,radius,profile:[radius],t:0,done:false,result:null};}
  function evaluate(index,profile){
    if(profile.length!==SAMPLES||profile.some(r=>!Number.isFinite(r)))return null;
    const mean=profile.reduce((sum,r,i)=>sum+Math.abs(r-target(index,i/(SAMPLES-1))),0)/SAMPLES;
    // The same 1.5-unit mean-error allowance applies to all input devices and frame rates.
    return {mean,score:clamp(100-Math.round(Math.max(0,mean-QUANTIZATION)*3),0,100)};
  }
  function step(s,direction,seconds,speed='normal'){
    if(s.done||!Number.isFinite(seconds)||seconds<=0||!Object.hasOwn(speeds,speed))return s;
    const duration=speeds[speed],dt=Math.min(seconds,.25,(1-s.height)*duration);
    const height=clamp(s.height+dt/duration,0,1);
    const profile=s.profile.slice(),d=axis(direction);
    while(profile.length<SAMPLES&&profile.length/(SAMPLES-1)<=height+1e-10){
      const cross=profile.length/(SAMPLES-1);
      const elapsed=clamp((cross-s.height)*duration,0,dt);
      profile.push(clamp(s.radius+d*RADIAL*elapsed,MIN,MAX));
    }
    const done=profile.length===SAMPLES;
    return {...s,profile,height:done?1:height,radius:clamp(s.radius+d*RADIAL*dt,MIN,MAX),t:s.t+dt,done,result:done?evaluate(s.index,profile):null};
  }
  function nudge(s,direction){
    return s.done?s:{...s,radius:clamp(s.radius+axis(direction)*1,MIN,MAX)};
  }
  return {levels,MIN,MAX,RADIAL,SAMPLES,QUANTIZATION,speeds,target,initial,evaluate,step,nudge};
});
