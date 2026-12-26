(function(root,factory){const api=factory();if(typeof module==="object"&&module.exports)module.exports=api;else root.Curling=api;})(typeof globalThis==="object"?globalThis:this,function(){
"use strict";
const R=.17,HOUSE=1.83,CENTER=18,EDGE=2.35,BACK=21.6,HOG=10,DT=.05,FRICTION=.94,ENDS=3,PER_TEAM=4;
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const validShot=s=>s&&Number.isInteger(s.aim)&&s.aim>=-10&&s.aim<=10&&Number.isInteger(s.power)&&s.power>=1&&s.power<=10&&[-1,0,1].includes(s.curl)&&[0,1,2].includes(s.sweep);
const distance=s=>Math.hypot(s.x,s.y-CENTER);
const inHouse=s=>distance(s)<=HOUSE+R;
function score(stones){
 const ranking=stones.filter(inHouse).slice().sort((a,b)=>distance(a)-distance(b));
 if(!ranking.length)return [0,0];
 const near=ranking[0].team,opponent=ranking.find(s=>s.team!==near),limit=opponent?distance(opponent):Infinity;
 const points=ranking.filter(s=>s.team===near&&distance(s)<limit-1e-8).length;
 return near===0?[points,0]:[0,points];
}
const DIAMETER=2*R,EPS=1e-9;
function clip(stone){
 return Math.abs(stone.x)+R>=EDGE||stone.y-R>BACK||stone.y<0;
}
// Time until two moving circles first touch while approaching each other.
// Continuous within a friction step: grazing contacts cannot tunnel.
function collisionTime(a,b,remaining){
 const x=b.x-a.x,y=b.y-a.y,vx=b.vx-a.vx,vy=b.vy-a.vy;
 const dot=x*vx+y*vy,speed=vx*vx+vy*vy,c=x*x+y*y-DIAMETER*DIAMETER;
 if(dot>=-EPS||speed<EPS)return Infinity;
 if(c<=EPS)return 0;
 const discriminant=dot*dot-speed*c;
 if(discriminant<0)return Infinity;
 const t=(-dot-Math.sqrt(Math.max(0,discriminant)))/speed;
 return t>=-EPS&&t<=remaining+EPS?Math.max(0,t):Infinity;
}
function boundaryTime(stone,remaining){
 if(clip(stone))return 0;
 let t=Infinity;
 if(stone.vx>EPS)t=Math.min(t,(EDGE-R-stone.x)/stone.vx);
 else if(stone.vx< -EPS)t=Math.min(t,(-EDGE+R-stone.x)/stone.vx);
 if(stone.vy>EPS)t=Math.min(t,(BACK+R-stone.y)/stone.vy);
 else if(stone.vy< -EPS)t=Math.min(t,-stone.y/stone.vy);
 return t>=-EPS&&t<=remaining+EPS?Math.max(0,t):Infinity;
}
function move(live,t){
 for(const s of live)if(s.active){s.x+=s.vx*t;s.y+=s.vy*t;}
}
function impact(a,b){
 let dx=b.x-a.x,dy=b.y-a.y,d=Math.hypot(dx,dy);
 if(d<EPS){dx=0;dy=1;d=1;}
 const nx=dx/d,ny=dy/d;
 const overlap=Math.max(0,DIAMETER-Math.hypot(b.x-a.x,b.y-a.y))/2+.00001;
 a.x-=nx*overlap;a.y-=ny*overlap;b.x+=nx*overlap;b.y+=ny*overlap;
 const rel=(a.vx-b.vx)*nx+(a.vy-b.vy)*ny;
 if(rel>0){const impulse=.93*rel;a.vx-=impulse*nx;a.vy-=impulse*ny;b.vx+=impulse*nx;b.vy+=impulse*ny;}
}
// Advance through collision and exit events in temporal order. The
// restitution is 0.86, with equal masses and deterministic tie-breaking.
function advance(live,dt,id){
 let remaining=dt,contact=false;
 for(let count=0;remaining>EPS&&count<64;count++){
  let first=remaining,event=null;
  for(const s of live)if(s.active){
   const t=boundaryTime(s,remaining);
   if(t<=first){first=t;event={out:s};}
  }
  for(let i=0;i<live.length;i++)for(let j=i+1;j<live.length;j++){
   const a=live[i],b=live[j];if(!a.active||!b.active)continue;
   const t=collisionTime(a,b,remaining);
   // A boundary reached at the same instant takes priority.
   if(t<first-EPS||(!event&&t<=first)){first=t;event={a,b};}
  }
  if(!event){move(live,remaining);remaining=0;break;}
  move(live,first);remaining=Math.max(0,remaining-first);
  if(event.out){event.out.active=false;continue;}
  const {a,b}=event;
  if(a.id===id||b.id===id)contact=true;
  impact(a,b);
  // A separation can push a stone onto the side line.
  for(const s of [a,b])if(s.active&&clip(s))s.active=false;
 }
 // Extremely dense contacts cannot consume an unbounded amount of CPU.
 // If an event chain reaches the cap, defer its residual time to the next
 // friction frame rather than tunneling through another stone.
 return contact;
}
function launch(stones,shoot,team,record=false){
 if(!validShot(shoot)||![0,1].includes(team))throw new RangeError("Lancer invalide");
 const id=stones.reduce((n,s)=>Math.max(n,s.id),0)+1;
 const theta=shoot.aim*.012,v=Math.sqrt(2*FRICTION*(8+shoot.power*1.4));
 const live=stones.map(s=>({...s,vx:0,vy:0,active:true}));live.push({id,team,x:0,y:0,vx:Math.sin(theta)*v,vy:Math.cos(theta)*v,active:true});
 let contact=false;
 const frames=[];
 const snapshot=()=>live.filter(s=>s.active).map(({id,team,x,y})=>({id,team,x,y}));
 if(record)frames.push(snapshot());
 for(let frame=0;frame<280;frame++){
  let moving=false;
  for(const s of live){
   if(!s.active)continue;
   const speed=Math.hypot(s.vx,s.vy);
   if(speed<.015){s.vx=0;s.vy=0;continue;}
   moving=true;
   if(s.id===id&&!contact)s.vx+=shoot.curl*.12*(1-shoot.sweep*.25)*DT*(1-clamp(speed/v,0,1));
   const friction=s.id===id&&!contact?FRICTION-shoot.sweep*.065:FRICTION;
   const newSpeed=Math.hypot(s.vx,s.vy),factor=Math.max(0,1-friction*DT/newSpeed);
   s.vx*=factor;s.vy*=factor;
  }
  if(!moving)break;
  if(advance(live,DT,id))contact=true;
  if(record&&frame%2===0)frames.push(snapshot());
 }
 // Only the delivered stone must cross the hog line unless it has hit another stone.
 const delivered=live.find(s=>s.id===id);
 if(delivered.active&&!contact&&delivered.y-R<HOG)delivered.active=false;
 const result=snapshot();if(record)frames.push(result);
 return {stones:result,frames,contact,delivered:result.some(s=>s.id===id)};
}
function start(mode="solo"){
 if(!["solo","local"].includes(mode))throw new RangeError("Mode inconnu");
 return {mode,end:0,turn:0,hammer:1,shots:[0,0],stones:[],total:[0,0],last:[0,0],status:"playing",winner:null};
}
function play(state,shot,record=false){
 if(state.status!=="playing"||!validShot(shot)||state.shots[state.turn]>=PER_TEAM)return {state,frames:[],contact:false,delivered:false};
 const result=launch(state.stones,shot,state.turn,record),shots=state.shots.slice();shots[state.turn]++;
 let s={...state,shots,stones:result.stones};
 if(shots.every(n=>n===PER_TEAM)){
  const last=score(result.stones),total=state.total.map((v,i)=>v+last[i]),finished=state.end+1===ENDS;
  s={...s,last,total,turn:null,status:finished?"finished":"between",winner:finished?(total[0]===total[1]?"draw":total[0]>total[1]?0:1):null};
 }else{s.turn=1-state.turn;}
 return {state:s,frames:result.frames,contact:result.contact,delivered:result.delivered};
}
function next(state){
 if(state.status!=="between")return state;
 const hammer=state.last[0]?1:state.last[1]?0:state.hammer;
 return {...state,end:state.end+1,hammer,turn:1-hammer,shots:[0,0],stones:[],last:[0,0],status:"playing"};
}
function evaluate(stones,team){
 const points=score(stones),own=stones.filter(s=>s.team===team).map(distance),other=stones.filter(s=>s.team!==team).map(distance);
 const nearest=Math.min(4,...own),enemy=Math.min(4,...other);
 // Prefer a scoring position, then a close stone and useful house occupation.
 return (points[team]-points[1-team])*14+5*(enemy-nearest)+own.reduce((sum,d)=>sum+Math.max(0,2-d),0)-other.reduce((sum,d)=>sum+Math.max(0,2-d),0);
}
function bot(state){
 if(state.status!=="playing")return null;
 let best=null,value=-Infinity;
 for(let power=4;power<=10;power++)for(let aim=-10;aim<=10;aim+=2)for(const curl of [-1,0,1])for(const sweep of [0,1,2]){
  const shot={aim,power,curl,sweep},out=launch(state.stones,shot,state.turn);
  const rating=evaluate(out.stones,state.turn)+(out.delivered?.01:0);
  if(rating>value+1e-9){value=rating;best=shot;}
 }
 return best;
}
return Object.freeze({R,HOUSE,CENTER,EDGE,BACK,HOG,ENDS,PER_TEAM,validShot,distance,inHouse,score,launch,start,play,next,bot,evaluate});
});
