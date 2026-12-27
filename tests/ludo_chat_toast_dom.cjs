/* Exercise the actual chat script with an offline DOM and deterministic timers. */
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
class Element {
  constructor(tag='DIV'){this.tag=tag;this.children=[];this.value='';this.dataset={};this.handlers={};this.attrs={};this.hidden=false;this.disabled=false;this._text='';this.scrollHeight=0;this.clientHeight=100;this.scrollTop=0;this.classes=new Set();this.classList={toggle:(c,on)=>on?this.classes.add(c):this.classes.delete(c)};}
  get textContent(){return this._text+this.children.map(n=>n.textContent).join('')}
  set textContent(value){this._text=String(value);this.children=[];}
  addEventListener(event,handler){this.handlers[event]=handler;}
  setAttribute(name,value){this.attrs[name]=String(value);}
  replaceChildren(...children){this._text='';this.children=children;this.scrollHeight=children.length*20;}
  append(...children){this.children.push(...children);}
  querySelector(){return this.childButton??=(new Element('BUTTON'));}
}
const elements=new Map(), get=id=>{if(!elements.has(id))elements.set(id,new Element());return elements.get(id);};
const root=new Element(),window=new Element(),doc=new Element(),table=new Element();root.dataset={ludoRoom:'12345',token:'fake-local'};table.dataset={phase:'playing',finished:'false'};
root.querySelector=selector=>selector==='.ludo-table'?table:null;
doc.querySelector=()=>root;doc.getElementById=get;doc.createElement=tag=>new Element(tag.toUpperCase());doc.createTextNode=text=>{const n=new Element('#TEXT');n.textContent=text;return n;};doc.hidden=false;
const toast=get('ludo-chat-toast'),log=get('ludo-chat-log'),panel=get('ludo-chat-panel');panel.hidden=true;
const wrap=(id,text,sender=1)=>({id,text,sender,name:sender===1?'Jules':'Camille',at:id});
let rows=[wrap(1,'Historique')],now=0,serial=0;const timers=new Map();const sent=[];
function later(fn,delay){const id=++serial;timers.set(id,{fn,due:now+delay});return id;}
const context=vm.createContext({document:doc,window,navigator:{},AbortController,
  setTimeout:later,clearTimeout:id=>timers.delete(id),fetch:async(url,options)=>{
    const body=options.body?JSON.parse(options.body):null;
    if(body?.action==='message'){sent.push(body.text);rows=[...rows,wrap(rows.at(-1).id+1,body.text,0)];}
    return {ok:true,json:async()=>({you:0,messages:rows.slice(),voices:[],voice_active:false,signals:[],ice_servers:[]})};
  }});
vm.runInContext(fs.readFileSync(require.resolve('../static/js/ludo-chat.js'),'utf8'),context);
async function flush(){for(let i=0;i<30;i++)await Promise.resolve();}
async function advance(ms){const end=now+ms;while(true){const next=[...timers].filter(([,t])=>t.due<=end).sort((a,b)=>a[1].due-b[1].due||a[0]-b[0])[0];if(!next)break;now=next[1].due;timers.delete(next[0]);next[1].fn();await flush();}now=end;await flush();}
async function send(text){get('ludo-chat-message').value=text;await get('ludo-chat-form').handlers.submit({preventDefault(){}});await flush();}
function visible(text,name='Jules'){assert.equal(toast.children.length,2);assert.equal(toast.children[0].tag,'STRONG');assert.equal(toast.children[0].textContent,name);assert.equal(toast.children[1].tag,'SPAN');assert.equal(toast.children[1].textContent,text);assert.equal(toast.children[1].children.length,0);}
(async()=>{
  await advance(0);assert.equal(toast.children.length,0,'initial history is never flashed');assert.match(log.textContent,/Historique/);
  const short='<i>Salut Camille</i>',long='L'.repeat(280);rows=[...rows,wrap(2,short),wrap(3,long)];
  await advance(4000);visible(short);assert.match(log.textContent,/Salut Camille/);assert(log.textContent.includes(long));
  await advance(7999);visible(short);await advance(1);visible(long);
  await advance(11999);visible(long);await advance(1);assert.equal(toast.children.length,0,'long duration capped at twelve seconds');
  await advance(4000);assert.equal(toast.children.length,0,'duplicate polls do not restart toast');
  // Sender gets immediate safe toast; repeated polling must deduplicate it.
  const medium='M'.repeat(100);await send(medium);visible(medium,'Camille');assert.deepEqual(sent,[medium]);
  await advance(8999);visible(medium,'Camille');await advance(1);assert.equal(toast.children.length,0,'100 chars: nine seconds');
  // At most eight waiting messages, preserving every full message in history.
  await send('Déjà affiché');visible('Déjà affiché','Camille');const burst=Array.from({length:10},(_,i)=>wrap(6+i,'Rafale '+i));rows=[...rows,...burst];
  await advance(4000);visible('Déjà affiché','Camille');await advance(4000);visible('Rafale 2');
  for(let i=3;i<10;i++){await advance(8000);visible('Rafale '+i);}
  await advance(8000);assert.equal(toast.children.length,0);for(let i=0;i<10;i++)assert(log.textContent.includes('Rafale '+i));assert.equal(log.children.length,15);
  await send('Fin de session');visible('Fin de session','Camille');rows=[...rows,wrap(17,'À ne pas rejouer')];await advance(4000);visible('Fin de session','Camille');
  window.handlers.pagehide();assert.equal(toast.children.length,0,'pagehide clears pending messages');await advance(20000);assert.equal(toast.children.length,0);
  window.handlers.pageshow({persisted:true});await advance(0);assert.equal(toast.children.length,0,'same history not reannounced after bfcache');
  console.log('Ludo toast: 8/9/12s exact, safe text, history, dedupe, bounded FIFO, pagehide and bfcache verified.');
})().catch(err=>{console.error(err);process.exitCode=1;});
