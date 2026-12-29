(function(root,factory){const r=factory();if(typeof module==='object'&&module.exports)module.exports=r;else root.GivreRules=r;})(typeof globalThis==='object'?globalThis:this,()=>{
'use strict';
const LEVELS=Object.freeze([{"name":"Le lac des pins","size":5,"start":9,"goal":15,"walls":[6,8,11,16,20,23],"budget":3},{"name":"La pente blanche","size":5,"start":15,"goal":10,"walls":[0,3,8,16,17,19],"budget":4},{"name":"Le glacier bleu","size":6,"start":31,"goal":13,"walls":[10,12,19,22,23,24,28,34],"budget":5},{"name":"La terrasse gelée","size":6,"start":14,"goal":27,"walls":[2,9,18,22,24,25,31,33],"budget":6},{"name":"Le col givré","size":7,"start":28,"goal":41,"walls":[3,6,9,18,19,20,27,29,34,40,44],"budget":7},{"name":"La grande traversée","size":7,"start":5,"goal":44,"walls":[4,13,15,23,27,28,30,37,40,45,47],"budget":8}].map(l=>Object.freeze({...l,walls:Object.freeze(l.walls)})));
const DIRECTIONS=Object.freeze({N:Object.freeze([-1,0]),E:Object.freeze([0,1]),S:Object.freeze([1,0]),O:Object.freeze([0,-1])});
function initial(l){return {position:l.start,moves:0,trail:[l.start]};}
function valid(l,s){return Boolean(s&&Number.isInteger(s.position)&&s.position>=0&&s.position<l.size*l.size&&!l.walls.includes(s.position)&&Number.isInteger(s.moves)&&s.moves>=0&&s.moves<=l.budget);}
function slide(l,position,direction){
 if(!Number.isInteger(position)||position<0||position>=l.size*l.size||l.walls.includes(position)||!Object.hasOwn(DIRECTIONS,direction))return null;
 const [dr,dc]=DIRECTIONS[direction];let r=Math.floor(position/l.size),c=position%l.size;const trail=[position],walls=new Set(l.walls);
 for(;;){const nr=r+dr,nc=c+dc;if(nr<0||nc<0||nr>=l.size||nc>=l.size||walls.has(nr*l.size+nc))break;r=nr;c=nc;trail.push(r*l.size+c);}
 return trail.length<2?null:{position:trail.at(-1),trail};
}
function move(l,s,direction){if(!valid(l,s)||s.position===l.goal||s.moves>=l.budget)return null;const p=slide(l,s.position,direction);return p?{...p,moves:s.moves+1}:null;}
function options(l,s){return Object.keys(DIRECTIONS).filter(d=>move(l,s,d)!==null);}
function evaluate(l,s){if(!valid(l,s))return null;const won=s.position===l.goal;return {won,dead:!won&&options(l,s).length===0,remaining:l.budget-s.moves};}
function solve(l,start=initial(l)){
 if(!valid(l,start))return null;
 const q=[{s:start,steps:[]}],seen=new Set([start.position]);
 for(let i=0;i<q.length;i++){const {s,steps}=q[i];if(s.position===l.goal)return steps;for(const d of options(l,s)){const next=move(l,s,d);if(!seen.has(next.position)){seen.add(next.position);q.push({s:next,steps:[...steps,d]});}}}
 return null;
}
return Object.freeze({LEVELS,DIRECTIONS,initial,valid,slide,move,options,evaluate,solve});
});
