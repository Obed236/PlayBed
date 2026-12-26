(function(root,factory){
  const api=factory();
  if(typeof module==="object"&&module.exports)module.exports=api;
  else root.Aiguillages=api;
})(typeof globalThis!=="undefined"?globalThis:this,function(){
  "use strict";
  // Directed tracks: one node per train per time slot, all trains move simultaneously.
  // A detour has one extra segment, so following it by the direct track can cause
  // a genuine convergence incident. All destinations are terminal.
  const scenarios=[
    {
      id:"premiere-voie",name:"Premier créneau",subtitle:"Deux convois, une bifurcation",entry:"G",limit:6,
      nodes:[{id:"G",x:10,y:50,label:"Dépôt"},{id:"J",x:48,y:50,label:"Aig. 1"},{id:"N",x:88,y:24,label:"Nord"},{id:"V",x:88,y:76,label:"Vallée"}],
      edges:[["G","J"],["J","N"],["J","V"]],switches:{J:{left:"N",right:"V"}},
      trains:[{id:"T1",name:"Étoile",destination:"N",spawn:0,color:"#8ed8c4"},{id:"T2",name:"Boréal",destination:"V",spawn:1,color:"#f1c27d"}]
    },
    {
      id:"croisement-clair",name:"Croisement clair",subtitle:"Trois convois, un détour et une convergence",entry:"G",limit:10,
      nodes:[{id:"G",x:8,y:50,label:"Dépôt"},{id:"J1",x:27,y:50,label:"Aig. 1"},{id:"K",x:42,y:24,label:"Détour"},{id:"J2",x:56,y:50,label:"Aig. 2"},{id:"J3",x:75,y:65,label:"Aig. 3"},{id:"N",x:89,y:16,label:"Nord"},{id:"M",x:89,y:51,label:"Midi"},{id:"S",x:89,y:87,label:"Sud"}],
      edges:[["G","J1"],["J1","J2"],["J1","K"],["K","J2"],["J2","N"],["J2","J3"],["J3","M"],["J3","S"]],
      switches:{J1:{left:"J2",right:"K"},J2:{left:"N",right:"J3"},J3:{left:"M",right:"S"}},
      trains:[{id:"T1",name:"Aurore",destination:"N",spawn:0,color:"#8ed8c4"},{id:"T2",name:"Cendre",destination:"M",spawn:1,color:"#f1c27d"},{id:"T3",name:"Horizon",destination:"S",spawn:2,color:"#a7b8ef"}]
    },
    {
      id:"gare-derriere",name:"La gare des retours",subtitle:"Quatre destinations, un détour partagé",entry:"G",limit:12,
      nodes:[{id:"G",x:8,y:50,label:"Dépôt"},{id:"J0",x:23,y:50,label:"Aig. 1"},{id:"K",x:33,y:18,label:"Détour"},{id:"J1",x:43,y:50,label:"Aig. 2"},{id:"J2",x:59,y:50,label:"Aig. 3"},{id:"J3",x:75,y:50,label:"Aig. 4"},{id:"A",x:89,y:12,label:"Atelier"},{id:"B",x:89,y:37,label:"Bastion"},{id:"C",x:89,y:63,label:"Cèdre"},{id:"D",x:89,y:88,label:"Dune"}],
      edges:[["G","J0"],["J0","J1"],["J0","K"],["K","J1"],["J1","J2"],["J2","J3"],["J1","A"],["J2","B"],["J3","C"],["J3","D"]],
      switches:{J0:{left:"J1",right:"K"},J1:{left:"A",right:"J2"},J2:{left:"B",right:"J3"},J3:{left:"C",right:"D"}},
      trains:[{id:"T1",name:"Lumière",destination:"A",spawn:0,color:"#8ed8c4"},{id:"T2",name:"Silence",destination:"B",spawn:1,color:"#f1c27d"},{id:"T3",name:"Cyclone",destination:"C",spawn:2,color:"#a7b8ef"},{id:"T4",name:"Sable",destination:"D",spawn:3,color:"#dc9db1"}]
    }
  ];
  function ready(index=0){
    if(!Number.isInteger(index)||!scenarios[index])throw new RangeError("Scénario inconnu");
    const switches=Object.fromEntries(Object.keys(scenarios[index].switches).map(id=>[id,"left"]));
    return {index,phase:"ready",ticks:0,switches,trains:[],arrived:[],last:null};
  }
  function start(state){
    if(state.phase==="won"||state.phase==="lost")return ready(state.index);
    if(state.phase==="paused"||state.phase==="ready")return {...state,phase:"active"};
    return state;
  }
  function pause(state){return state.phase==="active"?{...state,phase:"paused"}:state;}
  function toggle(state,id){
    const level=scenarios[state.index];
    if(state.phase==="won"||state.phase==="lost"||!Object.hasOwn(level.switches,id))return state;
    return {...state,switches:{...state.switches,[id]:state.switches[id]==="left"?"right":"left"}};
  }
  function neighbors(level,node){return level.edges.filter(e=>e[0]===node).map(e=>e[1]);}
  function shortestNext(level,node,destination){
    const queue=[[node]],seen=new Set([node]);
    while(queue.length){const path=queue.shift(),last=path.at(-1);if(last===destination)return path[1]||null;
      for(const next of neighbors(level,last))if(!seen.has(next)){seen.add(next);queue.push([...path,next]);}}
    return null;
  }
  function selectedNext(level,state,node){
    const forward=neighbors(level,node),config=Object.hasOwn(level.switches,node)?level.switches[node]:null;
    if(!config)return forward.length===1?forward[0]:null;
    const chosen=config[state.switches[node]];return forward.includes(chosen)?chosen:null;
  }
  function tick(state){
    if(state.phase!=="active")return state;
    const level=scenarios[state.index],ticks=state.ticks+1;
    const moved=state.trains.map(train=>{
      const next=selectedNext(level,state,train.position);
      return next?{...train,previous:train.position,position:next}:{...train,impasse:true};
    });
    const lose=(last,trains=moved,arrived=state.arrived)=>({...state,phase:"lost",ticks,trains,arrived,last});
    // Check ALL simultaneous moves before removing arrivals, including a train
    // entering its destination while another moves along the same segment.
    const counts=new Map(),edges=new Map();
    for(const train of moved){
      counts.set(train.position,(counts.get(train.position)||0)+1);
      if(!train.impasse&&train.previous){const key=[train.previous,train.position].sort().join("-");edges.set(key,(edges.get(key)||0)+1);}
    }
    const nodeCollision=[...counts].find(([,count])=>count>1);if(nodeCollision)return lose({kind:"collision",node:nodeCollision[0]});
    const edgeCollision=[...edges].find(([,count])=>count>1);if(edgeCollision)return lose({kind:"collision",edge:edgeCollision[0]});
    for(const train of moved){
      if(train.impasse||train.position!==train.destination&&!neighbors(level,train.position).length)return lose({kind:"impasse",train:train.id,node:train.position});
    }
    const arrived=[...state.arrived],nextTrains=[];
    for(const train of moved){if(train.position===train.destination)arrived.push(train.id);else nextTrains.push(train);}
    for(const template of level.trains){
      if(template.spawn!==state.ticks)continue;
      const train={id:template.id,name:template.name,destination:template.destination,position:level.entry,previous:null};
      nextTrains.push(train);
      if(nextTrains.filter(t=>t.position===level.entry).length>1)return lose({kind:"collision",node:level.entry},nextTrains,arrived);
    }
    const won=level.trains.every(template=>arrived.includes(template.id));
    if(!won&&ticks>=level.limit)return lose({kind:"timeout"},nextTrains,arrived);
    return {...state,phase:won?"won":"active",ticks,trains:nextTrains,arrived,last:won?{kind:"victory"}:{kind:"tick"}};
  }
  function reset(state){return ready(state.index);}
  function select(state,index){return Number.isInteger(index)&&index>=0&&index<scenarios.length?ready(index):state;}
  return {scenarios,ready,start,pause,toggle,tick,reset,select,neighbors,shortestNext};
});
