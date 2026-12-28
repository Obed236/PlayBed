const assert=require("node:assert/strict");
const vm=require("node:vm");
const fs=require("node:fs");
const path=require("node:path");
let focus,body;
class Element{
  children=[];
  _disabled=false;
  get disabled(){return this._disabled;}
  set disabled(value){this._disabled=value;if(value&&focus===this)focus=body;}
  classList=new Set();
  setAttribute(n,v){this[n]=v;}
  append(...items){this.children.push(...items);}
  replaceChildren(...items){this.children=items;}
  focus(){focus=this;}
  add(option){
    if(!this.children.length)this.value=option.value;
    this.append(option);
  }
  click(){assert.ok(!this.disabled&&!this.hidden);this.focus();this.onclick();}
  querySelector(){return this.children.find(b=>!b.disabled);}
}
function ouvrir(slug,rangee=false){
  const lire=f=>fs.readFileSync(path.join(__dirname,"../studio/games",slug,f),"utf8");
  const elements={};
  body=new Element();focus=body;
  for(const [,id] of lire("index.html").matchAll(/id="([^"]+)"/g))elements[id]=new Element();
  if(elements.mode)elements.mode.value="solo";
  const delais=[];
  const contexte=vm.createContext({
    document:{
      getElementById:id=>elements[id]||elements.points.children.find(b=>b.id===id),
      body,get activeElement(){return focus;},
      createElement:()=>new Element(),
      createElementNS:()=>new Element()
    },
    Option:class{constructor(n,v){this.value=String(v);}},
    setTimeout:fn=>delais.push(fn)
  });
  vm.runInContext(rangee?"Math.random=()=>.999999":"let qaSeed=123;Math.random=()=>((qaSeed=qaSeed*16807%2147483647)/2147483647)",contexte);
  for(const fichier of ["rules.js","game.js"])vm.runInContext(lire(fichier),contexte);
  return {...elements,delais};
}
const e=ouvrir("encre-vagabonde");
const encreRules=require("../studio/games/encre-vagabonde/rules.js");
const letter=id=>String.fromCharCode(65+id);
const expectedTraits=(plan,used=[])=>plan.liens.filter(([a,b])=>!used.some(([x,y])=>a===x&&b===y||a===y&&b===x)).map(([a,b])=>letter(a)+" vers "+letter(b));
const traitList=game=>game['trait-list'].children.map(li=>li.textContent);
for(let n=0;n<8;n++){
  assert.equal(e.dessin.value,String(n));
  const taille=e.traits.children.length, plan=encreRules.plan(n), used=[];
  let position=plan.depart;
  assert.deepEqual(traitList(e),expectedTraits(plan));
  assert.match(e['trait-position'].textContent,new RegExp('Départ : '+letter(plan.depart)+'. Arrivée : '+letter(plan.arrivee)));
  for(let i=0;i<taille;i++){
    e.aide.click();
    const b=e.points.children.find(b=>b.classList.has("indice")), target=Number(b.id.slice(5));
    b.click();used.push([position,target]);position=target;
    assert.deepEqual(traitList(e),expectedTraits(plan,used));
    assert.ok(e['trait-position'].textContent.includes('Position actuelle : '+letter(target)));
  }
  assert.equal(e['trait-empty'].hidden,false);
  assert.match(e.etat.textContent,/terminé/);
  assert.equal(focus,n===7?e.reset:e.suite);
  const terminal=e.etat.textContent;e.aide.onclick();assert.equal(e.etat.textContent,terminal);
  e.retour.click();
  assert.equal(traitList(e).length,1);assert.equal(e["trait-empty"].hidden,true);
  e.suite.onclick();
  assert.equal(Number(e.dessin.value),n);
  e.aide.click();
  e.points.children.find(b=>b.classList.has("indice")).click();
  if(n<7)e.suite.click();
}
const impasse=ouvrir("encre-vagabonde");
impasse.points.children.find(b=>b.id==="point2").click();
assert.match(impasse.etat.textContent,/Impasse/);assert.equal(traitList(impasse).length,5);
assert.equal(focus,impasse.retour);impasse.retour.click();assert.equal(traitList(impasse).length,6);
const undoFocus=ouvrir("encre-vagabonde");
undoFocus.points.children.find(b=>!b.disabled).click();undoFocus.retour.click();
assert.ok(undoFocus.retour.disabled);assert.equal(focus,undoFocus.points.children.find(b=>!b.disabled));
const d=ouvrir("duel-des-deux-rives");
const initialFile=()=>d.file.children.map(b=>b.textContent);
const initial=initialFile();
d.g.click();
assert.ok(d.d.disabled);
d.nouveau.click();
d.delais.shift()();
assert.equal(d.journal.children.length,0);
assert.notDeepEqual(initialFile(),initial,"restart before terminal creates a new file");
for(let i=0;i<6;i++){
  d.d.click();
  const external=new Element();
  if(i===2)d.mode.focus();
  else if(i===5)external.focus();
  d.delais.shift()();
  if(i===2)assert.equal(focus,d.mode,"bot must preserve Mode");
  else if(i===5)assert.equal(focus,external,"terminal bot must preserve external rules focus");
  else assert.equal(focus,d.d,"restore user's last side after bot");
}
assert.ok(!d.reset.disabled);
assert.equal(d.journal.children.length,12);
d.mode.value="duo";
d.mode.onchange();
const duelFile=initialFile();
d.inverse.click();
d.g.click();
d.d.click();
assert.ok(d.inverse.disabled);
for(let i=0;i<10;i++)d.g.click();
d.g.onclick();
assert.equal(d.journal.children.length,12);
d.reset.click();
assert.match(d.etat.textContent,/Joueur 2/);
assert.deepEqual(initialFile(),duelFile,"same file, reversed starter");
for(let i=0;i<12;i++)d.g.click();
assert.equal(focus,d.reset);
d.reset.click();assert.match(d.etat.textContent,/Joueur 1/);assert.deepEqual(initialFile(),duelFile);
d.nouveau.click();assert.notDeepEqual(initialFile(),duelFile,"deliberate new game before terminal");
assert.ok(d.reset.disabled);d.reset.onclick();assert.ok(d.reset.disabled,"stale rematch cannot restart a live game");
console.log("8 tracés guidés, annulations, robot, relance et duo réussis");

for(const [inversion,verdict] of [[-1,/Égalité/],[0,/Joueur 2 gagne/],[1,/Joueur 1 gagne/]]){
  const game=ouvrir("duel-des-deux-rives",true);
  game.mode.value="duo";game.mode.onchange();
  for(let i=0;i<12;i++){
    if(i===inversion)game.inverse.click();
    game.g.click();
  }
  assert.match(game.etat.textContent,verdict);
  assert.equal(focus,game.reset);assert.ok(game.actions.hidden);
}
console.log("Duel UI : égalité et deux victoires explicites, Revanche focalisée.");
