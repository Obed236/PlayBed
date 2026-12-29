(function(root){
"use strict";
const levels=[{"title":"Petite archive","rows":2,"cols":3,"cells":[0,1,1,1,0,0],"maximum":1},{"title":"Registre orange","rows":3,"cols":4,"cells":[0,1,1,2,1,2,0,2,2,1,0,0],"maximum":2},{"title":"Registre bleu","rows":3,"cols":4,"cells":[0,1,2,1,0,1,2,1,2,0,2,0],"maximum":2},{"title":"Salle des comptes","rows":4,"cols":5,"cells":[2,2,1,3,0,0,3,0,0,3,0,1,1,1,2,2,1,3,3,2],"maximum":3},{"title":"Double inventaire","rows":4,"cols":5,"cells":[2,2,3,1,0,0,1,3,3,2,2,1,3,0,1,1,3,2,0,0],"maximum":3},{"title":"Grand registre","rows":5,"cols":6,"cells":[4,0,2,4,4,2,1,0,4,3,1,3,0,2,2,4,1,3,0,1,3,1,0,3,2,1,0,3,4,2],"maximum":4}];
const integer=(x,l)=>Number.isInteger(x)&&x>=0&&x<l.cells.length;
const type=(l,a,b)=>[l.cells[a],l.cells[b]].sort((x,y)=>x-y).join("–");
function adjacent(l,a,b){return integer(a,l)&&integer(b,l)&&Math.abs(Math.floor(a/l.cols)-Math.floor(b/l.cols))+Math.abs(a%l.cols-b%l.cols)===1;}
function inventory(l){let keys=[];for(let a=0;a<=l.maximum;a++)for(let b=a;b<=l.maximum;b++)keys.push(a+"–"+b);return keys;}
function occupied(pairs){return new Set(pairs.flat());}
function valid(l,pairs){
 if(!Array.isArray(pairs)||Object.keys(pairs).length!==pairs.length)return false;
 const seen=new Set(),used=new Set();
 for(const p of pairs){if(!Array.isArray(p)||p.length!==2||!adjacent(l,p[0],p[1])||seen.has(p[0])||seen.has(p[1]))return false;let k=type(l,...p);if(used.has(k)||!inventory(l).includes(k))return false;seen.add(p[0]);seen.add(p[1]);used.add(k);}
 return true;
}
function add(l,pairs,a,b){
 if(!valid(l,pairs)||!adjacent(l,a,b))return {ok:false,reason:"Choisis deux cases voisines.",pairs};
 const seen=occupied(pairs),k=type(l,a,b);
 if(seen.has(a)||seen.has(b))return {ok:false,reason:"Une case est déjà reliée.",pairs};
 if(pairs.some(p=>type(l,...p)===k))return {ok:false,reason:"Ce domino figure déjà dans le registre.",pairs};
 return {ok:true,pairs:[...pairs,[Math.min(a,b),Math.max(a,b)]]};
}
function complete(l,pairs){return valid(l,pairs)&&pairs.length===inventory(l).length&&pairs.length*2===l.cells.length;}
function solve(l,pairs=[],limit=2){
 if(!valid(l,pairs))return [];
 const used=new Set(pairs.map(p=>type(l,...p))),free=new Set(l.cells.map((_,i)=>i).filter(i=>!occupied(pairs).has(i))),out=[];
 function options(a){return [...free].filter(b=>adjacent(l,a,b)&&!used.has(type(l,a,b)));}
 function walk(current){if(out.length>=limit)return;if(!free.size){if(complete(l,current))out.push(current.map(p=>p.slice()));return;}
 let a=[...free].sort((a,b)=>options(a).length-options(b).length||a-b)[0];
 for(const b of options(a)){const k=type(l,a,b);free.delete(a);free.delete(b);used.add(k);walk([...current,[Math.min(a,b),Math.max(a,b)]]);used.delete(k);free.add(a);free.add(b);}
 }
 walk(pairs.map(p=>p.slice())); return out;
}
function hint(l,pairs){const solution=solve(l,pairs,1)[0];if(!solution)return {undo:true};return {pair:solution[pairs.length]||null};}
const api={levels,type,adjacent,inventory,valid,add,complete,solve,hint};if(typeof module!=="undefined"&&module.exports)module.exports=api;else root.DominosRules=api;
})(typeof globalThis!=="undefined"?globalThis:this);
