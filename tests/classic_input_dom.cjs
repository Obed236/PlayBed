/* Dependency-free DOM/canvas model of the actual 2048, Pong and Snake scripts. */
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const Puzzle=require('../static/js/puzzle-games.js');
function surface(type){
 const nodes=new Map(),frames=[],painted=[],owned=new Set();let document,clock=0;
 class Element{
  constructor(){this.children=[];this.dataset={};this.handlers={};this.hidden=false;this.disabled=false;this.attrs={};this._text='';this.classList={add(){},remove(){},toggle(){}};}
  set textContent(value){this._text=String(value);}
  get textContent(){return this._text;}
  setAttribute(k,v){this.attrs[k]=String(v);}
  append(x){this.children.push(x);owned.add(x);}
  addEventListener(n,f){this.handlers[n]=f;}
  focus(){document.activeElement=this;}
  contains(el){return owned.has(el);}
  closest(){return null;}
  setPointerCapture(){if(this.rejectCapture)throw Error('capture lost');}
  getBoundingClientRect(){return {left:0,top:0,width:400,height:this.height||500};}
  querySelectorAll(){return [];}
  emit(n,props={}){this.handlers[n]?.({preventDefault(){},target:this,...props});}
  click(){if(!this.disabled)this.emit('click');}
 }
 const get=id=>{if(!nodes.has(id)){const n=new Element();nodes.set(id,n);owned.add(n);}return nodes.get(id);};
 const main=get(type==='pong'?'moreArcade':type==='snake'?'arcadeAction':'shell');main.dataset.game=type;main.dataset.puzzle=type;main.dataset.player='Test';
 const outside=new Element();document=new Element();document.activeElement=outside;document.getElementById=get;document.querySelector=()=>main;document.createElement=()=>new Element();
 const canvas=get(type==='pong'?'maCanvas':'aaCanvas');canvas.width=400;canvas.height=type==='snake'?400:500;
 const ctx=new Proxy({roundRect:(x,y,w,h,r)=>painted.push([x,y,w,h,r])},{get:(t,k)=>k in t?t[k]:()=>{},set:(t,k,v)=>(t[k]=v,true)});canvas.getContext=()=>ctx;
 const math=Object.create(Math);math.random=()=>type==='pong'?.5:0;
 const date={now:()=>1700000000000};
 const window=new Element();
 const filename=type==='pong'?'more-arcade':type==='snake'?'action-arcade':'puzzle-games';
 vm.runInNewContext(fs.readFileSync(require.resolve('../static/js/'+filename+'.js'),'utf8'),{document,window,Math:math,Date:date,performance:{now:()=>clock},requestAnimationFrame:f=>frames.push(f),localStorage:{getItem:()=>null,setItem(){}}});
 const key=(key)=>{let prevented=false;document.emit('keydown',{key,target:document.activeElement,preventDefault(){prevented=true;}});return prevented;};
 const pointer=(id,x,y)=>({pointerId:id,clientX:x,clientY:y,pointerType:'touch',preventDefault(){}});
 function frame(ms=50){clock+=ms;painted.length=0;frames.shift()?.(clock);}
 return {get,main,document,outside,canvas,painted,key,pointer,frame};
}
function puzzleBoard(s){return s.get('puzzle-grid').children.flatMap(r=>r.children).map(c=>c.dataset.value);}
const p=surface('2048'),grid=p.get('puzzle-grid'),initial=puzzleBoard(p);
assert.equal(p.document.activeElement,p.outside);assert.equal(p.key('ArrowDown'),false);assert.deepEqual(puzzleBoard(p),initial);
grid.focus();assert.equal(p.key('ArrowDown'),true);assert.notDeepEqual(puzzleBoard(p),initial);
// Lost capture, an unrelated loss, reset while touching, and capture failure.
p.get('puzzle-new').click();assert.equal(p.document.activeElement,grid);const fresh=puzzleBoard(p);
grid.emit('pointerdown',p.pointer(1,10,10));grid.emit('lostpointercapture',p.pointer(1,10,10));grid.emit('pointerdown',p.pointer(2,10,10));grid.emit('lostpointercapture',p.pointer(1,10,10));grid.emit('pointerup',p.pointer(2,10,100));assert.notDeepEqual(puzzleBoard(p),fresh);
p.get('puzzle-new').click();grid.emit('pointerdown',p.pointer(3,10,10));p.get('puzzle-new').click();grid.emit('pointerup',p.pointer(3,10,100));assert.deepEqual(puzzleBoard(p),fresh);
grid.rejectCapture=true;grid.emit('pointerdown',p.pointer(4,10,10));grid.rejectCapture=false;grid.emit('pointerdown',p.pointer(5,10,10));grid.emit('pointerup',p.pointer(5,10,100));assert.notDeepEqual(puzzleBoard(p),fresh);
// Reach a real 2048 through legal UI moves; deterministic spawns only. A small
// test-side search uses visible tile values, not injected application state.
p.get('puzzle-new').click();const dirs=['left','up','right','down'],weights=[16,12,8,4,0,1,2,3,-4,-3,-2,-1,-8,-7,-6,-5];
function quality(b){let v=b.reduce((s,n,i)=>s+(n?Math.log2(n)*weights[i]:0),0)+b.filter(n=>!n).length*20;for(let i=0;i<16;i++)if(b[i]){if(i%4<3&&b[i+1])v-=Math.abs(Math.log2(b[i])-Math.log2(b[i+1]));if(i<12&&b[i+4])v-=Math.abs(Math.log2(b[i])-Math.log2(b[i+4]));}return v;}
function best(b,depth){let direction=null,value=-1e9;for(const d of dirs){const m=Puzzle.move(b,d);if(!m.changed)continue;Puzzle.addTile(m.board,()=>0);const v=depth?best(m.board,depth-1).value:quality(m.board);if(v>value){value=v;direction=d;}}return {direction,value};}
// A touch begins before the keyboard wins, then outlives the overlay.
grid.emit('pointerdown',p.pointer(6,100,100));
for(let i=0;i<2000&&p.get('puzzle-overlay').hidden;i++){const {direction}=best(puzzleBoard(p),3);assert.ok(direction);p.key('Arrow'+direction[0].toUpperCase()+direction.slice(1));}
assert.equal(p.get('puzzle-result').textContent,'2048 atteint !');assert.equal(p.document.activeElement,p.get('puzzle-continue'));
p.get('puzzle-continue').click();assert.equal(p.get('puzzle-overlay').hidden,true);assert.equal(p.document.activeElement,grid);
const continued=puzzleBoard(p),continuedScore=p.get('puzzle-score').textContent;
const swipe=dirs.find(d=>Puzzle.move(continued,d).changed);assert.ok(swipe);
const [x,y]={left:[20,100],up:[100,20],right:[180,100],down:[100,180]}[swipe];
grid.emit('pointerup',p.pointer(6,x,y));assert.deepEqual(puzzleBoard(p),continued,'old touch must not move after Continue');assert.equal(p.get('puzzle-score').textContent,continuedScore);
grid.emit('pointerdown',p.pointer(7,100,100));grid.emit('pointerup',p.pointer(7,x,y));assert.notDeepEqual(puzzleBoard(p),continued,'new touch must work after Continue');
// From the continued state, deliberately take the first legal move until loss.
for(let i=0;i<4000&&p.get('puzzle-overlay').hidden;i++){const b=puzzleBoard(p),d=dirs.find(d=>Puzzle.move(b,d).changed);assert.ok(d);p.key('Arrow'+d[0].toUpperCase()+d.slice(1));}
assert.equal(p.get('puzzle-result').textContent,'Grille pleine');assert.equal(p.document.activeElement,p.get('puzzle-restart'));
p.get('puzzle-restart').click();assert.equal(p.document.activeElement,grid);assert.deepEqual(puzzleBoard(p),fresh);
// Pong: after the original touch loses capture, another finger can control
// the same paddle. Pausing, replaying and a failed capture release it too.
const pong=surface('pong'),c=pong.canvas,start=pong.get('maStart'),pause=pong.get('maPause');start.click();assert.equal(pong.document.activeElement,c);
const paddle=()=>pong.painted.filter(x=>x[1]===463).at(-1)[0]+42;
c.emit('pointerdown',pong.pointer(1,90,450));pong.frame();assert.equal(paddle(),90);c.emit('lostpointercapture',pong.pointer(1,90,450));c.emit('pointerdown',pong.pointer(2,310,450));pong.frame();assert.equal(paddle(),310);
pause.click();assert.equal(pong.document.activeElement,start);assert.equal(start.textContent,'Reprendre');start.click();assert.equal(pong.document.activeElement,c);c.emit('pointerdown',pong.pointer(3,150,450));pong.frame();assert.equal(paddle(),150);
pong.get('maReset').click();start.click();c.rejectCapture=true;c.emit('pointerdown',pong.pointer(4,90,450));c.rejectCapture=false;c.emit('pointerdown',pong.pointer(5,300,450));pong.frame();assert.equal(paddle(),300);
// Let the original simulation complete a real game without state injection.
for(let i=0;i<20000&&pong.get('maOverlay').hidden;i++)pong.frame();assert.equal(start.textContent,'Revanche');assert.equal(pong.document.activeElement,start);
start.click();assert.equal(pong.document.activeElement,c);assert.equal(pong.get('maTopScore').textContent,'0');assert.equal(pong.get('maBottomScore').textContent,'0');
// Snake: a stale captured finger cannot turn the new or resumed snake. A fresh
// swipe does; losing the real round brings focus to Rejouer, then the canvas.
const snake=surface('snake'),sc=snake.canvas,ss=snake.get('aaStart');ss.click();assert.equal(snake.document.activeElement,sc);
const head=()=>snake.painted.filter(x=>x[4]===5).at(-1).slice(0,2);
sc.emit('pointerdown',snake.pointer(1,100,100));sc.emit('lostpointercapture',snake.pointer(1,100,100));sc.emit('pointermove',snake.pointer(1,100,40));for(let i=0;i<5;i++)snake.frame();assert.equal(head()[1],201,'stale finger must not change row');
sc.emit('pointerdown',snake.pointer(2,100,100));sc.emit('pointermove',snake.pointer(2,100,40));for(let i=0;i<4;i++)snake.frame();assert.ok(head()[1]<201);
snake.get('aaPause').click();assert.equal(snake.document.activeElement,ss);ss.click();assert.equal(snake.document.activeElement,sc);
for(let i=0;i<1000&&snake.get('aaOverlay').hidden;i++)snake.frame();assert.equal(ss.textContent,'Rejouer');assert.equal(snake.document.activeElement,ss);ss.click();assert.equal(snake.document.activeElement,sc);assert.equal(snake.get('aaScore').textContent,'0');
const outsideSnake=surface('snake');outsideSnake.get('aaStart').click();outsideSnake.outside.focus();
for(let i=0;i<1000&&outsideSnake.get('aaOverlay').hidden;i++)outsideSnake.frame();
assert.equal(outsideSnake.get('aaStart').textContent,'Rejouer');assert.equal(outsideSnake.document.activeElement,outsideSnake.outside,'terminal must not steal focus outside the game');
console.log('Classiques : clavier hors jeu, vraie victoire/perte 2048, captures perdues, pause, fin et revanche Pong/Snake vérifiées sur scripts réels.');
