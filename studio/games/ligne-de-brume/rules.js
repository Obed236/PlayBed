(function(root,factory){
  const api=factory();
  if(typeof module==="object"&&module.exports)module.exports=api;
  else root.Ligne=api;
})(typeof globalThis!=="undefined"?globalThis:this,function(){
  "use strict";
  const patterns=[[0,1,0,-1,1],[1,-1,0,1,-1,1],[-1,1,1,0,-1,1]];
  // A tick is 250 ms. Distances are integer quarter metres to make all
  // calculations and boundary conditions deterministic.
  const prepare=(caught,lost,last=null)=>({caught,lost,line:(18+6*caught)*4,tension:50,ticks:0,mode:1,phase:"ready",last});
  const ready=()=>prepare(0,0);
  const current=s=>patterns[Math.min(2,s.caught)][Math.floor(s.ticks/6)%patterns[Math.min(2,s.caught)].length];
  function start(s){
    if(s.phase==="active")return s;
    if(s.phase==="won"||s.phase==="lost")s=ready();
    return {...s,phase:"active"};
  }
  function pause(s){return s.phase==="active"?{...s,phase:"paused"}:s;}
  function action(s,mode){
    if(s.phase!=="active"||!Number.isInteger(mode)||mode<0||mode>2)return s;
    return {...s,mode};
  }
  function tick(s){
    if(s.phase!=="active")return s;
    const pull=current(s);
    const tension=Math.round(s.tension+pull*(6+s.caught*2)+[8,(50-s.tension)*.16,-12][s.mode]);
    const line=Math.min(180,Math.max(0,s.line+[-4,0,2][s.mode]+pull));
    const next={...s,tension,line,ticks:s.ticks+1};
    // Tension limits take precedence over a simultaneous landing.
    if(tension<10||tension>90){
      const lost=s.lost+1,last={kind:tension<10?"slack":"break",tension,line};
      return lost===2?{...next,lost,phase:"lost",last}:prepare(s.caught,lost,last);
    }
    if(line===0){
      const caught=s.caught+1,last={kind:"catch",tension,line};
      return caught===3?{...next,caught,phase:"won",last}:prepare(caught,s.lost,last);
    }
    return next;
  }
  return {patterns,ready,current,start,pause,action,tick};
});
