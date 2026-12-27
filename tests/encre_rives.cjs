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
