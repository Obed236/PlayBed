/* Exercise the real main.js even when the storage property or methods throw. */
const assert=require('node:assert/strict');
const fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync(require.resolve('../static/js/main.js'),'utf8');
function fail(){const error=new Error('Storage denied');error.name='SecurityError';throw error;}
class Element{
 constructor(){this.dataset={};this.attrs={};this.children=[];this.handlers={};this.classes=new Set();this.face={textContent:''};
  this.classList={contains:n=>this.classes.has(n),add:n=>this.classes.add(n),remove:n=>this.classes.delete(n)};}
 setAttribute(k,v){this.attrs[k]=v;}
 addEventListener(k,fn){this.handlers[k]=fn;}
 appendChild(node){this.children.push(node);}
 closest(selector){return selector==='.memory-card'&&this.className==='memory-card'?this:null;}
 querySelector(selector){return selector==='.face'?this.face:null;}
}
async function scenario(opts={}){
 const calls=[],requests=[],timers=[];const root=new Element(),toggle=new Element(),board=new Element(),moves=new Element(),time=new Element(),result=new Element();
 board.dataset.flipUrl='/local-fake-flip';let stored=opts.saved??null;
 const storage={getItem(key){calls.push(['get',key]);if(opts.getThrows)fail();return stored;},setItem(key,value){calls.push(['set',key,value]);if(opts.setThrows)fail();stored=value;}};
 const elements={themeToggle:toggle,memoryGame:board,memoryMoves:moves,memoryTime:time,memoryResult:result};
 const document={documentElement:root,getElementById:id=>elements[id]??null,createElement:()=>new Element()};
 const ctx={document,window:{},setInterval:fn=>{timers.push(fn);return 1;},clearInterval(){},setTimeout(){},
  fetch:async(url,request)=>{requests.push([url,JSON.parse(request.body)]);return {ok:true,json:async()=>({ok:true,status:'first',icon:'A',moves:1})};}};
 Object.defineProperty(ctx,'localStorage',{get(){if(opts.propertyThrows)fail();return storage;}});
 vm.runInNewContext(source,ctx);
 const initial=opts.propertyThrows||opts.getThrows?'dark':opts.saved||'dark';
 assert.equal(root.dataset.theme,initial);assert.equal(toggle.attrs['aria-label'],initial==='dark'?'Passer au thème clair':'Passer au thème sombre');
 assert.equal(board.children.length,16);assert.equal(typeof board.handlers.click,'function');assert.equal(board.children[0].attrs['aria-label'],'Carte 1');
 const flip=initial==='dark'?'light':'dark';toggle.handlers.click();assert.equal(root.dataset.theme,flip);assert.equal(toggle.attrs['aria-label'],flip==='dark'?'Passer au thème clair':'Passer au thème sombre');
 toggle.handlers.click();assert.equal(root.dataset.theme,initial);assert.equal(toggle.attrs['aria-label'],initial==='dark'?'Passer au thème clair':'Passer au thème sombre');
 await board.handlers.click({target:board.children[0]});assert.deepEqual(requests,[['/local-fake-flip',{index:0}]]);assert.equal(board.children[0].face.textContent,'A');assert.equal(moves.textContent,1);assert.equal(timers.length,1);timers[0]();assert.equal(time.textContent,1);
 assert.ok(calls.every(call=>call[1]==='playbed-theme'),'Only the existing theme key is accessed');
 if(!opts.propertyThrows)assert.deepEqual(calls,[['get','playbed-theme'],['set','playbed-theme',flip],['set','playbed-theme',initial]]);
 else assert.deepEqual(calls,[]);
 if(!opts.propertyThrows&&!opts.setThrows)assert.equal(stored,initial);
}
(async()=>{
 for(const opts of [{},{saved:'light'},{propertyThrows:true},{getThrows:true,setThrows:true},{getThrows:true},{saved:'light',setThrows:true}])await scenario(opts);
 console.log('Theme storage: normal/missing/denied property/read/write; theme labels and unrelated real Memory handler remain functional.');
})().catch(err=>{console.error(err);process.exitCode=1;});
