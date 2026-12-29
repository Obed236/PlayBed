const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs'),path=require('node:path');const R=require('../studio/games/boucle-du-robot/rules.js');const document={activeElement:null,handlers:{},elements:{}};
class Element{constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.dataset={};this.attributes={};this.listeners={};this.textContent='';this.value='';this._hidden=false;this._disabled=false;this.className='';}set hidden(v){this._hidden=Boolean(v);if(v&&document.activeElement===this)document.activeElement=document.elements.body;}get hidden(){return this._hidden;}set disabled(v){this._disabled=Boolean(v);if(v&&document.activeElement===this)document.activeElement=document.elements.body;}get disabled(){return this._disabled;}append(...xs){this.children.push(...xs);}replaceChildren(){if(this.children.some(x=>x.contains(document.activeElement)))document.activeElement=document.elements.body;this.children=[];}contains(x){return this===x||this.children.some(c=>c.contains(x));}addEventListener(k,f){this.listeners[k]=f;}setAttribute(k,v){this.attributes[k]=String(v);}focus(){if(!this.disabled&&!this.hidden)document.activeElement=this;}click(){if(!this.disabled&&!this.hidden){this.focus();this.listeners.click?.();}}}
for(const id of ['body', 'board', 'program', 'progress', 'progress-bar', 'map-text', 'position-text', 'result-text', 'path-text', 'program-text', 'N', 'E', 'S', 'O', 'check', 'primary-slot', 'hint', 'undo', 'next', 'reset', 'info', 'level'])document.elements[id]=new Element(id==='level'?'select':['N', 'E', 'S', 'O', 'check', 'hint', 'undo', 'next', 'reset'].includes(id)?'button':'div');document.activeElement=document.elements.body;document.getElementById=id=>document.elements[id];document.createElement=tag=>new Element(tag);document.addEventListener=(k,f)=>{document.handlers[k]=f;};const $=id=>document.elements[id];vm.runInNewContext(fs.readFileSync(path.join(__dirname,'../studio/games/boucle-du-robot/game.js'),'utf8'),{window:{BoucleRobotRules:R},document});
function key(target,options={}){const e={key:'z',ctrlKey:true,metaKey:false,shiftKey:false,altKey:false,target,prevented:false,preventDefault(){this.prevented=true;},...options};document.handlers.keydown(e);return e.prevented;}
let checks=0;for(let i=0;i<R.LEVELS.length;i++){$('level').value=String(i);$('level').listeners.change();const l=R.LEVELS[i],s=R.solve(l)[0];assert.equal($('board').children.length,l.size*l.size);assert($('undo').disabled);assert($('check').disabled);assert(!key($('N')));checks+=4;for(const d of s){assert(!$(d).disabled);$(d).click();checks++;}assert.equal(document.activeElement,$('check'));assert(!$('check').disabled);checks+=2;const before=$('program').children.map(x=>x.textContent);$('hint').click();assert.deepEqual($('program').children.map(x=>x.textContent),before);checks++;$('check').click();assert.equal($('info').dataset.outcome,'won');assert.equal(document.activeElement,i===R.LEVELS.length-1?$('reset'):$('next'));checks+=2;assert(!key($('level')));assert(!key(document.activeElement,{shiftKey:true}));assert(!key(document.activeElement,{altKey:true}));checks+=3;assert(key(document.activeElement));assert.equal(document.activeElement,$('N'));assert($('check').disabled);checks+=3;$(s.at(-1)).click();$('check').click();assert.equal($('info').dataset.outcome,'won');checks++;if(i<R.LEVELS.length-1){$('next').click();assert.equal($('level').value,String(i+1));assert.equal(document.activeElement,$('level'));checks+=2;}else{$('reset').click();assert($('program').children.every(e=>e.textContent==='?'));assert.equal(document.activeElement,$('level'));checks+=2;}}
const names={N:'Nord',E:'Est',S:'Sud',O:'Ouest'},coord=p=>'ligne '+(p[0]+1)+', colonne '+(p[1]+1);
function textList(id){return $(id).children.map(e=>{assert.equal(e.tagName,'LI');checks++;return e.textContent;});}
function eq(a,b){assert.deepEqual(a,b);checks++;}
function has(a,b){assert(a.includes(b));checks++;}
function assertNoPath(l){eq($('path-text').children.length,0);eq($('result-text').textContent,'Aucun parcours exécuté pour ce programme.');has($('position-text').textContent,coord(l.start));has($('position-text').textContent,'Balises atteintes : 0 sur '+l.beacons.length);}
for(let i=0;i<R.LEVELS.length;i++){
 $('level').value=String(i);$('level').listeners.change();
 const l=R.LEVELS[i],sol=R.solve(l)[0];
 has($('map-text').textContent,'Grille '+l.size+' par '+l.size);
 has($('map-text').textContent,'Départ : '+coord(l.start));
 has($('map-text').textContent,'Arrivée : '+coord(l.goal));
 eq($('map-text').textContent.split('Balises à visiter dans cet ordre : ')[1].split('. Obstacles : ')[0],l.beacons.map((p,j)=>'B'+(j+1)+' : '+coord(p)).join(' ; '));
 eq($('map-text').textContent.split('Obstacles : ')[1],l.walls.map(coord).join(' ; ')+'.');
 eq(textList('program-text'),Array(l.length).fill('Vide'));assertNoPath(l);
 // An arbitrary repeated direction that cannot be the unique solution.
 const wrong=Array(l.length).fill(['N','E','S','O'].find(d=>!sol.every(q=>q===d)));
 wrong.forEach(d=>$(d).click());
 eq(textList('program-text'),wrong.map(d=>names[d]));assertNoPath(l);$('check').click();
 const fail=R.run(l,wrong);eq(fail.won,false);eq($('info').dataset.outcome,'invalid');
 has($('info').textContent,coord(fail.path.at(-1)));has($('result-text').textContent,coord(fail.path.at(-1)));
 eq($('path-text').children.length,fail.path.length);
 fail.path.forEach((p,j)=>has(textList('path-text')[j],coord(p)));
 $('undo').click();eq(textList('program-text'),[...wrong.slice(0,-1).map(d=>names[d]),'Vide']);assertNoPath(l);
 $('reset').click();eq(textList('program-text'),Array(l.length).fill('Vide'));assertNoPath(l);
 sol.forEach((d,j)=>{$(d).click();eq(textList('program-text'),Array.from({length:l.length},(_,k)=>k<=j?names[sol[k]]:'Vide'));assertNoPath(l);});
 const before=textList('program-text');$('hint').click();eq(textList('program-text'),before);assertNoPath(l);
 $('check').click();const actual=R.run(l,sol);
 eq($('info').dataset.outcome,'won');has($('position-text').textContent,coord(l.goal));has($('result-text').textContent,'Parcours réussi.');has($('info').textContent,coord(l.goal));has($('info').textContent,'Balises atteintes : '+l.beacons.length+' sur '+l.beacons.length);
 eq($('path-text').children.length,actual.path.length);
 const readPath=textList('path-text');actual.path.forEach((p,j)=>has(readPath[j],coord(p)));
 eq(document.activeElement,i===R.LEVELS.length-1?$('reset'):$('next'));
 assert(key(document.activeElement));checks++;assertNoPath(l);
}
for(let i=0;i<R.LEVELS.length;i++){
 $('level').value=String(i);$('level').listeners.change();
 const l=R.LEVELS[i],sol=R.solve(l)[0];
 eq($('check').hidden,false);eq($('check').disabled,true);eq($('next').hidden,true);eq($('primary-slot').hidden,false);
 sol.forEach(d=>$(d).click());
 eq($('check').disabled,false);eq($('check').hidden,false);eq(document.activeElement,$('check'));
 $('check').click();eq($('check').hidden,true);eq($('check').disabled,true);
 eq($('next').hidden,i===R.LEVELS.length-1);eq($('primary-slot').hidden,i===R.LEVELS.length-1);
 eq(document.activeElement,i===R.LEVELS.length-1?$('reset'):$('next'));
 assert(key(document.activeElement));checks++;
 eq($('check').hidden,false);eq($('check').disabled,true);eq($('primary-slot').hidden,false);eq($('next').hidden,true);eq(document.activeElement,$('N'));
 $(sol.at(-1)).click();eq(document.activeElement,$('check'));$('check').click();eq($('check').hidden,true);
 if(i<R.LEVELS.length-1){$('next').click();eq($('check').hidden,false);eq($('primary-slot').hidden,false);eq(document.activeElement,$('level'));}
 else{$('reset').click();eq($('check').hidden,false);eq($('primary-slot').hidden,false);eq(document.activeElement,$('level'));}
}
console.log('DOM: '+checks+' assertions; six victoires, annulations et rejeux, repères, commandes et parcours textuels, CTA exclusifs.');
