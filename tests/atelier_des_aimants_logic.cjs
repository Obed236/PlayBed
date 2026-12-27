"use strict";
const assert=require("node:assert/strict");
const R=require("../studio/games/atelier-des-aimants/rules.js");
const N=5,sort=a=>[...a].sort((a,b)=>a-b),key=a=>a.join(",");
const coords=i=>[Math.floor(i/N),i%N];
const shortest=[2,5,6,7,8,9];
let states=0,transitions=0,refusals=0,multiple=0,wins=0,losses=0,hints=0,fields=0;
function oracleField(l,pole,cell){
  const [pr,pc]=coords(l.poles[pole].cell),[r,c]=coords(cell);
  if((pr===r&&pc===c)||(pr!==r&&pc!==c))return false;
  const obstacles=new Set([...l.walls,...l.poles.map(p=>p.cell)]);
  if(obstacles.has(cell))return false;
  const dr=Math.sign(pr-r),dc=Math.sign(pc-c);
  for(let y=r+dr,x=c+dc;y!==pr||x!==pc;y+=dr,x+=dc)
    if(obstacles.has(y*N+x))return false;
  return true;
}
function oracleMove(l,pieces,pole,direction){
  if(!Number.isInteger(pole)||!l.poles[pole]||!["pull","push"].includes(direction))return null;
  if(l.poles[pole].type!=="both"&&l.poles[pole].type!==direction)return null;
  const [pr,pc]=coords(l.poles[pole].cell),obstacles=new Set([...l.walls,...l.poles.map(p=>p.cell),...pieces]);
  const proposals=[];
  for(const from of pieces){
    if(!oracleField(l,pole,from))continue;
    const [r,c]=coords(from),sign=direction==="pull"?1:-1;
    const y=r+sign*Math.sign(pr-r),x=c+sign*Math.sign(pc-c);
    if(y<0||x<0||y>=N||x>=N||obstacles.has(y*N+x))continue;
    proposals.push({from,to:y*N+x});
  }
  const moves=proposals.filter(m=>proposals.filter(q=>q.to===m.to).length===1);
  if(!moves.length)return null;
  return {moves,pieces:sort(pieces.map(x=>moves.find(m=>m.from===x)?.to??x))};
}
function options(l,pieces){
  const out=[];
  for(let pole=0;pole<l.poles.length;pole++)for(const direction of ["pull","push"]){
    const p=oracleMove(l,pieces,pole,direction);
    if(p)out.push({pole,direction,...p});
  }
  return out;
}
function solve(l,pieces,limit=1000,allow=()=>true){
  const goal=key(sort(l.targets)),queue=[{pieces,path:[]}],seen=new Set([key(pieces)]);
  for(const item of queue){
    if(key(item.pieces)===goal)return item.path;
    if(item.path.length>=limit)continue;
    for(const action of options(l,item.pieces).filter(allow)){
      if(seen.has(key(action.pieces)))continue;
      seen.add(key(action.pieces));queue.push({pieces:action.pieces,path:[...item.path,action]});
    }
  }
  return null;
}
for(const [i,l] of R.LEVELS.entries()){
  assert.equal(new Set([...l.walls,...l.poles.map(p=>p.cell),...l.start]).size,l.walls.length+l.poles.length+l.start.length);
  assert.equal(l.targets.length,l.start.length);
  assert.ok(l.targets.every(x=>!l.walls.includes(x)&&!l.poles.some(p=>p.cell===x)));
  for(let pole=0;pole<l.poles.length;pole++){
    const expected=Array.from({length:25},(_,x)=>x).filter(x=>oracleField(l,pole,x));
    assert.deepEqual(R.field(i,pole),expected);fields+=25;
  }
  const start=R.start(i),solution=solve(l,start.pieces);
  assert.ok(solution);assert.equal(solution.length,shortest[i]);assert.ok(solution.length<=l.budget);
  assert.ok(new Set(solution.map(x=>x.pole)).size>=Math.min(3,l.poles.length));
  assert.equal(new Set(solution.map(x=>x.direction)).size,2);
  assert.equal(solve(l,start.pieces,l.budget,a=>a.direction==="pull"),null);
  assert.equal(solve(l,start.pieces,l.budget,a=>a.direction==="push"),null);
  if(i>=2){
    assert.ok(solution.some(x=>x.moves.length>=2));
    assert.equal(solve(l,start.pieces,l.budget,a=>a.moves.length===1),null);
  }
  let witness=start;
  for(const a of solution)witness=R.act(witness,a.pole,a.direction).state;
  assert.equal(witness.status,"won");
  const queue=[start],seen=new Set();let won=0,lost=0;
  for(const s of queue){
    const k=key(s.pieces)+":"+s.used;if(seen.has(k))continue;seen.add(k);states++;
    const before=JSON.stringify(s);
    if(s.status!=="playing"){
      if(s.status==="won"){wins++;won++;}else{losses++;lost++;}
      assert.deepEqual(R.legal(s),[]);assert.equal(R.hint(s),null);
      assert.strictEqual(R.act(s,0,"pull").state,s);refusals++;
      continue;
    }
    const route=solve(l,s.pieces,l.budget-s.used),hint=R.hint(s);
    if(!route)assert.equal(hint,null);
    else{
      assert.ok(hint);const next=oracleMove(l,s.pieces,hint.pole,hint.direction);
      assert.ok(next&&solve(l,next.pieces,l.budget-s.used-1));hints++;
    }
    assert.deepEqual(R.legal(s),options(l,s.pieces));
    for(let pole=-1;pole<=l.poles.length;pole++)for(const direction of ["pull","push","bad"]){
      const expected=oracleMove(l,s.pieces,pole,direction),out=R.act(s,pole,direction);
      assert.deepEqual(R.pulse(s,pole,direction),expected);
      if(!expected){assert.strictEqual(out.state,s);assert.equal(out.reason,"blocked");refusals++;continue;}
      const used=s.used+1,done=key(expected.pieces)===key(sort(l.targets));
      const status=done?"won":used>=l.budget||options(l,expected.pieces).length===0?"lost":"playing";
      assert.deepEqual(out,{state:{level:i,pieces:expected.pieces,used,status},reason:"moved",moves:expected.moves});
      assert.equal(new Set(out.state.pieces).size,s.pieces.length);
      assert.ok(out.state.pieces.every(x=>x>=0&&x<25&&!l.walls.includes(x)&&!l.poles.some(p=>p.cell===x)));
      transitions++;if(out.moves.length>1)multiple++;queue.push(out.state);
    }
    assert.equal(JSON.stringify(s),before);
  }
  assert.ok(won&&lost,"both outcomes reachable at level "+i);
  console.log("Atelier",i+1,"minimum",solution.length,"états",seen.size,"victoires",won,"défaites",lost);
}
assert.throws(()=>R.start(-1),RangeError);assert.throws(()=>R.start(6),RangeError);
console.log({states,transitions,refusals,multiple,wins,losses,hints,fields});
