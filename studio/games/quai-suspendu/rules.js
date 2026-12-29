(function(root,factory){
  const api=factory();
  if(typeof module==='object'&&module.exports)module.exports=api;
  else root.QuaiSuspendu=api;
})(typeof globalThis==='object'?globalThis:this,function(){
  'use strict';
  const levels=[
    {name:'Premier amarrage',amplitude:[18,24],period:[10,13],phase:[0,1.9],tolerance:18},
    {name:'Eaux calmes',amplitude:[30,37],period:[10,12],phase:[.8,2.4],tolerance:17},
    {name:'Marée croisée',amplitude:[44,42],period:[9,11],phase:[.2,3.8],tolerance:15},
    {name:'Ressac',amplitude:[55,48],period:[8,9.5],phase:[2.2,.3],tolerance:14},
    {name:'Double courant',amplitude:[61,63],period:[7.5,8.5],phase:[0,3.1],tolerance:12},
    {name:'Grand quai',amplitude:[72,66],period:[7,7.8],phase:[2.7,.1],tolerance:11}
  ];
  const MIN=90,MAX=317,CENTER=252,SPEED=118,REQUIRED=1,EPS=1e-8;
  const clamp=(n,lo,hi)=>Math.max(lo,Math.min(hi,n));
  function targets(index,t){
    const l=levels[index];return l.amplitude.map((a,i)=>CENTER+a*Math.sin(2*Math.PI*t/l.period[i]+l.phase[i]));
  }
  function initial(index=0){return {index,t:0,ends:[134,158],hold:0,won:false};}
  function contacts(state){
    const l=levels[state.index],a=targets(state.index,state.t);
    return state.ends.map((y,i)=>Math.abs(y-a[i])<=l.tolerance+EPS);
  }
  function axis(n){return n<0?-1:n>0?1:0;}
  function step(state,axes,seconds){
    if(state.won||!Number.isFinite(seconds)||seconds<=0)return state;
    // Small simulation substeps prevent a contact from being credited across a long discontinuity.
    let s=state,left=Math.min(seconds,.25);
    while(left>EPS&&!s.won){
      const dt=Math.min(left,1/120),was=contacts(s).every(Boolean);
      s={...s,t:s.t+dt,ends:s.ends.map((y,i)=>clamp(y+axis(axes[i])*SPEED*dt,MIN,MAX))};
      const both=contacts(s).every(Boolean);
      s.hold=both&&was?Math.min(REQUIRED,s.hold+dt):0;
      s.won=s.hold>=REQUIRED-EPS;
      if(s.won)s.hold=REQUIRED;
      left-=dt;
    }
    return s;
  }
  function nudge(s,side,direction){
    if(s.won||![0,1].includes(side))return s;
    const ends=s.ends.map((y,i)=>i===side?clamp(y+axis(direction)*7,MIN,MAX):y);
    const next={...s,ends};if(!contacts(next).every(Boolean))next.hold=0;
    return next;
  }
  return {levels,MIN,MAX,CENTER,SPEED,REQUIRED,targets,initial,contacts,step,nudge};
});
