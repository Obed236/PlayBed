(function(root,factory){const api=factory();if(typeof module==="object"&&module.exports)module.exports=api;else root.SkateDunes=api;})(typeof globalThis!=="undefined"?globalThis:this,function(){
"use strict";
const ACTIONS=["freiner","rouler","accelerer","saut","grand-saut"];
const LABELS={freiner:"Freiner",rouler:"Rouler",accelerer:"Accélérer",saut:"Saut court","grand-saut":"Saut haut"};
// One column is one abstract unit; heights and velocities have no real-world meaning.
// Ground 0 / elevated dunes 1 or 2, gaps null; rocks are independent above ground.
function make(name,length,limits,gaps,hills,rocks,pads){
 const ground=Array(length+1).fill(0);
 for(const [a,b,h] of hills)for(let x=a;x<=b;x++)ground[x]=h;
 for(const [a,b] of gaps)for(let x=a;x<=b;x++)ground[x]=null;
 return {name,length,limit:limits,ground,rocks:Object.fromEntries(rocks),pads};
}
const levels=[
 make("Dune d'ambre",24,24,[[5,7],[15,17]],[[10,12,1]],[[3,1],[13,1]],[[8,10],[18,21]]),
 make("Crête solaire",31,28,[[6,9],[18,21]],[[11,15,1],[23,25,2]],[[4,2],[16,1],[28,1]],[[10,13],[22,25]]),
 make("Mer de sable",37,33,[[5,8],[16,20],[28,31]],[[10,13,1],[23,25,2],[33,35,1]],[[3,1],[14,2],[26,1]],[[9,11],[21,24],[32,35]])
];
const clamp=(n,lo,hi)=>Math.max(lo,Math.min(hi,n));
function start(index=0){if(!Number.isInteger(index)||!levels[index])throw new RangeError("Parcours inconnu");return {index,x:0,y:0,speed:1,vy:0,air:false,turn:0,landed:0,status:"playing",reason:"start",trace:[]};}
function legal(s){return s.status!=="playing"?[]:ACTIONS.filter(a=>!s.air||!["saut","grand-saut"].includes(a));}
function step(s,a){
 if(!legal(s).includes(a))return {state:s,reason:"refused"};
 const L=levels[s.index], jumping=a==="saut"||a==="grand-saut";
 const speed=clamp(s.speed+(a==="accelerer"?1:a==="freiner"?-1:0),1,3);
 const nx=Math.min(L.length,s.x+speed), airborne=s.air||jumping;
 const v=jumping?(a==="saut"?3:4):s.vy, dy=airborne?v:0;
 const trace=[];
 let y=s.y,air=airborne,vy=airborne?v-2:0,landed=s.landed,reason="roll",status="playing",lastX=s.x;
 // Sweep each crossed column, using linear interpolation of the airborne height.
 for(let x=s.x+1;x<=nx;x++){
  const h=L.ground[x],rock=L.rocks[x]||0;
  if(air){
   const altitude=s.y+dy*(x-s.x)/speed;
   y=altitude;
   if(h!==null&&rock&&altitude<=h+rock){status="lost";reason="rock";lastX=x;y=Math.max(h,altitude);trace.push([x,y]);break;}
   if(h!==null&&altitude<=h){
    if(dy>=0&&altitude<h){status="lost";reason="ridge";lastX=x;y=h;trace.push([x,y]);break;}
    // Contact while rising or tangent to a ledge is not a landing.
    // Only a descending trajectory can validate a landing zone.
    if(dy<0){
     // An elevated ledge is landable only at controlled speed.
     if(speed===3&&h>0){status="lost";reason="hard-landing";lastX=x;y=h;trace.push([x,y]);break;}
     air=false;vy=0;y=h;reason="land";
     for(let i=0;i<L.pads.length;i++)if(x>=L.pads[i][0]&&x<=L.pads[i][1])landed|=1<<i;
    }
   }else if(h===null&&altitude<0){status="lost";reason="gap";lastX=x;trace.push([x,altitude]);break;}
  }else{
   if(h===null){status="lost";reason="gap";lastX=x;trace.push([x,y]);break;}
   if(rock){status="lost";reason="rock";lastX=x;y=h;trace.push([x,y]);break;}
   y=h;
  }
  trace.push([x,y]);lastX=x;
 }
 const turn=s.turn+1;
 if(status==="playing"&&lastX===L.length){
  status=!air&&landed===(1<<L.pads.length)-1?"won":"lost";
  reason=status==="won"?"finish":air?"air-finish":"missed-pad";
 }else if(status==="playing"&&turn>=L.limit){status="lost";reason="limit";}
 return {reason,state:{...s,x:lastX,y,speed,vy,air,landed,turn,status,reason,trace}};
}
return {ACTIONS,LABELS,levels,start,legal,step};
});
