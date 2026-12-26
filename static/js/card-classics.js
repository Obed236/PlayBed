(() => {
'use strict';
const SUITS=['Pique','Cœur','Carreau','Trèfle'],RANKS=['A','2','3','4','5','6','7','8','9','10','V','D','R'];
const rank=c=>c%13,suit=c=>Math.floor(c/13)%4,red=c=>[1,2].includes(suit(c)),val=c=>rank(c)+1;
const shuffle=a=>{a=a.slice();for(let i=a.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[a[i],a[j]]=[a[j],a[i]];}return a;};
const deck=()=>shuffle(Array.from({length:52},(_,i)=>i));
const copy=x=>JSON.parse(JSON.stringify(x));
function freecell(){const d=deck(),cols=Array.from({length:8},()=>[]);d.forEach((c,i)=>cols[i%8].push(c));return {kind:'freecell',cols,cells:[null,null,null,null],found:[[],[],[],[]],win:false,moves:0};}
function spider(level=1){let cards=Array.from({length:104},(_,i)=>rank(i)+(level===1?0:(Math.floor(i/13)%2)*13)+Math.floor(i/(13*level))*52);const d=shuffle(cards);const cols=Array.from({length:10},(_,i)=>Array.from({length:i<4?6:5},(_,j)=>({c:d.pop(),up:j===(i<4?5:4)})));return {kind:'spider',cols,stock:d,completed:0,win:false,moves:0,level};}
function pyramid(){const d=deck(),rows=Array.from({length:7},(_,i)=>d.splice(0,i+1));return {kind:'pyramide',rows,stock:d,waste:[],win:false,moves:0};}
function freeRun(cards){return cards.every((c,i)=>!i||(val(cards[i-1])===val(c)+1&&red(cards[i-1])!==red(c)));}
function freeCards(s,src){if(src.type==='cell')return s.cells[src.col]===null?[]:[s.cells[src.col]];if(src.type==='col')return s.cols[src.col].slice(src.index);return [];}
function freeMove(s,src,dst){
 const cards=freeCards(s,src);if(!cards.length||!freeRun(cards)||src.type===dst.type&&src.col===dst.col)return false;
 const c=cards[0];
 if(dst.type==='found'){if(cards.length!==1||suit(c)!==dst.col||val(c)!==s.found[dst.col].length+1)return false;}
 else if(dst.type==='cell'){if(cards.length!==1||s.cells[dst.col]!==null)return false;}
 else if(dst.type==='col'){
 const col=s.cols[dst.col],top=col.at(-1),free=s.cells.filter(x=>x===null).length,empty=s.cols.filter(x=>!x.length).length-(col.length?0:1);
 if(cards.length>(free+1)*Math.pow(2,Math.max(0,empty))||top!==undefined&&(val(top)!==val(c)+1||red(top)===red(c)))return false;}
 else return false;
 if(src.type==='cell')s.cells[src.col]=null;else s.cols[src.col].splice(src.index);
 if(dst.type==='cell')s.cells[dst.col]=c;else if(dst.type==='found')s.found[dst.col].push(c);else s.cols[dst.col].push(...cards);
 s.moves++;s.win=s.found.every(x=>x.length===13);return true;}
function spiderRun(cards){return cards.length>0&&cards.every((x,i)=>x.up&&(!i||suit(x.c)===suit(cards[0].c)&&val(cards[i-1].c)===val(x.c)+1));}
function uncover(s,col){if(col.length)col.at(-1).up=true;while(col.length>=13){const run=col.slice(-13);if(val(run[0].c)!==13||!spiderRun(run))break;col.splice(-13);s.completed++;if(col.length)col.at(-1).up=true;}s.win=s.completed===8;}
function spiderMove(s,src,dst){if(src.col===dst.col)return false;const a=s.cols[src.col],b=s.cols[dst.col],cards=a.slice(src.index);if(!spiderRun(cards)||b.length&&val(b.at(-1).c)!==val(cards[0].c)+1)return false;a.splice(src.index);b.push(...cards);uncover(s,a);uncover(s,b);s.moves++;return true;}
function spiderDeal(s){if(s.cols.some(c=>!c.length)||s.stock.length<10)return false;s.cols.forEach(col=>{col.push({c:s.stock.pop(),up:true});uncover(s,col);});s.moves++;return true;}
function pyrFree(s,r,c){return s.rows[r]?.[c]!==null&&(r===6||s.rows[r+1][c]===null&&s.rows[r+1][c+1]===null);}
function pyrCard(s,at){return at.type==='waste'?s.waste.at(-1):pyrFree(s,at.row,at.col)?s.rows[at.row][at.col]:undefined;}
function pyrRemove(s,a,b=null){
 const x=pyrCard(s,a),y=b?pyrCard(s,b):undefined;
 if(x===undefined||x===null||b&&(y===undefined||y===null||a.type===b.type&&a.row===b.row&&a.col===b.col)||(!b&&val(x)!==13)||(b&&val(x)+val(y)!==13))return false;
 for(const p of [a,b].filter(Boolean)){if(p.type==='waste')s.waste.pop();else s.rows[p.row][p.col]=null;}s.moves++;s.win=s.rows.every(r=>r.every(c=>c===null));return true;}
function pyrDraw(s){if(!s.stock.length)return false;s.waste.push(s.stock.pop());s.moves++;return true;}
const normalPower=c=>rank(c)===0?13:rank(c);
function belotePower(c,trump){if(suit(c)===trump)return [0,0,0,0,0,0,1,2,7,5,8,3,4][rank(c)]+(rank(c)===0?6:0);return [8,0,0,0,0,0,1,2,3,7,4,5,6][rank(c)];}
function cardPower(s,c){return s.kind==='belote'?belotePower(c,s.trump):normalPower(c);}
function trickWinner(s){if(!s.trick.length)return null;const lead=suit(s.trick[0].card);let best=s.trick[0];for(const item of s.trick.slice(1)){const a=suit(item.card),b=suit(best.card);if((s.kind!=='coeurs'&&a===s.trump&&b!==s.trump)||(a===b&&cardPower(s,item.card)>cardPower(s,best.card)))best=item;}return best.seat;}
function trickGame(kind){
 let d=kind==='belote'?shuffle(Array.from({length:52},(_,i)=>i).filter(c=>rank(c)===0||rank(c)>=6)):deck();
 const hands=Array.from({length:4},()=>[]);d.forEach((c,i)=>hands[i%4].push(c));
 const s={kind,hands,turn:kind==='coeurs'?hands.findIndex(h=>h.includes(40)):0,trump:kind==='coeurs'?-1:suit(d.at(-1)),trick:[],last:[],score:[0,0,0,0],tricks:0,hearts:false,win:false,belote:[[],[],[],[]]};
 if(s.turn<0)s.turn=0;
 return s;
}
function legalTrick(s){
 const hand=s.hands[s.turn];if(!hand.length)return [];
 if(!s.trick.length){
  if(s.kind==='coeurs'&&s.tricks===0&&hand.includes(40))return [40];
  if(s.kind==='coeurs'&&!s.hearts&&hand.some(c=>suit(c)!==1))return hand.filter(c=>suit(c)!==1);
  return hand.slice();
 }
 const lead=suit(s.trick[0].card),follows=hand.filter(c=>suit(c)===lead);
 if(s.kind==='coeurs'){
  if(follows.length)return follows;
  if(s.tricks===0&&hand.some(c=>suit(c)!==1&&c!==11))return hand.filter(c=>suit(c)!==1&&c!==11);
  return hand.slice();
 }
 if(s.kind==='whist')return follows.length?follows:hand.slice();
 // Belote: follow; if lead is trump, rise when possible, even over partner.
 const max=Math.max(-1,...s.trick.filter(x=>suit(x.card)===s.trump).map(x=>cardPower(s,x.card)));
 const trumps=hand.filter(c=>suit(c)===s.trump),rise=trumps.filter(c=>cardPower(s,c)>max);
 if(follows.length)return lead===s.trump&&rise.length?rise:follows;
 const winner=trickWinner(s);if(winner%2===s.turn%2)return hand.slice();
 if(trumps.length)return rise.length?rise:trumps;
 return hand.slice();
}
function trickPoints(s,c){if(s.kind==='coeurs')return suit(c)===1?1:c===11?13:0;if(s.kind==='whist')return 0;const r=rank(c);return (suit(c)===s.trump?[11,0,0,0,0,0,0,0,14,10,20,3,4]:[11,0,0,0,0,0,0,0,0,10,2,3,4])[r];}
function trickPlay(s,c){
 if(s.win||s.trick.length===4||!legalTrick(s).includes(c))return false;
 const seat=s.turn;s.hands[seat].splice(s.hands[seat].indexOf(c),1);
 s.trick.push({card:c,seat});if(suit(c)===1)s.hearts=true;
 if(s.kind==='belote'&&suit(c)===s.trump&&[11,12].includes(rank(c)))s.belote[seat].push(c);
 if(s.trick.length<4)s.turn=(seat+1)%4;return true;
}
function finishTrick(s){
 if(s.trick.length!==4)return false;const winner=trickWinner(s);s.tricks++;
 s.score[winner]+=s.kind==='whist'?1:s.trick.reduce((n,x)=>n+trickPoints(s,x.card),0);
 if(s.kind==='belote'&&s.tricks===8)s.score[winner]+=10;
 s.last=s.trick.slice();s.trick=[];s.turn=winner;
 if(s.hands.every(h=>!h.length)){
  if(s.kind==='coeurs'&&s.score.includes(26)){const m=s.score.indexOf(26);s.score=s.score.map((x,i)=>i===m?0:26);}
  if(s.kind==='belote')s.belote.forEach((a,i)=>{if(a.length===2)s.score[i]+=20;});
  s.win=true;
 }
 return true;
}
function botCard(s){const legal=legalTrick(s);if(!legal.length)return null;const sorted=legal.slice().sort((a,b)=>cardPower(s,a)-cardPower(s,b));
 if(s.kind==='coeurs'){if(s.trick.length&&suit(legal[0])!==suit(s.trick[0].card)){return legal.includes(11)?11:legal.filter(c=>suit(c)===1).sort((a,b)=>normalPower(b)-normalPower(a))[0]??sorted.at(-1);}return sorted[0];}
 if(s.trick.length&&trickWinner(s)%2===s.turn%2)return sorted[0];
 return sorted.at(-1);
}
if(typeof module!=='undefined'&&module.exports){module.exports={freecell,spider,pyramid,freeMove,spiderMove,spiderDeal,pyrRemove,pyrDraw,trickGame,legalTrick,trickPlay,finishTrick,botCard,rank,suit,val,trickWinner};return;}
const root=document.querySelector('[data-card-classic]');if(!root)return;
const $=id=>document.getElementById(id),kind=root.dataset.cardClassic,board=$('cc-board');
let s,selected=null,history=[],timer=null,gen=0;
const solo=['freecell','spider','pyramide'].includes(kind);
const names=['Toi','Robot 1','Partenaire / Robot 2','Robot 3'];
const elem=(tag,text,cls)=>{const a=document.createElement(tag);if(text!==undefined)a.textContent=text;if(cls)a.className=cls;return a;};
function btn(text,fn,cls){const b=elem('button',text,cls);b.type='button';b.onclick=fn;return b;}
function card(c,fn,chosen=false,back=false,disabled=false){const e=fn?btn('',fn):elem('div');if(!back)e.dataset.motionKey=String(c);e.className='cc-card'+(red(c)?' red':'')+(chosen?' chosen':'')+(back?' cc-back':'');e.append(elem('strong',back?'PB':RANKS[rank(c)]),elem('small',back?'':SUITS[suit(c)]));if(fn){e.disabled=disabled;e.setAttribute('aria-label',back?'Carte retournée':RANKS[rank(c)]+' '+SUITS[suit(c)]);}return e;}
function same(a,b){return a&&b&&a.type===b.type&&a.col===b.col&&a.index===b.index&&a.row===b.row;}
function doMove(fn){const snapshot=copy(s);if(fn()){history.push(snapshot);if(history.length>100)history.shift();selected=null;render();return true;}return false;}
function pickFree(at){if(selected&&same(selected,at)){selected=null;render();return;}if(selected&&doMove(()=>freeMove(s,selected,at)))return;if(at.type==='cell'&&s.cells[at.col]!==null||at.type==='col'&&s.cols[at.col].length&&freeRun(s.cols[at.col].slice(at.index))){selected=at;render();}}
function freecellUI(){const upper=elem('div',undefined,'cc-upper');for(let i=0;i<4;i++){const at={type:'cell',col:i};const div=elem('div');div.append(elem('label','Libre '+(i+1)),s.cells[i]!==null?card(s.cells[i],()=>pickFree(at),same(selected,at)):btn('+',()=>pickFree(at),'cc-slot'));upper.append(div);}
 for(let i=0;i<4;i++){const at={type:'found',col:i};const div=elem('div');div.append(elem('label',SUITS[i]),s.found[i].length?card(s.found[i].at(-1),()=>pickFree(at)):btn('A',()=>pickFree(at),'cc-slot'));upper.append(div);}board.append(upper);
 const cols=elem('div',undefined,'cc-columns');cols.style.setProperty('--cols','8');for(let i=0;i<8;i++){const div=elem('div',undefined,'cc-column');const col=s.cols[i];if(!col.length)div.append(btn('+',()=>pickFree({type:'col',col:i,index:0}),'cc-slot'));else col.forEach((c,j)=>{const at={type:'col',col:i,index:j};div.append(card(c,()=>pickFree(at),same(selected,at)));});cols.append(div);}board.append(cols);}
function pickSpider(at){if(selected&&same(selected,at)){selected=null;render();return;}if(selected&&doMove(()=>spiderMove(s,selected,at)))return;if(spiderRun(s.cols[at.col].slice(at.index))){selected=at;render();}}
function spiderUI(){const actions=elem('div',undefined,'cc-actions');const draw=btn('Distribuer ('+s.stock.length/10+')',()=>doMove(()=>spiderDeal(s)));draw.disabled=!s.stock.length||s.cols.some(c=>!c.length);actions.append(draw,elem('span',s.completed+'/8 suites'));board.append(actions);const cols=elem('div',undefined,'cc-columns');cols.style.setProperty('--cols','10');s.cols.forEach((col,i)=>{const div=elem('div',undefined,'cc-column');if(!col.length)div.append(btn('+',()=>pickSpider({type:'col',col:i,index:0}),'cc-slot'));else col.forEach((x,j)=>{const at={type:'col',col:i,index:j};div.append(card(x.c,()=>pickSpider(at),same(selected,at),!x.up,!x.up));});cols.append(div);});board.append(cols);}
function pickPyr(at){if(doMove(()=>pyrRemove(s,at)))return;if(selected&&same(selected,at)){selected=null;render();return;}if(selected&&doMove(()=>pyrRemove(s,selected,at)))return;selected=at;render();}
function pyramidUI(){const stock=elem('div',undefined,'cc-stock-row'),a=elem('div'),b=elem('div');a.append(elem('label',s.stock.length+' cartes'),s.stock.length?card(s.stock[0],()=>doMove(()=>pyrDraw(s)),false,true):btn('Vide',()=>{},'cc-slot'));b.append(elem('label','Défausse'),s.waste.length?card(s.waste.at(-1),()=>pickPyr({type:'waste'}),selected?.type==='waste'):btn('Vide',()=>{},'cc-slot'));stock.append(a,b);board.append(stock);const pyr=elem('div',undefined,'cc-pyramid');s.rows.forEach((r,i)=>{const row=elem('div',undefined,'cc-pyramid-row');r.forEach((c,j)=>{const d=elem('div'),at={type:'row',row:i,col:j};if(c!==null)d.append(card(c,()=>pickPyr(at),same(selected,at),false,!pyrFree(s,i,j)));row.append(d);});pyr.append(row);});board.append(pyr);}
function trickUI(){const sc=elem('div',undefined,'cc-scores');for(let i=0;i<4;i++)sc.append(elem('span',names[i]+': '+s.score[i]));board.append(sc);if(s.kind!=='coeurs')board.append(elem('h2','Atout : '+SUITS[s.trump]));const trick=elem('div',undefined,'cc-trick');for(let i=0;i<4;i++){const d=elem('div');d.append(elem('label',names[i]));const t=s.trick.find(t=>t.seat===i);if(t)d.append(card(t.card));else d.append(elem('span','·'));trick.append(d);}board.append(trick);board.append(elem('h2','Ta main'));const hand=elem('div',undefined,'cc-hand'),legal=s.turn===0&&s.trick.length<4&&!s.win?legalTrick(s):[];s.hands[0].slice().sort((a,b)=>suit(a)-suit(b)||val(a)-val(b)).forEach(c=>hand.append(card(c,()=>{if(s.turn===0&&trickPlay(s,c))render();},false,false,!legal.includes(c))));board.append(hand);}
function results(){if(solo)return 'Bravo, partie gagnée !';if(kind==='coeurs'){const min=Math.min(...s.score);return names.filter((_,i)=>s.score[i]===min).join(' et ')+' gagne(nt), '+min+' points.';}const a=s.score[0]+s.score[2],b=s.score[1]+s.score[3];if(kind==='whist')return a>b?'Ton équipe gagne : '+(a-6)+' point(s), '+a+' plis':'Les robots gagnent : '+(b-6)+' point(s), '+b+' plis';return a===b?'Égalité : '+a+' à '+b:a>b?'Ton équipe gagne : '+a+' à '+b:'Les robots gagnent : '+b+' à '+a;}
function render(){clearTimeout(timer);board.replaceChildren();if(kind==='freecell')freecellUI();else if(kind==='spider')spiderUI();else if(kind==='pyramide')pyramidUI();else trickUI();
 $('cc-undo').hidden=!solo;$('cc-undo').disabled=!history.length;$('cc-result').hidden=!s.win;
 if(s.win){$('cc-status').textContent='Partie terminée';$('cc-winner').textContent=results();const a=s.score?.[0]+s.score?.[2],b=s.score?.[1]+s.score?.[3];const winners=kind==='coeurs'?s.score.filter(x=>x===Math.min(...s.score)).length:0;const outcome=solo?'win':kind==='coeurs'?(s.score[0]===Math.min(...s.score)?(winners>1?'draw':'win'):'loss'):(a===b?'draw':a>b?'win':'loss');window.PlayBedMotion?.result($('cc-winner'),outcome,kind==='coeurs'&&outcome==='draw'?'Tu es premier ex æquo !':null);return;}
 window.PlayBedMotion?.result($('cc-winner'));
 $('cc-status').textContent=solo?s.moves+' déplacement(s) · '+(selected?'Choisis une destination':'Choisis une carte'):(s.trick.length===4?names[trickWinner(s)]+' remporte le pli':names[s.turn]+' joue')+' · '+s.tricks+' plis';
 if(!solo&&(s.trick.length===4||s.turn!==0)){const g=gen;timer=setTimeout(()=>{if(g!==gen)return;if(s.trick.length===4)finishTrick(s);else trickPlay(s,botCard(s));render();},s.trick.length===4?850:360);}}
function start(){clearTimeout(timer);gen++;history=[];selected=null;s=kind==='freecell'?freecell():kind==='spider'?spider(Number($('cc-level').value)):kind==='pyramide'?pyramid():trickGame(kind);render();}
$('cc-new').onclick=start;$('cc-again').onclick=start;$('cc-undo').onclick=()=>{if(history.length){s=history.pop();selected=null;render();}};if($('cc-level'))$('cc-level').onchange=start;start();
})();
