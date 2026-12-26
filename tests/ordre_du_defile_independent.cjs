"use strict";
const assert=require("node:assert/strict"),D=require("../studio/games/ordre-du-defile/rules.js");
const expected=[
["Elsa","Célia","Félix","Dario","Alba","Bruno"],
["Elsa","Félix","Bruno","Célia","Dario","Alba"],
["Célia","Dario","Félix","Gina","Alba","Bruno","Elsa"],
["Dario","Elsa","Félix","Célia","Bruno","Alba","Gina"],
["Bruno","Alba","Elsa","Dario","Félix","Gina","Célia"],
["Bruno","Alba","Elsa","Célia","Gina","Dario","Félix"]];
function rule(clue,arr){const [kind,a,b,c]=clue,pa=arr.indexOf(a),pb=arr.indexOf(b),pc=arr.indexOf(c);if(pa<0)return false;switch(kind){case"pos":return pa===b;case"before":return pb>=0&&pa<pb;case"just":return pb>=0&&pa+1===pb;case"adj":return pb>=0&&Math.abs(pa-pb)===1;case"apart":return pb>=0&&Math.abs(pa-pb)>1;case"between":return pb>=0&&pc>=0&&(pa-pb)*(pa-pc)<0;default:return false;}}
function* perm(a){if(a.length===0){yield [];return;}for(let i=0;i<a.length;i++)for(const p of perm(a.slice(0,i).concat(a.slice(i+1))))yield [a[i],...p];}
let tested=0,comparisons=0;
for(let i=0;i<6;i++){
 const l=D.levels[i],winners=[];
 for(const a of perm(l.people)){
  tested++;const faults=l.clues.map((c,j)=>{const ok=rule(c,a);assert.equal(D.holds(c,a),ok);comparisons++;return ok?null:j;}).filter(j=>j!==null);
  const state={...D.start(i),order:a};assert.deepEqual(D.faults(state),faults);
  if(!faults.length)winners.push(a);
 }
 assert.deepEqual(winners,[expected[i]]);
 let s=D.start(i);assert.equal(D.validate(s).state,s);
 for(const person of expected[i]){const before=s;s=D.place(s,person).state;assert.deepEqual(D.undo(s),before);assert.equal(D.place(s,person).state,s);}
 let win=D.validate(s).state;assert.equal(win.status,"won");
 assert.equal(D.undo(win),win);assert.equal(D.place(win,l.people[0]).state,win);assert.equal(D.remove(win,0).state,win);assert.equal(D.validate(win).state,win);
 s=D.start(i);for(const person of expected[i].slice().reverse())s=D.place(s,person).state;
 for(let n=2;n>=0;n--){s=D.validate(s).state;assert.equal(s.attempts,n);if(n===2){s=D.undo(s);assert.equal(s.attempts,2);s=D.place(s,expected[i][0]).state;}}
 assert.equal(s.status,"lost");assert.equal(D.undo(s),s);assert.equal(D.validate(s).state,s);assert.equal(D.remove(s,0).state,s);
 assert.equal(D.validate({...D.start(i),order:Array(l.people.length).fill(l.people[0])}).reason,"refused");
 console.log(i+1,expected[i].join(" > "));
}
assert.equal(D.holds(["adj","constructor","Elsa"],["Elsa"]),false);
assert.equal(D.holds(["just","Elsa","Célia"],["Elsa","Célia"]),true);
assert.equal(D.holds(["apart","Elsa","Alba"],["Elsa","Célia","Alba"]),true);
console.log(tested,"permutations exhaustives,",comparisons,"comparaisons indépendantes, six solutions uniques et limites sûres.");
