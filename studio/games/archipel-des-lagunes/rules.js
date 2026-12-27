"use strict";
const UNKNOWN = 0, ISLAND = 1, SEA = 2;
const LEVELS = [
  {name:"Première rive", n:4, clues:{1:2,12:2,14:3}, land:[1,2,8,10,12,14,15]},
  {name:"Les trois caps", n:4, clues:{7:4,12:3,15:2}, land:[2,3,4,6,7,8,12,14,15]},
  {name:"Le chenal", n:5, clues:{5:3,13:2,21:4,23:1}, land:[0,5,6,8,13,15,16,20,21,23]},
  {name:"Les petites anses", n:5, clues:{1:4,3:1,12:1,14:1,20:1,22:3}, land:[0,1,3,5,10,12,14,20,22,23,24]},
  {name:"La baie claire", n:6, clues:{1:2,3:1,5:4,19:3,24:2,27:3}, land:[0,1,3,5,11,13,14,16,17,19,24,26,27,28,30]},
  {name:"Le grand archipel", n:6, clues:{0:5,14:1,21:3,30:4,32:5}, land:[0,1,2,3,4,12,14,16,18,21,22,24,26,30,32,33,34,35]}
];

function isClue(g,i) { return Object.hasOwn(g.clues,i); }
function neighbours(i,n) {
  const x=i%n, y=Math.floor(i/n), result=[];
  if (x>0) result.push(i-1);
  if (x<n-1) result.push(i+1);
  if (y>0) result.push(i-n);
  if (y<n-1) result.push(i+n);
  return result;
}
function initial(g) {
  return Array.from({length:g.n*g.n},(_,i)=>isClue(g,i)?ISLAND:UNKNOWN);
}
function components(cells,n,predicate) {
  const seen=new Set(), result=[];
  cells.forEach((v,i)=>{
    if (!predicate(v) || seen.has(i)) return;
    const queue=[i]; seen.add(i);
    for (const j of queue) for(const k of neighbours(j,n)) {
      if (!seen.has(k)&&predicate(cells[k])) {seen.add(k);queue.push(k);}
    }
    result.push(queue);
  });
  return result;
}
function validCells(g,cells) {
  return Array.isArray(cells)&&cells.length===g.n*g.n&&
    Array.from(cells).every((v,i)=>[UNKNOWN,ISLAND,SEA].includes(v)&&(!isClue(g,i)||v===ISLAND));
}
function assess(g,cells) {
  const {n}=g;
  const fail=(message,indices=[])=>({won:false,message,indices});
  if (!validCells(g,cells))
    return fail("Grille invalide.");
  for(let y=0;y<n-1;y++) for(let x=0;x<n-1;x++) {
    const i=y*n+x, square=[i,i+1,i+n,i+n+1];
    if(square.every(k=>cells[k]===SEA)) return fail("La mer forme un carré de quatre cases.",square);
  }
  const done=cells.every(v=>v!==UNKNOWN);
  for(const land of components(cells,n,v=>v===ISLAND)) {
    const clues=land.filter(i=>isClue(g,i));
    if(clues.length>1) return fail("Deux îles numérotées se touchent.",land);
    if(clues.length===1 && land.length>g.clues[clues[0]]) return fail("Cette île est trop grande.",land);
    if(done && (!clues.length || land.length!==g.clues[clues[0]])) return fail("Chaque île doit respecter son nombre.",land);
  }
  // Unknown squares remain traversable for a future sea. Separate existing
  // seas with no possible connecting path are already irreconcilable.
  const possible=components(cells,n,v=>v!==ISLAND).filter(group=>group.some(i=>cells[i]===SEA));
  if(possible.length>1) return fail("Ces zones de mer ne peuvent plus se rejoindre.",possible.flat().filter(i=>cells[i]===SEA));
  if(!done) return {won:false,message:"Complète les cases restantes.",indices:[]};
  if(components(cells,n,v=>v===SEA).length!==1) return fail("La mer doit former un seul ensemble.");
  return {won:true,message:"Archipel réussi !",indices:[]};
}
function move(g,cells,i,value) {
  if(!validCells(g,cells)||!Number.isInteger(i)||i<0||i>=cells.length||isClue(g,i)||assess(g,cells).won||
      ![UNKNOWN,ISLAND,SEA].includes(value)||cells[i]===value) return null;
  const next=cells.slice(); next[i]=value; return next;
}
// Each level's solution is verified independently by the exhaustive test.
// A requested hint reveals exactly one square, never quietly changes a mark.
function hint(g,cells) {
  if(!validCells(g,cells)||assess(g,cells).won) return null;
  const wanted=i=>g.land.includes(i)?ISLAND:SEA;
  let i=cells.findIndex((v,j)=>v!==UNKNOWN&&v!==wanted(j));
  if(i<0) i=cells.indexOf(UNKNOWN);
  return i<0?null:{i,value:wanted(i)};
}
if(typeof module!=="undefined") module.exports={UNKNOWN,ISLAND,SEA,LEVELS,isClue,neighbours,initial,components,assess,move,hint};
