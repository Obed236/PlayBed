"use strict";
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.join(__dirname, '../studio/games');

// Minimal DOM sufficient to execute the real reviewed UI handlers. Disabling
// or hiding a focused node models focus loss; this is not browser/AT evidence.
function open(slug) {
  const read = filename => fs.readFileSync(path.join(root, slug, filename), 'utf8');
  let focused;
  class Element {
    constructor() { this.children=[]; this.dataset={}; this.attributes={}; this.handlers={}; this._disabled=false;this._hidden=false; }
    get disabled() {return this._disabled;}
    set disabled(value) {this._disabled=value;if(value&&focused===this)focused=body;}
    get hidden() {return this._hidden;}
    set hidden(value) {this._hidden=value;if(value&&focused===this)focused=body;}
    setAttribute(key,value) {this.attributes[key]=String(value);if(key==='class')this.className=value;}
    append(...items) {this.children.push(...items);}
    replaceChildren(...items) {this.children=items;}
    addEventListener(event,fn){this.handlers[event]=fn;}
    focus(){if(!this.disabled&&!this.hidden)focused=this;}
    click(){assert.ok(!this.disabled&&!this.hidden);this.focus();(this.onclick||this.handlers.click)?.();}
    querySelector(selector){return this.children.find(e=>e.className===selector.slice(1));}
  }
  const body=new Element();focused=body;
  const elements=Object.fromEntries([...read('index.html').matchAll(/id="([^"]+)"/g)].map(([,id])=>[id,new Element()]));
  const canvas=new Element();canvas.getContext=()=>new Proxy({}, {get(target,key){return target[key]??(key==='createLinearGradient'?()=>({addColorStop(){}}):()=>{});}});
  const document={body,get activeElement(){return focused;},getElementById:id=>elements[id],createElement:()=>new Element(),createElementNS:()=>new Element(),querySelector:selector=>selector==='canvas'?canvas:undefined,addEventListener(){}};
  const context=vm.createContext({document,matchMedia:()=>({matches:true,addEventListener(){}}),requestAnimationFrame:()=>1,cancelAnimationFrame(){},clearTimeout(){},setTimeout(){},addEventListener(){}});
  context.window=context;
  for(const name of ['rules.js','game.js'])vm.runInContext(read(name),context,{filename:name});
  return {elements,context,focused:()=>focused};
}
const text=e=>e.children.map(n=>n.textContent);
const a=open('aiguillages-du-soir'), A=a.elements;
const rules=require('../studio/games/aiguillages-du-soir/rules.js');
for(const [i,scenario] of rules.scenarios.entries()){
  A.level.value=String(i);A.level.handlers.change();
  const name=id=>scenario.nodes.find(node=>node.id===id).label;
  const route=([from,to])=>name(from)+' vers '+name(to)+' : '+(Object.hasOwn(scenario.switches,from)?"choix d'aiguillage":"liaison fixe")+'.';
  assert.deepEqual(text(A['route-list']),scenario.edges.map(route));
  assert.deepEqual(text(A.departures),scenario.trains.map(t=>t.name+' : départ '+name(scenario.entry)+', créneau '+(t.spawn+1)+', destination '+name(t.destination)+'.'));
  const original=text(A['route-list']);A.start.click();A.advance.click();
  assert.deepEqual(text(A['route-list']),original,'information stable during movement');
  A.reset.click();assert.deepEqual(text(A['route-list']),original);
}
console.log('Aiguillages : voies fixes et choix complets, départs, destinations, changement de scénario, avance et reset.');
const v=open('vents-de-cuivre'),V=v.elements;
const maps=require('../studio/games/vents-de-cuivre/rules.js').cartes;
const paths=['21133222','113222223','1121333','1113323'];
const expected=(i,picked,won=false)=>[...maps[i].cibles.map(([x,h],k)=>'Lettre '+(k+1)+' : colonne '+x+', niveau '+h+' ('+(k<picked?'récupérée':'à récupérer')+')'),'Piste : colonne 12, niveau 1 ('+(won?'atteinte':'à atteindre après les deux lettres')+')'];
assert.deepEqual(text(V['objective-list']),expected(0,0));
V.b1.click();V.undo.click();assert.equal(v.focused(),V.b1,'undo last move restores a playable command');
V.b0.click();V.b0.click();assert.match(V.etat.textContent,/Courrier manqué/);assert.equal(v.focused(),V.undo);
V.undo.click();assert.doesNotMatch(V.etat.textContent,/Courrier manqué/);V.reset.click();
for(const [i,code] of paths.entries()){
  assert.deepEqual(text(V['objective-list']),expected(i,0));
  let s=require('../studio/games/vents-de-cuivre/rules.js').depart(maps[i]);
  for(const digit of code){V['b'+(Number(digit)-1)].click();s=require('../studio/games/vents-de-cuivre/rules.js').avancer(s,2-Number(digit));assert.deepEqual(text(V['objective-list']),expected(i,s.pris,s.fin==='Livraison réussie !'));}
  assert.equal(v.focused(),V.next);assert.match(V.etat.textContent,/Livraison réussie/);V.next.click();assert.equal(v.focused(),V.b1);
}
assert.deepEqual(text(V['objective-list']),expected(0,0));
console.log('Vents : quatre itinéraires et victoires, mise à jour des lettres, perte, annulation et focus terminal/reprise.');
