const assert=require('node:assert/strict');
const {normalize,feedback,makeSearch,lineBetween,initHanoi,moveHanoi,makeMaze,mazeMove,cleanAnswers,accepted}=require('../static/js/word-logic-games.js');
assert.equal(normalize('école'),'ECOLE');assert.ok(accepted.has('ECOLE'));
for(const [raw,want] of [['cœur','COEUR'],['CŒUR','COEUR'],['sœur','SOEUR'],['æther','AETHER'],['ÆTHER','AETHER']])assert.equal(normalize(raw),want);
assert.equal(normalize('cœur').replace(/[^A-Z]/g,'').slice(0,5),'COEUR');
for(const w of ['AIMER','ALLER','FEMME','HOMME','JOLIE','COEUR','SOEUR'])assert.ok(accepted.has(w),w);assert.ok(cleanAnswers.length>250);
assert.deepEqual(feedback('POMME','PAPAS'),['good','miss','miss','miss','miss']);
assert.deepEqual(feedback('ECOLE','ELEVE'),['good','maybe','miss','miss','good']);
for(let run=0;run<20;run++){const g=makeSearch(['ARBRE','LAPIN','FORET','PLUIE','SOLEIL','FLEUR','NUAGE','TIGRE']);assert.equal(g.board.length,100);for(const w of g.words){const path=g.positions[w];assert.equal(path.map(i=>g.board[i]).join(''),w);assert.deepEqual(lineBetween(path[0],path.at(-1),10),path);}}
assert.deepEqual(lineBetween(0,12,10),[]);let p=initHanoi(3);assert.ok(moveHanoi(p,0,2));assert.equal(moveHanoi(p,0,2),false);function solve(n,a,b,c){if(!n)return;solve(n-1,a,c,b);assert.ok(moveHanoi(p,a,c));solve(n-1,b,a,c);}p=initHanoi(6);solve(6,0,1,2);assert.equal(p[2].length,6);
for(const n of [7,11,15,19]){const maze=makeMaze(n),seen=new Set([0]),q=[0];for(let j=0;j<q.length;j++)for(let d=0;d<4;d++){const i=mazeMove(maze,n,q[j],d);if(!seen.has(i)){seen.add(i);q.push(i);}}assert.equal(seen.size,n*n);assert.equal(maze.flat().filter(x=>!x).length,2*(n*n-1));}
console.log('Word and logic rules OK');
