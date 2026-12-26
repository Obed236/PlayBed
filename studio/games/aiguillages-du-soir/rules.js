(function(root,factory){
  const api=factory();
  if(typeof module==="object"&&module.exports)module.exports=api;
  else root.Aiguillages=api;
})(typeof globalThis!=="undefined"?globalThis:this,function(){
  "use strict";

  const scenarios=[
    {
      id:"premiere-voie",
      name:"Premier créneau",
      subtitle:"Deux convois, une bifurcation",
      entry:"G",
      nodes:[
        {id:"G",x:10,y:50,label:"Dépôt"},
        {id:"J",x:48,y:50,label:"Aiguillage"},
        {id:"N",x:88,y:24,label:"Nord"},
        {id:"V",x:88,y:76,label:"Vallée"}
      ],
      edges:[["G","J"],["J","N"],["J","V"]],
      switches:{J:{left:"N",right:"V"}},
      trains:[
        {id:"T1",name:"Étoile",destination:"N",spawn:0,color:"#8ed8c4"},
        {id:"T2",name:"Boréal",destination:"V",spawn:1,color:"#f1c27d"}
      ],
      solution:[{J:"left"},null,{J:"right"}]
    },
    {
      id:"croisement-clair",
      name:"Croisement clair",
      subtitle:"Trois destinations, deux aiguillages",
      entry:"G",
      nodes:[
        {id:"G",x:8,y:50,label:"Dépôt"},
        {id:"J1",x:36,y:50,label:"Aig. 1"},
        {id:"J2",x:62,y:50,label:"Aig. 2"},
        {id:"N",x:90,y:18,label:"Nord"},
        {id:"M",x:90,y:50,label:"Midi"},
        {id:"S",x:90,y:82,label:"Sud"}
      ],
      edges:[["G","J1"],["J1","J2"],["J1","N"],["J2","M"],["J2","S"]],
      switches:{J1:{left:"N",right:"J2"},J2:{left:"M",right:"S"}},
      trains:[
        {id:"T1",name:"Aurore",destination:"N",spawn:0,color:"#8ed8c4"},
        {id:"T2",name:"Cendre",destination:"M",spawn:1,color:"#f1c27d"},
        {id:"T3",name:"Horizon",destination:"S",spawn:2,color:"#a7b8ef"}
      ],
      solution:[{J1:"left",J2:"left"},null,null,{J2:"right"}]
    },
    {
      id:"gare-derriere",
      name:"La gare des retours",
      subtitle:"Quatre voies, deux créneaux serrés",
      entry:"G",
      nodes:[
        {id:"G",x:8,y:50,label:"Dépôt"},
        {id:"J1",x:29,y:50,label:"Aig. est"},
        {id:"J2",x:50,y:50,label:"Aig. centre"},
        {id:"J3",x:71,y:50,label:"Aig. ouest"},
        {id:"A",x:92,y:12,label:"Atelier"},
        {id:"B",x:92,y:38,label:"Bastion"},
        {id:"C",x:92,y:62,label:"Cèdre"},
        {id:"D",x:92,y:88,label:"Dune"}
      ],
      edges:[["G","J1"],["J1","J2"],["J2","J3"],["J1","A"],["J2","B"],["J3","C"],["J3","D"]],
      switches:{J1:{left:"A",right:"J2"},J2:{left:"B",right:"J3"},J3:{left:"C",right:"D"}},
      trains:[
        {id:"T1",name:"Lumière",destination:"A",spawn:0,color:"#8ed8c4"},
        {id:"T2",name:"Silence",destination:"B",spawn:1,color:"#f1c27d"},
        {id:"T3",name:"Cyclone",destination:"C",spawn:2,color:"#a7b8ef"},
        {id:"T4",name:"Sable",destination:"D",spawn:3,color:"#dc9db1"}
      ],
      solution:[{J1:"left",J2:"left",J3:"left"},null,null,{J2:"right",J3:"right"}]
    }
  ];

  function ready(index){
    const level=scenarios[index]||scenarios[0];
    const switches={};
    Object.keys(level.switches).forEach(id=>{switches[id]="left";});
    return {index,phase:"ready",ticks:0,switches,trains:[],arrived:[],last:null};
  }
  function start(state){
    if(state.phase==="won"||state.phase==="lost")return ready(state.index);
    if(state.phase==="paused")return {...state,phase:"active"};
    if(state.phase==="ready")return {...state,phase:"active"};
    return state;
  }
  function pause(state){
    return state.phase==="active"?{...state,phase:"paused"}:state;
  }
  function toggle(state,id){
    const level=scenarios[state.index];
    if(state.phase==="won"||state.phase==="lost"||!level.switches[id])return state;
    return {...state,switches:{...state.switches,[id]:state.switches[id]==="left"?"right":"left"}};
  }
  function neighbors(level,node){
    const found=[];
    level.edges.forEach(edge=>{
      if(edge[0]===node)found.push(edge[1]);
      if(edge[1]===node)found.push(edge[0]);
    });
    return found;
  }
  function shortestNext(level,node,destination){
    if(node===destination)return null;
    for(const first of neighbors(level,node)){
      if(first===destination)return first;
      const queue=[[first]],seen=new Set([node,first]);
      while(queue.length){
        const path=queue.shift(),last=path[path.length-1];
        for(const next of neighbors(level,last)){
          if(next===destination)return first;
          if(seen.has(next))continue;
          seen.add(next);queue.push([...path,next]);
        }
      }
    }
    return null;
  }
  function selectedNext(level,state,node){
    const config=level.switches[node];
    if(!config)return null;
    const chosen=config[state.switches[node]];
    return neighbors(level,node).includes(chosen)?chosen:null;
  }
  function tick(state){
    if(state.phase!=="active")return state;
    const level=scenarios[state.index];
    const moved=state.trains.map(train=>{
      if(train.arrived)return train;
      let next;
      if(level.switches[train.position])next=selectedNext(level,state,train.position);
      else next=shortestNext(level,train.position,train.destination);
      if(!next)return {...train,impasse:true};
      return {...train,previous:train.position,position:next};
    });

    const immediateCounts=new Map();
    for(const train of moved){
      if(!train.impasse)immediateCounts.set(train.position,(immediateCounts.get(train.position)||0)+1);
    }
    const immediateCollision=[...immediateCounts].find(([,count])=>count>1);
    if(immediateCollision){
      return {...state,phase:"lost",ticks:state.ticks+1,trains:moved,arrived:state.arrived,
        last:{kind:"collision",node:immediateCollision[0]}};
    }

    const nextTrains=[];
    const arrived=[...state.arrived];
    for(const train of moved){
      if(train.impasse){
        return {...state,phase:"lost",ticks:state.ticks+1,trains:moved,last:{kind:"impasse",train:train.id}};
      }
      if(train.position===train.destination){
        arrived.push(train.id);
      }else{
        nextTrains.push(train);
      }
    }

    const levelTrains=level.trains;
    for(const template of levelTrains){
      if(template.spawn===state.ticks){
        if(nextTrains.some(train=>train.position===level.entry)){
          const existing=template;
          return {...state,ticks:state.ticks+1,trains:nextTrains,arrived,phase:"lost",last:{kind:"collision",train:existing.id}};
        }
        nextTrains.push({id:template.id,name:template.name,destination:template.destination,position:level.entry,previous:null});
      }
    }

    const counts=new Map();
    for(const train of nextTrains){
      counts.set(train.position,(counts.get(train.position)||0)+1);
    }
    const nodeCollision=[...counts].find(([,count])=>count>1);
    if(nodeCollision){
      return {...state,phase:"lost",ticks:state.ticks+1,trains:nextTrains,arrived,last:{kind:"collision",node:nodeCollision[0]}};
    }

    const edgeCounts=new Map();
    for(const train of nextTrains){
      if(!train.previous)continue;
      const key=[train.previous,train.position].sort().join("-");
      edgeCounts.set(key,(edgeCounts.get(key)||0)+1);
    }
    const edgeCollision=[...edgeCounts].find(([,count])=>count>1);
    if(edgeCollision){
      return {...state,phase:"lost",ticks:state.ticks+1,trains:nextTrains,arrived,last:{kind:"collision",edge:edgeCollision[0]}};
    }

    const won=levelTrains.every(template=>arrived.includes(template.id));
    return {...state,phase:won?"won":"active",ticks:state.ticks+1,trains:nextTrains,arrived,
      last:won?{kind:"victory"}:{kind:"tick"}};
  }

  function reset(state){return ready(state.index);}
  function select(state,index){
    if(!Number.isInteger(index)||index<0||index>=scenarios.length)return state;
    return ready(index);
  }

  return {scenarios,ready,start,pause,toggle,tick,reset,select,neighbors,shortestNext};
});
