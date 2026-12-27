const assert=require("node:assert/strict");
const {sommets,avancer,rouler,depart}=require("../studio/games/le-de-des-cimes/rules.js");
const {cartes,conflits,echanger}=require("../studio/games/fils-de-minuit/rules.js");
for(const carte of cartes){
  let ordre=carte.slice();
  assert.ok(conflits(ordre).total>0);
  assert.equal(echanger(ordre,0,1),null);
  for(let i=1;i<ordre.length;i++){
    if(ordre[i]!==i)ordre=echanger(ordre,i,ordre.indexOf(i));
  }
  assert.equal(conflits(ordre).total,0);
  assert.equal(conflits([0,...ordre.slice(1).reverse()]).total,0);
}
for(const carte of sommets){
  const file=[[depart(),""]], vus=new Set();
  let solution=null;
  for(const [p,chemin] of file){
    if(carte[p.y][p.x]==="F"){solution=chemin;break;}
    const cle=JSON.stringify(p);
    if(vus.has(cle))continue;
    vus.add(cle);
    for(const dir of "NSEO"){
      const inverse={N:"S",S:"N",E:"O",O:"E"}[dir];
      assert.deepEqual(rouler(rouler(p.faces,dir),inverse),p.faces);
      const q=avancer(carte,p,dir);
      if(q)file.push([q,chemin+dir]);
    }
  }
  console.log(solution);
  assert.ok(solution);
}
