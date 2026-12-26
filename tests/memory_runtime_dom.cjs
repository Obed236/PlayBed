/* Exercise the open game's real click handler without a browser dependency. */
const assert=require('node:assert/strict');
const fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync(require.resolve('../static/js/main.js'),'utf8');
class Element {
    constructor() {
        this.dataset={}; this.children=[]; this.handlers={}; this.classes=new Set();
        this.face={textContent:''}; this.textContent=''; this.hidden=true;
        this.classList={contains:n=>this.classes.has(n),add:n=>this.classes.add(n),remove:n=>this.classes.delete(n)};
    }
    setAttribute() {}
    addEventListener(event,fn){this.handlers[event]=fn;}
    appendChild(node){this.children.push(node);}
    closest(selector){return selector==='.memory-card'&&this.className==='memory-card'?this:null;}
    querySelector(selector){return selector==='.face'?this.face:null;}
}
const board=new Element(), result=new Element(), moves=new Element(), time=new Element();
board.dataset.flipUrl='/api/memory-flip';
const elements={memoryGame:board,memoryResult:result,memoryMoves:moves,memoryTime:time};
const requests=[],timers=[];
let response={ok:true,status:200,json:async()=>({ok:true,status:'first',icon:'A',moves:0})};
const document={documentElement:new Element(),getElementById:id=>elements[id]??null,createElement:()=>new Element()};
const ctx={document,window:{},localStorage:{getItem:()=>null},setInterval:fn=>{timers.push(fn);return 1;},clearInterval(){},
           setTimeout(){},fetch:async(url,request)=>{requests.push([url,JSON.parse(request.body)]);return response;}};
vm.runInNewContext(source,ctx);
(async()=>{
    const [first,second]=board.children;
    await board.handlers.click({target:first});
    assert.equal(first.face.textContent,'A');
    assert.ok(first.classList.contains('revealed'));
    assert.equal(timers.length,1);
    response={status:503,ok:false,json:async()=>({ok:false,error:'game_disabled',message:'Memory est temporairement indisponible.'})};
    for(let i=0;i<2;i++){
        await board.handlers.click({target:second});
        assert.equal(result.hidden,false);
        assert.equal(result.textContent,'Memory est temporairement indisponible.');
        assert.equal(second.face.textContent,'');
        assert.equal(second.classes.size,0);
        assert.ok(first.classList.contains('revealed'));
        assert.equal(moves.textContent,0);
        assert.equal(timers.length,1);
    }
    response={status:200,ok:true,json:async()=>({ok:true,status:'match',icon:'A',moves:1,finished:false})};
    await board.handlers.click({target:second});
    assert.equal(result.hidden,true);
    assert.equal(result.textContent,'');
    assert.equal(second.face.textContent,'A');
    assert.ok(first.classList.contains('matched'));
    assert.ok(second.classList.contains('matched'));
    assert.equal(moves.textContent,1);
    assert.equal(timers.length,1);
    assert.deepEqual(requests.map(([,body])=>body.index),[0,1,1,1]);
    console.log('Memory runtime: disabled open tab retains first card and moves, resumes same pair on reactivation.');
})().catch(err=>{console.error(err);process.exitCode=1;});
