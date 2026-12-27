const assert = require("node:assert/strict");
const enquete = require("../studio/games/le-poids-du-doute/rules.js");
const vente = require("../studio/games/les-encheres-du-phare/rules.js");
for(let n=1;n<=9;n++){
  const e=enquete(n);
  e.placer(1);
  assert.equal(e.peser(),null);
  assert.equal(e.reste,2);
  [2,3,4,4,5,5,6,6].forEach(e.placer);
  const debut=[7,1,4][e.peser().cote];
  [debut,debut+1,debut+1].forEach(e.placer);
  const choix=debut+[2,0,1][e.peser().cote];
  assert.equal(e.peser(),null);
  assert.equal(e.accuser(choix),choix);
  assert.equal(e.accuser(n),null);
}
let graine=123;
const hasard=()=> (graine=graine*16807%2147483647)/2147483647;
for(let i=0;i<1000;i++){
  const v=vente(hasard);
  const depense=[0,0], points=[0,0];
  for(let t=0;t<9;t++){
    const [a,b]=v.joueurs;
    for(const x of [-1,0.5,a.solde+1,NaN]) assert.equal(v.jouer(x,0),null);
    assert.equal(v.jouer(0,b.solde+1),null);
    const m=Math.floor(hasard()*(a.solde+1)), r=v.robot();
    const attendu=m===r?v.priorite:Number(r>m);
    const resultat=v.jouer(m,r);
    assert.equal(resultat.gagnant,attendu);
    assert.equal(resultat.lot.type,(t+m+r)%3);
    assert.equal(v.priorite,1-attendu);
    depense[attendu]+=[m,r][attendu];
    points[attendu]+=resultat.lot.points;
    v.joueurs.forEach((j,k)=>{
      assert.equal(j.solde,18-depense[k]);
      assert.equal(j.score,points[k]+5*Math.min(...j.stock));
    });
  }
  assert.equal(v.jouer(0,0),null);
  assert.equal(v.robot(),null);
}
console.log("9 solutions et 1 000 ventes validées");

for(let a=0;a<3;a++){
  const v=vente(hasard);
  const r=v.jouer(a,3);
  assert.equal(r.gagnant,1);
  assert.equal(r.lot.type,a);
}
