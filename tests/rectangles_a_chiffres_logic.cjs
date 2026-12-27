'use strict';
const assert=require('node:assert/strict'),R=require('../studio/games/rectangles-a-chiffres/rules.js');
// Independent oracle: generate by origin and dimensions, use BigInt bitsets and
// branch by first uncovered cell, not gameplay corner enumeration or hint code.
let pairChecks=0,states=0,moves=0,refused=0,dead=0,wins=0,hints=0;
for(const l of R.LEVELS){
  const n=l.size,goal=(1n<<BigInt(n*n))-1n,all=[];
  for(let y=0;y<n;y++)for(let x=0;x<n;x++)for(let h=1;y+h<=n;h++)for(let w=1;x+w<=n;w++){
    const found=l.clues.filter(([p])=>Math.floor(p/n)>=y&&Math.floor(p/n)<y+h&&p%n>=x&&p%n<x+w);
    if(found.length!==1||found[0][1]!==h*w)continue;
    const cells=[];let mask=0n;for(let r=y;r<y+h;r++)for(let c=x;c<x+w;c++){const p=r*n+c;cells.push(p);mask|=1n<<BigInt(p);}
    all.push({a:y*n+x,b:(y+h-1)*n+x+w-1,cells,clue:found[0][0],mask});
  }
  function exact(mask){if(mask===goal)return [[]];let p=0;while(mask&(1n<<BigInt(p)))p++;let answers=[];for(const rect of all)if(rect.cells.includes(p)&&!(mask&rect.mask))for(const suffix of exact(mask|rect.mask))answers.push([rect,...suffix]);return answers;}
  const answers=exact(0n);assert.equal(answers.length,1,l.name);assert.equal(l.clues.reduce((s,p)=>s+p[1],0),n*n);
  for(let a=0;a<n*n;a++)for(let b=0;b<n*n;b++){
    const y=Math.min(Math.floor(a/n),Math.floor(b/n)),x=Math.min(a%n,b%n),Y=Math.max(Math.floor(a/n),Math.floor(b/n)),X=Math.max(a%n,b%n),expected=all.find(p=>p.a===y*n+x&&p.b===Y*n+X);
    const got=R.examine(l,[],a,b);assert.equal(got.ok,!!expected);if(expected)assert.deepEqual(got.rect.cells,expected.cells);pairChecks++;
  }
  const seen=new Set(),pending=[{state:R.initial(),mask:0n}];let localDead=0;
  while(pending.length){const {state,mask}=pending.pop();const key=state.placed.map(p=>p.a+':'+p.b).sort().join(',');if(seen.has(key))continue;seen.add(key);states++;
    assert.equal(state.status,mask===goal?'won':'playing');const possible=exact(mask),h=R.solution(l,state.placed);assert.equal(h===null,possible.length===0);hints++;
    if(!possible.length){dead++;localDead++;}if(mask===goal){wins++;assert.deepEqual(h,[]);}
    for(const rect of all){const got=R.place(l,state,rect.b,rect.a),legal=mask!==goal&&!(mask&rect.mask);assert.equal(got.ok,legal);if(legal){moves++;assert.deepEqual(R.undo(got.state),state);pending.push({state:got.state,mask:mask|rect.mask});}else{refused++;assert.equal(got.state,state);}}
  }
  assert.ok(localDead>0);assert.equal(R.examine(l,[],-1,0).ok,false);assert.equal(R.examine(l,[],0,1.1).ok,false);
  console.log(l.name, 'unique', all.length,'rectangles candidats',seen.size,'états',localDead,'impasses', JSON.stringify(answers[0].map(p=>[p.a,p.b])));
}
assert.equal(wins,6);console.log(JSON.stringify({pairChecks,states,moves,refused,dead,wins,hints}));
