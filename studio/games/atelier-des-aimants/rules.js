(function(root,factory){
  const api=factory();
  if(typeof module==="object"&&module.exports)module.exports=api;
  else root.Aimants=api;
})(typeof globalThis!=="undefined"?globalThis:this,function(){
  "use strict";
  const SIZE=5;
  const LEVELS=[
    {name:"Premier virage",budget:3,poles:[{cell:3,type:"pull"},{cell:10,type:"push"}],walls:[],start:[18],targets:[14],
     tip:"L’aimant 1 attire la pièce vers le haut. L’aimant 2 la repousse ensuite vers la cible."},
    {name:"Pôle réversible",budget:6,poles:[{cell:7,type:"pull"},{cell:14,type:"push"},{cell:16,type:"both"}],walls:[22,0],start:[18],targets:[1],
     tip:"Un pôle réversible peut attirer puis repousser. Change de direction quand la pièce s’aligne avec un autre pôle."},
    {name:"Deux pièces",budget:7,poles:[{cell:17,type:"pull"},{cell:6,type:"push"},{cell:3,type:"both"}],walls:[14],start:[0,2],targets:[1,18],
     tip:"Le champ agit sur toutes les pièces alignées. Une impulsion peut déplacer deux pièces."},
    {name:"Les cloisons",budget:8,poles:[{cell:7,type:"pull"},{cell:13,type:"push"},{cell:19,type:"both"},{cell:3,type:"both"}],walls:[2,1,24],start:[9,17],targets:[10,14],
     tip:"Un mur ou un autre pôle arrête le rayon. Un détour peut réaligner les pièces."},
    {name:"L’étau",budget:9,poles:[{cell:15,type:"pull"},{cell:21,type:"push"},{cell:13,type:"both"},{cell:17,type:"both"}],walls:[23,22,4],start:[2,12,19],targets:[1,6,19],
     tip:"Une case occupée au début de l’impulsion reste bloquante, même si sa pièce bouge ailleurs."},
    {name:"Les trois cibles",budget:9,poles:[{cell:21,type:"pull"},{cell:20,type:"push"},{cell:23,type:"both"},{cell:4,type:"both"}],walls:[9,11,14,6],start:[2,5,18],targets:[0,8,13],
     tip:"Ne juge pas seulement la pièce la plus proche d’une cible. Les autres doivent rester dans le champ utile."}
  ];
  const sorted=a=>[...a].sort((x,y)=>x-y);
  const same=(a,b)=>a.length===b.length&&a.every((x,i)=>x===b[i]);
  const coords=i=>[Math.floor(i/SIZE),i%SIZE];
  const inGrid=(r,c)=>r>=0&&r<SIZE&&c>=0&&c<SIZE;
  const modes=type=>type==="both"?["pull","push"]:[type];
  function levelAt(i){
    if(!Number.isInteger(i)||i<0||i>=LEVELS.length)throw new RangeError("Atelier inconnu");
    return LEVELS[i];
  }
  function field(level,poleIndex){
    const l=levelAt(level);
    if(!Number.isInteger(poleIndex)||!l.poles[poleIndex])return [];
    const blockers=new Set([...l.walls,...l.poles.map(p=>p.cell)]);
    const [r,c]=coords(l.poles[poleIndex].cell),cells=[];
    for(const [dr,dc] of [[-1,0],[1,0],[0,-1],[0,1]]){
      for(let y=r+dr,x=c+dc;inGrid(y,x);y+=dr,x+=dc){
        const id=y*SIZE+x;
        if(blockers.has(id))break;
        cells.push(id);
      }
    }
    return sorted(cells);
  }
  function start(level=0){
    const l=levelAt(level);
    return {level,pieces:sorted(l.start),used:0,status:"playing"};
  }
  function pulse(state,pole,direction){
    const l=levelAt(state.level);
    if(state.status!=="playing"||!Number.isInteger(pole)||!l.poles[pole]||
       !modes(l.poles[pole].type).includes(direction))return null;
    const visible=new Set(field(state.level,pole));
    const blockers=new Set([...l.walls,...l.poles.map(p=>p.cell),...state.pieces]);
    const [pr,pc]=coords(l.poles[pole].cell),factor=direction==="pull"?1:-1;
    const proposals=[];
    for(const from of state.pieces){
      if(!visible.has(from))continue;
      const [r,c]=coords(from),y=r+factor*Math.sign(pr-r),x=c+factor*Math.sign(pc-c);
      const to=y*SIZE+x;
      if(inGrid(y,x)&&!blockers.has(to))proposals.push({from,to});
    }
    const moves=proposals.filter(m=>proposals.filter(q=>q.to===m.to).length===1);
    if(!moves.length)return null;
    const pieces=sorted(state.pieces.map(id=>moves.find(m=>m.from===id)?.to??id));
    return {moves,pieces};
  }
  function legal(state){
    if(state.status!=="playing")return [];
    const l=levelAt(state.level),actions=[];
    l.poles.forEach((p,pole)=>modes(p.type).forEach(direction=>{
      const preview=pulse(state,pole,direction);
      if(preview)actions.push({pole,direction,...preview});
    }));
    return actions;
  }
  function act(state,pole,direction){
    if(state.status!=="playing")return {state,reason:"terminal",moves:[]};
    const p=pulse(state,pole,direction);
    if(!p)return {state,reason:"blocked",moves:[]};
    const l=levelAt(state.level);
    const next={level:state.level,pieces:p.pieces,used:state.used+1,status:"playing"};
    if(same(next.pieces,sorted(l.targets)))next.status="won";
    else if(next.used>=l.budget||!legal(next).length)next.status="lost";
    return {state:next,reason:"moved",moves:p.moves};
  }
  function hint(state){
    if(state.status!=="playing")return null;
    const queue=[{state,first:null}],seen=new Set([state.pieces.join(",")]);
    for(const item of queue){
      for(const action of legal(item.state)){
        const first=item.first||{pole:action.pole,direction:action.direction};
        const next=act(item.state,action.pole,action.direction).state;
        if(next.status==="won")return first;
        const key=next.pieces.join(",");
        if(next.status!=="playing"||seen.has(key))continue;
        seen.add(key);queue.push({state:next,first});
      }
    }
    return null;
  }
  return {SIZE,LEVELS,start,field,pulse,legal,act,hint};
});
