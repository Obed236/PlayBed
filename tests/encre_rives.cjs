const assert=require("node:assert/strict");
const encre=require("../studio/games/encre-vagabonde/rules.js");
const duel=require("../studio/games/duel-des-deux-rives/rules.js");
let essais=0;
for(let n=0;n<8;n++){
  const p=encre.plan(n);
  assert.equal(new Set(p.liens.map(String)).size,p.liens.length);
  const c=[p.depart];
  assert.equal(encre.tracer(p,c,-1),null);
  for(let i=0;i<p.liens.length;i++){
    const a=encre.indice(p,c);
    const suite=encre.tracer(p,c,a);
    assert.ok(suite);
    assert.equal(encre.tracer(p,suite,c.at(-1)),null);
    c.push(a);
  }
  assert.equal(c.at(-1),p.arrivee);
  assert.equal(encre.indice(p,c),null);
  if(n<4){
    function explore(chemin){
      essais++;
      const choix=encre.disponibles(p,chemin);
      const gagnants=choix.filter(v=>explore([...chemin,v]));
      assert.equal(encre.indice(p,chemin),gagnants[0]??null);
      return gagnants.length>0||chemin.length===p.liens.length+1;
    }
    assert.ok(explore([p.depart]));
  }
}
// Oracle indépendant par exploration exhaustive des prises possibles.
function oracle(file,a,b){
  if(!file.length)return 0;
  let meilleur=-Infinity;
  for(const fin of [0,file.length-1]){
    const reste=file.filter((_,i)=>i!==fin);
    meilleur=Math.max(meilleur,file[fin]-oracle(reste,b,a));
    if(a)meilleur=Math.max(meilleur,-file[fin]-oracle(reste,b,false));
  }
  return meilleur;
}
let graine=412;
const alea=()=> (graine=16807*graine%2147483647)/2147483647;
for(let i=0;i<100;i++){
  let e=duel.depart(alea);
  const cible=duel.meilleur(e).ecart;
  assert.equal(duel.jouer(e,"x"),null);
  for(let j=12;j;j--){
    const action=duel.meilleur(e);
    if(j<=6)assert.equal(action.ecart,oracle(e.file,e.jetons[e.tour],e.jetons[1-e.tour]));
    const ancien=e;
    e=duel.jouer(e,action.cote,action.inverser);
    assert.equal(ancien.file.length,j);
    assert.equal(e.file.length,j-1);
    if(!e.jetons[e.tour])assert.equal(duel.jouer(e,"g",true),null);
  }
  assert.equal(e.scores[0]-e.scores[1],cible);
  assert.equal(duel.meilleur(e),null);
  assert.equal(duel.jouer(e,"d"),null);
}
console.log("8 tracés résolus,",essais,"chemins vérifiés, 100 duels terminés.");

// Even total, three actual terminal outcomes with the same initial stock.
{
  const fresh=()=>duel.depart(()=>.999999);
  const initial=fresh();
  assert.ok(initial.file.reduce((a,b)=>a+b,0)%2===0);
  assert.deepEqual(initial.file,[2,3,5,7,9,12,-2,-4,-6,-8,-10,-12]);
  const outcome=(invertedTurn)=>{
    let e=fresh();
    for(let i=0;i<12;i++)e=duel.jouer(e,"g",i===invertedTurn);
    assert.equal(e.file.length,0);return e.scores;
  };
  assert.deepEqual(outcome(-1),[-2,-2]);
  assert.deepEqual(outcome(0),[-6,-2]);
  assert.deepEqual(outcome(1),[-2,-8]);
}

