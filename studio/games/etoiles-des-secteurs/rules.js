(function(root){
"use strict";
const levels=[{"title":"Premier ciel","size":4,"regions":[2,0,0,0,2,0,0,0,1,1,1,3,1,1,1,3]},{"title":"Petits quartiers","size":5,"regions":[0,0,0,0,1,0,0,0,0,1,2,0,4,4,1,2,2,3,4,1,2,2,3,4,4]},{"title":"Boussole nocturne","size":5,"regions":[1,1,3,2,2,1,3,3,2,2,3,3,3,3,3,4,4,0,0,0,4,0,0,0,0]},{"title":"Mer d’étoiles","size":6,"regions":[2,2,0,4,4,4,2,0,0,4,4,4,0,0,0,0,4,4,0,0,0,0,4,1,5,0,0,0,4,1,5,5,3,3,3,1]},{"title":"Carte du crépuscule","size":6,"regions":[2,3,3,0,0,0,2,2,3,3,0,0,2,2,5,5,0,4,5,5,5,4,4,4,1,1,1,4,4,4,1,1,1,4,4,4]},{"title":"Grand observatoire","size":6,"regions":[1,1,0,0,4,4,1,2,0,0,0,4,1,2,2,3,3,5,1,2,3,3,3,5,3,3,3,3,5,5,3,3,3,3,5,5]}];
const index=(l,i)=>Number.isInteger(i)&&i>=0&&i<l.size*l.size;
const row=(l,i)=>Math.floor(i/l.size),col=(l,i)=>i%l.size;
function conflict(l,a,b){return a!==b&&(row(l,a)===row(l,b)||col(l,a)===col(l,b)||l.regions[a]===l.regions[b]||(Math.abs(row(l,a)-row(l,b))<=1&&Math.abs(col(l,a)-col(l,b))<=1));}
function valid(l,stars){return Array.isArray(stars)&&Object.keys(stars).length===stars.length&&stars.every(x=>index(l,x))&&new Set(stars).size===stars.length&&stars.every((x,i)=>stars.slice(i+1).every(y=>!conflict(l,x,y)));}
function toggle(l,stars,at){
 if(!valid(l,stars)||!index(l,at))return {ok:false,reason:"Case inconnue.",stars};
 if(stars.includes(at))return {ok:true,stars:stars.filter(x=>x!==at)};
 if(stars.some(x=>row(l,x)===row(l,at)))return {ok:false,reason:"Cette ligne contient déjà une étoile.",stars};
 if(stars.some(x=>col(l,x)===col(l,at)))return {ok:false,reason:"Cette colonne contient déjà une étoile.",stars};
 if(stars.some(x=>l.regions[x]===l.regions[at]))return {ok:false,reason:"Ce secteur contient déjà une étoile.",stars};
 if(stars.some(x=>conflict(l,x,at)))return {ok:false,reason:"Deux étoiles se toucheraient en diagonale.",stars};
 return {ok:true,stars:[...stars,at]};
}
function complete(l,stars){return valid(l,stars)&&stars.length===l.size;}
function solve(l,stars=[],limit=2){
 if(!valid(l,stars))return [];
 const out=[],byRow=new Map(stars.map(x=>[row(l,x),x]));
 function visit(r,current){if(out.length>=limit)return;if(r===l.size){if(complete(l,current))out.push(current.slice());return;}
 const choices=byRow.has(r)?[byRow.get(r)]:Array.from({length:l.size},(_,c)=>r*l.size+c);
 for(const x of choices)if(!current.some(y=>conflict(l,x,y))&&!stars.some(y=>y!==x&&conflict(l,x,y)))visit(r+1,[...current,x]);
 }
 visit(0,[]);return out;
}
function hint(l,stars){const solution=solve(l,stars,1)[0];if(!solution)return {undo:true};return {cell:solution.find(x=>!stars.includes(x))??null};}
const api={levels,row,col,conflict,valid,toggle,complete,solve,hint};if(typeof module!=="undefined"&&module.exports)module.exports=api;else root.EtoilesRules=api;
})(typeof globalThis!=="undefined"?globalThis:this);
