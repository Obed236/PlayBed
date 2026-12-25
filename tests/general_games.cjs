const assert=require('node:assert/strict');
const {norm,words,crossword,crosswordSets,adjacent,validRack,ringLanding,ringScore,archeryScore,pegs}=require('../static/js/general-games.js');
assert.equal(norm('École'),'ECOLE');assert.ok(words.has('ECOLE'));assert.ok(words.has('CAR'));assert.ok(words.size>1000);
for(const puzzle of crosswordSets){const p=crossword(puzzle);assert.ok(p.entries.length>=5);assert.equal(p.rows*p.cols,p.solution.length);let crossings=0;for(const e of p.entries){assert.equal(e.cells.map(i=>p.solution[i]).join(''),e.word);if(p.entries.some(b=>b!==e&&b.cells.some(i=>e.cells.includes(i))))crossings++;}assert.equal(crossings,p.entries.length);}
assert.ok(adjacent(0,5));assert.ok(adjacent(3,7));assert.equal(adjacent(3,4),false);assert.equal(adjacent(1,1),false);
assert.ok(validRack('CARTES','CARTE'));assert.equal(validRack('CARTES','CARTESR'),false);assert.equal(validRack('CARTES','TASSE'),false);
assert.equal(archeryScore(210,210),10);assert.equal(archeryScore(0,0),0);assert.equal(archeryScore(210,390),1);
assert.equal(ringScore(ringLanding(0,89)),10);assert.equal(ringScore(ringLanding(0,42)),5);assert.equal(ringScore(ringLanding(40,100)),0);for(const p of pegs)assert.equal(ringScore(p),p.score);
console.log('General game rules OK');
