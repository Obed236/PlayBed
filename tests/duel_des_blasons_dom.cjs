const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const R=require("../studio/games/duel-des-blasons/rules.js");
class El{
 constructor(){this.dataset={};this.handlers={};this.attrs={};this.children=[];this.hidden=false;this.disabled=false;this.textContent="";this.value="";}
 setAttribute(k,v){this.attrs[k]=String(v);}
 addEventListener(k,f){this.handlers[k]=f;}
 append(...nodes){this.children.push(...nodes);}
 replaceChildren(...nodes){this.children=[...nodes];}
 click(){if(!this.disabled)this.handlers.click?.();}
 focus(){doc.activeElement=this;}
}
const by=new Map(),get=id=>{if(!by.has(id))by.set(id,new El());return by.get(id);};
const doc={getElementById:get,createElement:()=>new El()};
vm.runInNewContext(fs.readFileSync(require.resolve("../studio/games/duel-des-blasons/game.js"),"utf8"),{document:doc,window:{BlasonRules:R}});
const WINS=[[0,3,5],[0,3,1],[2,0,1]],LOSSES=[[0,1,2],[0,1,2],[1,2,0]],DRAWS=[[0,1,4],[0,1,5],[0,2,1]];
const signed=v=>v>0?"+"+v:String(v);
function compare(s){
 assert.equal(get("progress").textContent,s.round+" / 6");
 assert.deepEqual(get("board").children.map(e=>e.children[1].textContent),s.tracks.map(signed));
 const [a,b]=R.score(s.tracks);assert.equal(get("player-score").textContent,a+" / 3");assert.equal(get("rival-score").textContent,b+" / 3");
 assert.equal(get("history").children.length,s.round);
 const legal=R.outcome(s)==="playing"?new Set(R.legal(s)):new Set();
 for(const [i,card] of get("hand").children.entries())assert.equal(card.disabled,!legal.has(i));
}
function choose(index){
 get("level").value=String(index);get("level").handlers.change();
 let s=R.fresh(R.LEVELS[index]);if(s.turn===1)s=R.play(s,R.bot(R.LEVELS[index],s));return s;
}
for(let i=0;i<3;i++)for(const [target,route] of [["won",WINS[i]],["lost",LOSSES[i]],["draw",DRAWS[i]]]){
 const level=R.LEVELS[i];let state=choose(i);compare(state);
 assert(get("play").disabled);
 for(const id of route){
  const card=get("hand").children[id],before=get("progress").textContent;
  assert.equal(card.disabled,false);card.click();
  assert.equal(card.attrs["aria-pressed"],"true");assert.equal(get("progress").textContent,before);
  assert(!get("play").disabled);assert(get("selection").textContent.includes("→"));
  // A second click deselects, no card is consumed until the main action.
  card.click();assert(get("play").disabled);assert.equal(get("progress").textContent,before);card.click();
  get("play").click();state=R.play(state,id);
  if(R.outcome(state)==="playing"&&state.turn===1)state=R.play(state,R.bot(level,state));
  compare(state);assert(get("play").disabled);
  if(R.outcome(state)==="playing"){
    const legal=R.legal(state);assert.equal(doc.activeElement,legal.length?get("hand").children[legal[0]]:get("pass"));
  }
 }
 assert.equal(R.outcome(state),target);assert.equal(get("info").dataset.outcome,target);
 assert.equal(get("next").hidden,!(target==="won"&&i<2));
 assert.equal(doc.activeElement,target==="won"&&i<2?get("next"):get("reset"));
 const end=get("progress").textContent;get("play").click();assert.equal(get("progress").textContent,end);
 if(target==="won"&&i<2){
   get("next").click();assert.equal(get("level").value,String(i+1));assert.equal(doc.activeElement,get("level"));
   state=R.fresh(R.LEVELS[i+1]);if(state.turn===1)state=R.play(state,R.bot(R.LEVELS[i+1],state));compare(state);
 }
 get("reset").click();const index=Number(get("level").value);state=R.fresh(R.LEVELS[index]);if(state.turn===1)state=R.play(state,R.bot(R.LEVELS[index],state));compare(state);
}
console.log("Duel des blasons : 3 victoires, 3 défaites, 3 nuls, aperçu inerte, focus terminal, suite et reset.");
