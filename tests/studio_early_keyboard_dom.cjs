"use strict";
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path'),assert=require('node:assert/strict');
const root=path.join(__dirname,'../studio/games');
// Actual game handlers with a minimal focus-aware DOM. This deliberately
// models focus loss on disabled controls, not an actual browser/AT session.
function open(slug){
 const read=name=>fs.readFileSync(path.join(root,slug,name),'utf8');let focus;
 class Element{
  constructor(){this.children=[];this.dataset={};this.attributes={};this.handlers={};this._disabled=false;this._hidden=false;this.classList={add(){},remove(){},toggle(){}};this.selectedIndex=0;this.nodes={};this.tagName='BUTTON';}
  get disabled(){return this._disabled;}set disabled(v){this._disabled=v;if(v&&focus===this)focus=body;}
  get hidden(){return this._hidden;}set hidden(v){this._hidden=v;if(v&&focus===this)focus=body;}
  setAttribute(n,v){this.attributes[n]=String(v);}
  removeAttribute(n){delete this.attributes[n];}
  append(...x){this.children.push(...x);}
  replaceChildren(...x){this.children=x;}
  add(x){this.children.push(x);}
  addEventListener(type,fn){this.handlers[type]=fn;}
  focus(options){if(!this.disabled&&!this.hidden){focus=this;this.focusOptions=options;}}
  click(detail=1){assert(!this.disabled&&!this.hidden);this.focus();(this.onclick??this.handlers.click)?.({detail,target:this});}
  querySelector(sel){if(sel==='[aria-pressed="true"]')return this.children.find(x=>x.attributes['aria-pressed']==='true');return this.nodes[sel]??(this.nodes[sel]=new Element());}
  closest(sel){if(sel==='.score-card')return this.nodes.parent??(this.nodes.parent=new Element());return sel.split(',').includes(this.tagName.toLowerCase())?this:null;}
  getAnimations(){return [];}
  getContext(){return new Proxy({}, {get(target,key){return target[key]??(key==='createLinearGradient'?()=>({addColorStop(){}}):()=>{});}});}
 }
 const body=new Element();body.tagName='BODY';focus=body;
 const elements=Object.fromEntries([...read('index.html').matchAll(/id="([^"]+)"/g)].map(([,id])=>[id,new Element()]));
 const moves=['ArrowLeft','ArrowUp','ArrowDown','ArrowRight'].map(dir=>{const b=new Element();b.dataset.dir=dir;return b;});
 const document={body,get activeElement(){return focus;},getElementById:id=>elements[id],createElement:()=>new Element(),querySelectorAll:()=>moves,addEventListener(type,fn){this[type]=fn;}};
 const context=vm.createContext({document,HTMLButtonElement:Element,Option:class{},matchMedia:()=>({matches:true,addEventListener(){}}),performance:{now:()=>0},requestAnimationFrame:()=>1,cancelAnimationFrame(){},setTimeout(){},clearTimeout(){}});context.window=context;
 for(const name of ['rules.js','game.js'])if(fs.existsSync(path.join(root,slug,name)))vm.runInContext(read(name),context,{filename:name});
 const key=(value,target=focus,extra={})=>{let prevented=false;document.keydown?.({key:value,target,preventDefault(){prevented=true;},...extra});return prevented;};
 const summary=new Element();summary.tagName='SUMMARY';
 return {elements,context,focused:()=>focus,body,document,key,summary};
}
const f=open('forge-des-marees'), F=f.elements, forgeA=F.lane0.querySelector('button'),forgeB=F.lane1.querySelector('button');
forgeA.click();forgeA.click();assert.equal(F.info.dataset.outcome,'overflow');assert.equal(f.focused(),F.undo);
F.reset.click();forgeA.click();F.undo.click();assert.equal(F.undo.disabled,true);assert.equal(f.focused(),forgeA);
F.reset.click();for(const lane of 'ABBB')(lane==='A'?forgeA:forgeB).click();assert.equal(F.info.dataset.outcome,'playing');assert(forgeB.disabled);assert.equal(f.focused(),forgeA);forgeA.click();forgeA.click();assert.equal(F.info.dataset.outcome,'won');assert.equal(f.focused(),F.next);
F.level.selectedIndex=4;F.level.onchange();for(const lane of 'ABBBBAAAABAABB')(lane==='A'?forgeA:forgeB).click();assert.equal(F.info.dataset.outcome,'won');assert.equal(f.focused(),F.reset);
F.level.selectedIndex=0;F.level.onchange();f.summary.focus();assert.equal(f.key('a'),false);assert.equal(F.progress.textContent,'0 / 6');assert.equal(f.focused(),f.summary);f.body.focus();assert(f.key('a'));assert.equal(F.progress.textContent,'1 / 6');
console.log('Forge : focus forge disponible, Annuler/Suite/Recommencer, raccourcis et règles.');
const g=open('garde-des-caps'),G=g.elements;
G.hand.children[2].click(1);assert.equal(g.focused(),G.hand.children[2],'pointer selection preserves focus');
G.hand.children[2].click(0);assert.equal(g.focused(),G.coast.children[0],'keyboard selection focuses first open cap');assert.equal(G.coast.children[0].focusOptions,undefined,'keyboard focus must permit scroll');
G.coast.children[1].click(0);assert.equal(G.turn.textContent,'Tour 2 / 4');G.undo.click(0);assert.equal(G.undo.disabled,true);assert.equal(g.focused(),G.hand.children[2]);
G.coast.children[0].click(0);G.hand.children[1].click(0);assert.equal(g.focused(),G.coast.children[1],'skip occupied cape');
console.log('Garde : sélection native clavier/pointeur, cap libre, restauration après Annuler.');
const o=open('orbite-fugace'), O=o.elements;
O.action.click();O.pause.click();assert.equal(O.action.textContent,'Reprendre');assert.equal(O.pause.disabled,true);assert.equal(o.focused(),O.action);
O.action.click();const before=O.degrees.textContent;o.summary.focus();assert.equal(o.key('ArrowRight'),false);assert.equal(O.degrees.textContent,before);assert.equal(o.focused(),o.summary);
O.step.focus();assert.equal(o.key('ArrowRight'),true);assert.notEqual(O.degrees.textContent,before);assert.equal(o.focused(),O.step);assert.equal(o.key('ArrowRight',O.step,{ctrlKey:true}),false);
o.document.hidden=true;o.summary.focus();o.document.visibilitychange();assert.equal(O.action.textContent,'Reprendre');assert.equal(o.focused(),o.summary);
console.log('Orbite : focus Pause/Reprendre, pas à pas, raccourcis système et lecture des règles.');
const r=open('reflets-polaires'),R=r.elements;r.summary.focus();const start=R.count.textContent;assert.equal(r.key('ArrowUp'),false);assert.equal(R.count.textContent,start);assert.equal(r.focused(),r.summary);
R.reset.focus();for(const key of ['ArrowDown','ArrowDown','ArrowRight','ArrowUp'])assert(r.key(key));assert.equal(R.result.dataset.state,'won');assert.equal(r.focused(),R.next);const terminal=R.count.textContent;assert.equal(r.key('ArrowUp'),false);assert.equal(R.count.textContent,terminal);R.next.click();assert.equal(r.focused(),R.level);
console.log('Reflets : règles non interceptées, flèches actives sur jeu, terminal et reprise.');
