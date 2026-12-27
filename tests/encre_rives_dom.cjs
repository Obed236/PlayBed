const assert=require("node:assert/strict");
const vm=require("node:vm");
const fs=require("node:fs");
const path=require("node:path");
let focus;
class Element{
  children=[];
  classList=new Set();
  setAttribute(n,v){this[n]=v;}
  append(...items){this.children.push(...items);}
  replaceChildren(...items){this.children=items;}
  focus(){focus=this;}
  add(option){
    if(!this.children.length)this.value=option.value;
    this.append(option);
  }
  click(){assert.ok(!this.disabled&&!this.hidden);this.onclick();}
  querySelector(){return this.children.find(b=>!b.disabled);}
}
function ouvrir(slug){
  const lire=f=>fs.readFileSync(path.join(__dirname,"../studio/games",slug,f),"utf8");
  const elements={};
  for(const [,id] of lire("index.html").matchAll(/id="([^"]+)"/g))elements[id]=new Element();
  if(elements.mode)elements.mode.value="solo";
  const delais=[];
  const contexte=vm.createContext({
    document:{
      getElementById:id=>elements[id]||elements.points.children.find(b=>b.id===id),
      createElement:()=>new Element(),
      createElementNS:()=>new Element()
    },
    Option:class{constructor(n,v){this.value=String(v);}},
    setTimeout:fn=>delais.push(fn)
  });
  for(const fichier of ["rules.js","game.js"])vm.runInContext(lire(fichier),contexte);
  return {...elements,delais};
}
const e=ouvrir("encre-vagabonde");
for(let n=0;n<8;n++){
  assert.equal(e.dessin.value,String(n));
  const taille=e.traits.children.length;
  for(let i=0;i<taille;i++){
    e.aide.click();
    e.points.children.find(b=>b.classList.has("indice")).click();
  }
  assert.match(e.etat.textContent,/terminé/);
  assert.equal(focus,n===7?e.reset:e.suite);
  e.retour.click();
  e.suite.onclick();
  assert.equal(Number(e.dessin.value),n);
  e.aide.click();
  e.points.children.find(b=>b.classList.has("indice")).click();
  if(n<7)e.suite.click();
}
const d=ouvrir("duel-des-deux-rives");
d.g.click();
assert.ok(d.d.disabled);
d.reset.click();
d.delais.shift()();
assert.equal(d.journal.children.length,0);
for(let i=0;i<6;i++){
  d.d.click();
  d.delais.shift()();
}
assert.equal(focus,d.reset);
assert.equal(d.journal.children.length,12);
d.mode.value="duo";
d.mode.onchange();
d.inverse.click();
d.g.click();
d.d.click();
assert.ok(d.inverse.disabled);
for(let i=0;i<10;i++)d.g.click();
d.g.onclick();
assert.equal(d.journal.children.length,12);
d.reset.click();
assert.match(d.etat.textContent,/Joueur 2/);
console.log("8 tracés guidés, annulations, robot, relance et duo réussis");