// Independent interval dynamic-programming oracle on all subintervals,
// inversion availability and either active player. Paired optimal games
// on the same initial file reverse the score difference, not the rules.
let intervalStates=0,legalMoves=0,refusedMoves=0;
for(let sample=0;sample<32;sample++){
  const file=duel.depart(alea).file,cache=new Map();
  function value(l,r,a,b){
    if(l>r)return 0;
    const k=[l,r,a,b].join(",");if(cache.has(k))return cache.get(k);
    let score=Math.max(file[l]-value(l+1,r,b,a),file[r]-value(l,r-1,b,a));
    if(a)score=Math.max(score,-file[l]-value(l+1,r,b,false),-file[r]-value(l,r-1,b,false));
    cache.set(k,score);return score;
  }
  for(let l=0;l<12;l++)for(let r=l;r<12;r++)for(const a of [false,true])for(const b of [false,true])for(const tour of [0,1]){
    const e={file:file.slice(l,r+1),scores:[13,-7],jetons:tour?[b,a]:[a,b],tour};
    const before=JSON.stringify(e),optimal=value(l,r,a,b),action=duel.meilleur(e);
    assert.equal(action.ecart,optimal);assert.equal(JSON.stringify(e),before);
    const q=duel.jouer(e,action.cote,action.inverser);assert.ok(q);
    const gain=q.scores[tour]-e.scores[tour],left=action.cote==="g"?l+1:l,right=action.cote==="d"?r-1:r;
    assert.equal(gain-value(left,right,b,a&&!action.inverser),optimal);intervalStates++;
    for(const side of ["g","d","invalid"])for(const invert of [true,false,1]){
      const next=duel.jouer(e,side,invert);
      if(side==="invalid"||typeof invert!=="boolean"||(invert&&!a)){assert.equal(next,null);refusedMoves++;continue;}
      const scores=e.scores.slice(),tokens=e.jetons.slice();
      scores[tour]+=(side==="g"?file[l]:file[r])*(invert?-1:1);
      if(invert)tokens[tour]=false;
      assert.deepEqual(next,{file:side==="g"?e.file.slice(1):e.file.slice(0,-1),scores,jetons:tokens,tour:1-tour});legalMoves++;
    }
  }
  const both=[0,1].map(tour=>{
    let e={file:file.slice(),scores:[0,0],jetons:[true,true],tour};
    while(e.file.length){const action=duel.meilleur(e);e=duel.jouer(e,action.cote,action.inverser);}
    return e.scores[0]-e.scores[1];
  });
  assert.equal(both[0]+both[1],0);
}
console.log("Duel oracle indépendant :",intervalStates,"états,",legalMoves,"coups,",refusedMoves,"refus, trois résultats, revanche inversée.");

// Independent Euler edge-bitset oracle for every reachable compressed state
// of all eight motifs, including dead ends and every hint.
let traceStates=0,traceMoves=0,traceRefus=0,traceDead=0;
for(let n=0;n<8;n++){
  const p=encre.plan(n),original=[...encre.motifs[n][2]].map(x=>parseInt(x,16));
  const edges=original.slice(1).map((b,i)=>[original[i],b]),incident=Array.from({length:p.taille*p.taille},()=>[]);
  edges.forEach(([a,b],i)=>{incident[a].push([b,i]);incident[b].push([a,i]);});
  const goal=(1<<edges.length)-1,memo=new Map(),seen=new Set();
  function win(h,m){
    const k=h+":"+m;if(m===goal)return h===p.arrivee;
    if(memo.has(k))return memo.get(k);
    const yes=incident[h].some(([v,i])=>!(m&(1<<i))&&win(v,m|(1<<i)));memo.set(k,yes);return yes;
  }
  function visit(h,m,path){
    const k=h+":"+m;if(seen.has(k))return;seen.add(k);traceStates++;
    const choices=incident[h].filter(([v,i])=>!(m&(1<<i)));
    assert.deepEqual([...encre.disponibles(p,path)].sort((a,b)=>a-b),choices.map(x=>x[0]).sort((a,b)=>a-b));
    const good=choices.filter(([v,i])=>win(v,m|(1<<i))).map(x=>x[0]),hint=encre.indice(p,path);
    if(good.length)assert.ok(good.includes(hint));else{assert.equal(hint,null);if(m!==goal)traceDead++;}
    for(let v=-1;v<=incident.length;v++){
      if(choices.some(x=>x[0]===v)){assert.deepEqual(encre.tracer(p,path,v),[...path,v]);traceMoves++;}
      else{assert.equal(encre.tracer(p,path,v),null);traceRefus++;}
    }
    if(m===goal)assert.equal(h,p.arrivee);
    for(const [v,i] of choices)visit(v,m|(1<<i),[...path,v]);
  }
  assert.ok(win(p.depart,0));visit(p.depart,0,[p.depart]);
}
console.log("Encre oracle indépendant :",traceStates,"états,",traceMoves,"coups,",traceRefus,"refus,",traceDead,"impasses.");
