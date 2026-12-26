(function(root,factory){
  const api=factory();
  if(typeof module==="object"&&module.exports)module.exports=api;
  else root.Elan=api;
})(typeof globalThis!=="undefined"?globalThis:this,function(){
  "use strict";
  // A 70-unit rope, sampled every 15 degrees between -90 and +90.
  // Integer positions and velocity make every move reproducible.
  const X=[-70,-68,-61,-49,-35,-18,0,18,35,49,61,68,70];
  const Y=[0,18,35,49,61,68,70,68,61,49,35,18,0];
  const courses=[
    {name:"L'atelier suspendu",anchors:[{x:85,y:32},{x:225,y:45}],platform:{x:335,y:165,width:90},limit:24,tolerance:20},
    {name:"Les arches du canyon",anchors:[{x:75,y:42},{x:215,y:24},{x:360,y:50}],platform:{x:465,y:170,width:76},limit:34,tolerance:17},
    {name:"La grande traversée",anchors:[{x:65,y:30},{x:205,y:53},{x:355,y:26},{x:500,y:45}],platform:{x:600,y:168,width:60},limit:45,tolerance:15}
  ];
  const clamp=(n,min,max)=>Math.max(min,Math.min(max,n));
  function point(anchor,angle){return {x:anchor.x+X[angle+6],y:anchor.y+Y[angle+6]};}
  function start(index=0){
    if(!Number.isInteger(index)||!courses[index])throw new RangeError("Mission inconnue");
    const angle=-3,position=point(courses[index].anchors[0],angle);
    return {index,anchor:0,angle,omega:0,...position,vx:0,vy:0,turn:0,mode:"rope",status:"playing",reason:""};
  }
  function catchTarget(s){
    const c=courses[s.index],next=c.anchors[s.anchor+1];
    if(s.mode!=="flight"||s.status!=="playing"||!next)return null;
    let nearest=null;
    for(let angle=-6;angle<=6;angle++){
      const p=point(next,angle),d=(p.x-s.x)**2+(p.y-s.y)**2;
      if(d<=c.tolerance**2&&(!nearest||d<nearest.d)){
        const omega=clamp(Math.round((s.vx*Y[angle+6]-s.vy*X[angle+6])/(70*18)),-3,3);
        nearest={angle,omega,...p,d};
      }
    }
    return nearest;
  }
  function finish(s){return s.status==="playing"&&s.turn>=courses[s.index].limit?{...s,status:"lost",reason:"L'élan est épuisé. Recommence la mission."}:s;}
  function move(s,action){
    if(s.status!=="playing"||typeof action!=="string")return s;
    const c=courses[s.index],turn=s.turn+1;
    if(s.mode==="rope"){
      if(action==="release"){
        if(!s.omega)return s;
        const vx=Math.round(Y[s.angle+6]*s.omega*18/70),vy=Math.round(-X[s.angle+6]*s.omega*18/70);
        return fly({...s,mode:"flight",vx,vy},turn);
      }
      const impulse={left:-1,coast:0,right:1}[action];
      if(!Object.hasOwn({left:1,coast:1,right:1},action))return s;
      let omega=clamp(s.omega+impulse-Math.sign(s.angle),-3,3);
      let angle=s.angle+omega;
      if(Math.abs(angle)>6){angle=clamp(angle,-6,6);omega=-Math.sign(omega);}
      return finish({...s,angle,omega,...point(c.anchors[s.anchor],angle),turn});
    }
    if(action==="catch"){
      const p=catchTarget(s);
      if(!p)return s;
      const {angle,omega,x,y}=p;
      return finish({...s,anchor:s.anchor+1,angle,omega,x,y,vx:0,vy:0,mode:"rope",turn});
    }
    if(action==="coast")return fly(s,turn);
    return s;
  }
  function fly(s,turn){
    const c=courses[s.index],p=c.platform,vy=s.vy+5,x=s.x+s.vx,y=s.y+vy;
    let next={...s,x,y,vy,turn};
    if(vy>0&&s.y<=p.y&&y>=p.y){
      const denominator=y-s.y, numerator=s.x*denominator+(x-s.x)*(p.y-s.y);
      if(numerator>=p.x*denominator&&numerator<=(p.x+p.width)*denominator){
        next={...next,x:Math.round(numerator/denominator),y:p.y,status:s.anchor===c.anchors.length-1?"won":"lost",
          reason:s.anchor===c.anchors.length-1?"Plateforme atteinte !":"Un ancrage a été oublié."};
        return next;
      }
    }
    if(x< -30||x>p.x+p.width+50||y>235||y< -180)return {...next,status:"lost",reason:"La plateforme est hors de portée."};
    return finish(next);
  }
  function allowed(s){
    if(s.status!=="playing")return [];
    return s.mode==="rope"?["left","coast","right",...(s.omega?["release"]:[])]:["coast",...(catchTarget(s)?["catch"]:[])];
  }
  return {courses,X,Y,start,move,allowed,catchTarget};
});
