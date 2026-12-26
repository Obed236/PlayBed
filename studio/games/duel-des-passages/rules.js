(function(root,factory){
  const api=factory();
  if(typeof module==="object"&&module.exports)module.exports=api;
  else root.Passages=api;
})(typeof globalThis!=="undefined"?globalThis:this,function(){
"use strict";
const SIZE=6, CELLS=SIZE*SIZE, STOCK=5, MAX_ROUNDS=50;
const directions=["N","E","S","O"];
const delta={N:[-1,0],E:[0,1],S:[1,0],O:[0,-1]};
const edges=[], around=Array.from({length:CELLS},()=>[]);
const byPair=new Map();
const key=(a,b)=>Math.min(a,b)+":"+Math.max(a,b);
function addEdge(a,b){
  const id=edges.length;edges.push([a,b]);byPair.set(key(a,b),id);
  around[a].push({to:b,edge:id});around[b].push({to:a,edge:id});
}
for(let r=0;r<SIZE;r++)for(let c=0;c<SIZE;c++){
  const i=r*SIZE+c;
  if(c+1<SIZE)addEdge(i,i+1);
  if(r+1<SIZE)addEdge(i,i+SIZE);
}
function edgeFor(cell,direction){
  if(!Number.isInteger(cell)||cell<0||cell>=CELLS||!directions.includes(direction))return -1;
  const [dr,dc]=delta[direction],r=Math.floor(cell/SIZE)+dr,c=cell%SIZE+dc;
  if(r<0||r>=SIZE||c<0||c>=SIZE)return -1;
  return byPair.get(key(cell,r*SIZE+c));
}
function mirroredPairs(pairs){
  return pairs.concat(pairs.map(([a,b])=>[CELLS-1-a,CELLS-1-b]))
    .map(([a,b])=>byPair.get(key(a,b)));
}
const scenarios=[
  {name:"Les quais",fixed:[]},
  {name:"Ponts de pierre",fixed:mirroredPairs([[7,13],[15,16]])},
  {name:"Jardin des passages",fixed:mirroredPairs([[8,9],[7,13],[14,20]])}
];
const reached=(player,cell)=>Math.floor(cell/SIZE)===(player===0?0:SIZE-1);
function start(scenario=0,mode="solo",seed=1,starter=0){
  if(!Number.isInteger(scenario)||!scenarios[scenario]||!["solo","local"].includes(mode)||
    !Number.isInteger(seed)||seed<0||seed>0xffffffff||![0,1].includes(starter))throw new RangeError("Partie inconnue");
  const walls=Array(edges.length).fill(false);
  for(const id of scenarios[scenario].fixed)walls[id]=true;
  return {scenario,mode,seed,starter,player:starter,pos:[32,3],walls,barriers:[STOCK,STOCK],
    turns:[0,0],ply:0,pending:null,status:"playing",winner:null,last:null};
}
// Multi-source BFS from an entire goal row, using only the ordinary board
// graph. A temporarily proposed edge is treated as closed without mutating s.
function distance(s,player,extra=-1,from=s.pos[player]){
  const dist=new Int16Array(CELLS);dist.fill(-1);
  const queue=new Int16Array(CELLS);let read=0,write=0;
  const goal=player===0?0:(SIZE-1)*SIZE;
  for(let i=goal;i<goal+SIZE;i++){dist[i]=0;queue[write++]=i;}
  while(read<write){
    const cell=queue[read++];
    if(cell===from)return dist[cell];
    for(const {to,edge} of around[cell]){
      if(dist[to]!==-1||s.walls[edge]||edge===extra)continue;
      dist[to]=dist[cell]+1;queue[write++]=to;
    }
  }
  return Infinity;
}
function distances(s,extra=-1){return [distance(s,0,extra),distance(s,1,extra)];}
function legalMoves(s){
  if(s.status!=="playing")return [];
  // The paths are lanes shared by both runners; a meeting is not a blockade.
  return around[s.pos[s.player]].filter(x=>!s.walls[x.edge]).map(x=>x.to);
}
function wallPreview(s,id){
  if(s.status!=="playing")return {ok:false,reason:"finished"};
  if(!Number.isInteger(id)||id<0||id>=edges.length)return {ok:false,reason:"edge"};
  if(s.barriers[s.player]<=0)return {ok:false,reason:"stock"};
  if(s.walls[id])return {ok:false,reason:"occupied"};
  const next=distances(s,id);
  if(next.some(n=>!Number.isFinite(n)))return {ok:false,reason:"route"};
  return {ok:true,reason:"valid",distances:next};
}
function options(s){
  if(s.status!=="playing")return [];
  const out=legalMoves(s).map(to=>({type:"move",to}));
  if(s.barriers[s.player]>0)for(let id=0;id<edges.length;id++){
    if(wallPreview(s,id).ok)out.push({type:"wall",edge:id});
  }
  return out;
}
function terminal(s,winner){
  return {...s, winner, pending:null,status:winner===null?"draw":winner===0?"won":"lost"};
}
function apply(s,action){
  if(!action||s.status!=="playing")return {state:s,reason:"refused"};
  const actor=s.player, pos=s.pos.slice(), barriers=s.barriers.slice(), walls=s.walls.slice();
  let last;
  if(action.type==="move"&&Number.isInteger(action.to)&&legalMoves(s).includes(action.to)){
    last={player:actor,type:"move",from:pos[actor],to:action.to};pos[actor]=action.to;
  }else if(action.type==="wall"&&wallPreview(s,action.edge).ok){
    barriers[actor]--;walls[action.edge]=true;last={player:actor,type:"wall",edge:action.edge};
  }else return {state:s,reason:"refused"};
  const turns=s.turns.slice();turns[actor]++;
  let state={...s,pos,barriers,walls,turns,ply:s.ply+1,player:1-actor,last};
  // Always allow the other runner the same number of turns. When the starter
  // reaches an exit first, the opponent has one response, and may draw.
  if(s.pending!==null){
    state=terminal(state,reached(actor,pos[actor])?null:s.pending);
  }else if(reached(actor,pos[actor])){
    if(turns[actor]>turns[1-actor])state={...state,pending:actor};
    else state=terminal(state,actor);
  }else if(turns[0]>=MAX_ROUNDS&&turns[1]>=MAX_ROUNDS){
    state=terminal(state,null);
  }
  return {state,reason:state.status==="playing"?(last.type==="move"?"moved":"placed"):state.status};
}
function value(s,player){
  if(s.status!=="playing")return s.winner===null?0:s.winner===player?10000-s.ply:-10000+s.ply;
  const d=distances(s),other=1-player;
  // Distance is the principal objective. Reserve stock matters only when
  // otherwise comparable; tempo and branching help avoid aimless movement.
  const openness=p=>around[s.pos[p]].filter(e=>!s.walls[e.edge]).length;
  return 10*(d[other]-d[player])+2.4*(s.barriers[player]-s.barriers[other])+
    0.25*(openness(player)-openness(other))+(s.player===player?0.35:-0.35);
}
function nextSeed(seed){return (Math.imul(seed>>>0,1664525)+1013904223)>>>0;}
function ranked(s,limit){
  const actor=s.player;
  return options(s).map(action=>({action,state:apply(s,action).state}))
    .map(x=>({...x,rank:value(x.state,actor)}))
    .sort((a,b)=>b.rank-a.rank||(a.action.type==="move"?0:1)-(b.action.type==="move"?0:1)||
      (a.action.to??a.action.edge)-(b.action.to??b.action.edge)).slice(0,limit);
}
function search(s,root,depth,alpha,beta){
  if(depth===0||s.status!=="playing")return value(s,root);
  const choices=ranked(s,depth===2?10:8);
  if(!choices.length)return value(s,root);
  if(s.player===root){
    let best=-Infinity;
    for(const x of choices){
      best=Math.max(best,search(x.state,root,depth-1,alpha,beta));
      alpha=Math.max(alpha,best);if(beta<=alpha)break;
    }
    return best;
  }
  let best=Infinity;
  for(const x of choices){
    best=Math.min(best,search(x.state,root,depth-1,alpha,beta));
    beta=Math.min(beta,best);if(beta<=alpha)break;
  }
  return best;
}
function robot(s){
  if(s.status!=="playing"||s.mode!=="solo"||s.player!==1)return null;
  const choices=ranked(s,14);if(!choices.length)return null;
  // The bot sees the same open board as its opponent. Every root option is
  // scored, and the most promising candidates get two additional plies of
  // adversarial lookahead. Terminal win/draw rules remain the same for both.
  let best=-Infinity,ties=[];
  for(const x of choices){
    const score=search(x.state,1,2,-Infinity,Infinity);
    if(score>best+1e-8){best=score;ties=[x.action];}
    else if(Math.abs(score-best)<1e-8)ties.push(x.action);
  }
  const seed=nextSeed(s.seed);
  return {...ties[seed%ties.length],seed};
}
function playRobot(s){
  const action=robot(s);
  if(!action)return {state:s,reason:"refused"};
  const out=apply(s,action);
  return {...out,state:{...out.state,seed:action.seed}};
}
return {SIZE,CELLS,STOCK,MAX_ROUNDS,directions,edges,scenarios,edgeFor,start,reached,
  distance,distances,legalMoves,wallPreview,options,apply,robot,playRobot};
});
