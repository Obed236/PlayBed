(() => {
'use strict';
const shuffled=(a,rng=Math.random)=>{a=a.slice();for(let i=a.length-1;i>0;i--){const j=Math.floor(rng()*(i+1));[a[i],a[j]]=[a[j],a[i]];}return a;};
const suits=['Pique','Cœur','Carreau','Trèfle'],ranks=['A','2','3','4','5','6','7','8','9','10','V','D','R'];
const rank=c=>c%13, suit=c=>Math.floor(c/13), power=c=>(rank(c)+11)%13;
const deck=()=>shuffled(Array.from({length:52},(_,i)=>i));
const dominoDeck=()=>{const tiles=[];for(let i=0;i<7;i++)for(let j=i;j<7;j++)tiles.push([i,j]);return shuffled(tiles);};
const sum=a=>a.reduce((n,x)=>n+x,0);
function dominoLegal(s,i,side){const p=s.hands[s.turn][i];if(!p)return false;if(!s.chain.length)return true;const n=side==='left'?s.chain[0][0]:s.chain.at(-1)[1];return p.includes(n);}
function dominoMove(s,i,side){
 if(!dominoLegal(s,i,side))return false;
 const p=s.hands[s.turn].splice(i,1)[0].slice();
 if(!s.chain.length)s.chain.push(p);
 else if(side==='left'){if(p[1]!==s.chain[0][0])p.reverse();s.chain.unshift(p);}
 else {if(p[0]!==s.chain.at(-1)[1])p.reverse();s.chain.push(p);}
 s.pass=0;s.last='pose un domino';if(!s.hands[s.turn].length){s.winner=[s.turn];return true;}
 s.turn=(s.turn+1)%s.hands.length;return true;
}
function dominoDraw(s){if(s.hands[s.turn].some((_,i)=>dominoLegal(s,i,'left')||dominoLegal(s,i,'right')))return false;
 if(s.deck.length){s.hands[s.turn].push(s.deck.pop());s.last='pioche';return true;}
 s.pass++;s.last='passe';if(s.pass>=s.hands.length){const points=s.hands.map(h=>sum(h.flat()));const m=Math.min(...points);s.winner=points.map((n,i)=>n===m?i:-1).filter(i=>i>=0);}
 else s.turn=(s.turn+1)%s.hands.length;return true;}
function validMeld(cards){if(cards.length<3)return false;const rs=cards.map(rank).sort((a,b)=>a-b);return rs.every(r=>r===rs[0])||(cards.every(c=>suit(c)===suit(cards[0]))&&rs.every((r,i)=>!i||r===rs[i-1]+1));}
function allMeld(cards){const n=cards.length;const memo=new Map();const walk=mask=>{if(!mask)return true;if(memo.has(mask))return memo.get(mask);const first=mask&-mask;for(let sub=mask;sub;sub=(sub-1)&mask)if((sub&first)&&validMeld(cards.filter((_,i)=>sub&(1<<i)))&&walk(mask^sub)){memo.set(mask,true);return true;}memo.set(mask,false);return false;};return walk((1<<n)-1);}
function ramiDraw(s,discard){if(s.phase!=='draw')return false;if(discard){if(!s.discard.length)return false;s.hands[s.turn].push(s.discard.pop());}else{if(!s.deck.length){if(s.discard.length<2){s.winner=[];return true;}s.deck=shuffled(s.discard.slice(0,-1));s.discard=s.discard.slice(-1);}s.hands[s.turn].push(s.deck.pop());}
 s.phase='discard';s.last='pioche';return true;}
function ramiDiscard(s,i){if(s.phase!=='discard'||i<0||i>=s.hands[s.turn].length)return false;s.discard.push(s.hands[s.turn].splice(i,1)[0]);s.last='défausse';if(allMeld(s.hands[s.turn]))s.winner=[s.turn];else if(++s.round>=200)s.winner=[];else{s.turn=(s.turn+1)%s.hands.length;s.phase='draw';}return true;}
function potential(hand){let v=0;for(let i=0;i<hand.length;i++)for(let j=i+1;j<hand.length;j++){if(rank(hand[i])===rank(hand[j]))v+=3;if(suit(hand[i])===suit(hand[j])&&Math.abs(rank(hand[i])-rank(hand[j]))<=2)v+=2;}return v;}
function bestDiscard(hand){let best=-1,idx=0;hand.forEach((_,i)=>{const rest=hand.filter((_,j)=>j!==i);const v=allMeld(rest)?999:potential(rest);if(v>best){best=v;idx=i;}});return idx;}
function presNext(s,from){for(let i=1;i<=s.hands.length;i++){const j=(from+i)%s.hands.length;if(s.hands[j].length&&!s.passed.includes(j))return j;}return -1;}
function presLegal(s,ids){if(!ids.length||new Set(ids).size!==ids.length||ids.some(i=>i<0||i>=s.hands[s.turn].length))return false;const cards=ids.map(i=>s.hands[s.turn][i]);return cards.every(c=>rank(c)===rank(cards[0]))&&(!s.trick.length||(cards.length===s.trick.length&&power(cards[0])>power(s.trick[0])));}
function presAdvance(s,from){
 const active=s.hands.map((h,i)=>h.length?i:-1).filter(i=>i>=0);
 if(active.length<=1){s.order.push(...active);s.winner=[s.order[0]];return;}
 const next=presNext(s,from);
 if(next===-1||next===s.leader){const lead=s.hands[s.leader]?.length?s.leader:active.find(i=>i>s.leader)??active[0];s.trick=[];s.passed=[];s.turn=lead;s.leader=lead;s.last='nouveau pli';}
 else s.turn=next;
}
function presPlay(s,ids){if(!presLegal(s,ids))return false;const cards=ids.map(i=>s.hands[s.turn][i]);ids.slice().sort((a,b)=>b-a).forEach(i=>s.hands[s.turn].splice(i,1));const current=s.turn;s.trick=cards;s.leader=current;s.passed=s.passed.filter(i=>i!==current);s.last='pose '+cards.length+' carte(s)';if(!s.hands[current].length)s.order.push(current);presAdvance(s,current);return true;}
function presPass(s){if(!s.trick.length)return false;const from=s.turn;s.passed.push(from);s.last='passe';presAdvance(s,from);return true;}
function create(kind,n,mode){
 const s={kind,mode,turn:0,winner:null,last:'À toi de jouer',hands:[],deck:[],order:[],pass:0,round:0};
 if(kind==='dominos'){s.deck=dominoDeck();const count=n===2?7:5;s.hands=Array.from({length:n},()=>s.deck.splice(-count));s.chain=[];}
 else if(kind==='rami'){s.deck=deck();s.hands=Array.from({length:2},()=>s.deck.splice(-7));s.discard=[s.deck.pop()];s.phase='draw';}
 else {s.deck=deck();s.hands=Array.from({length:n},()=>[]);s.deck.forEach((c,i)=>s.hands[i%n].push(c));s.deck=[];s.trick=[];s.leader=0;s.passed=[];}
 return s;
}
function bot(s){
 if(s.kind==='dominos'){const options=s.hands[s.turn].map((p,i)=>({i,p,left:dominoLegal(s,i,'left'),right:dominoLegal(s,i,'right')})).filter(x=>x.left||x.right).sort((a,b)=>sum(b.p)-sum(a.p));if(options.length)dominoMove(s,options[0].i,options[0].left?'left':'right');else dominoDraw(s);}
 else if(s.kind==='rami'){if(s.phase==='draw'){const h=s.hands[s.turn],top=s.discard.at(-1);ramiDraw(s,top!==undefined&&potential(h.concat(top))>potential(h)+3);}else ramiDiscard(s,bestDiscard(s.hands[s.turn]));}
 else{const h=s.hands[s.turn],groups=Array.from({length:13},(_,r)=>h.map((c,i)=>rank(c)===r?i:-1).filter(i=>i>=0)).filter(a=>a.length).sort((a,b)=>power(h[a[0]])-power(h[b[0]]));const n=s.trick.length||1;const g=groups.map(a=>a.slice(0,n)).find(a=>a.length===n&&presLegal(s,a));if(g)presPlay(s,g);else presPass(s);}
}
if(typeof module!=='undefined'&&module.exports){module.exports={create,dominoMove,dominoDraw,dominoLegal,validMeld,allMeld,ramiDraw,ramiDiscard,presLegal,presPlay,presPass,bot,power};return;}
const root=document.querySelector('[data-tabletop]');if(!root)return;
const $=id=>document.getElementById(id),kind=root.dataset.tabletop;let s=null,shown=null,selected=[],timer=null,gen=0;
const btn=(str,fn)=>{const b=document.createElement('button');b.type='button';b.textContent=str;b.onclick=fn;return b;};
const name=i=>s.mode==='solo'&&i>0?'Robot '+i:'Joueur '+(i+1);
const face=(c,fn)=>{const el=fn?btn('',fn):document.createElement('div');el.dataset.motionKey=String(c);el.className='tt-card'+([1,2].includes(suit(c))?' red':'');const a=document.createElement('strong');a.textContent=ranks[rank(c)];const b=document.createElement('small');b.textContent=suits[suit(c)];el.append(a,b);return el;};
const domino=(d,fn)=>{const el=fn?btn('',fn):document.createElement('div');el.dataset.motionKey=d.slice().sort((a,b)=>a-b).join('-');el.className='tt-domino';for(const n of d){const a=document.createElement('span');a.textContent=n;el.append(a);}return el;};
function action(fn){if(!s||s.winner!==null||(s.mode==='solo'&&s.turn!==0))return;const turn=s.turn;if(fn()){selected=[];if(s.turn!==turn)shown=null;render();}}
function render(){
 if(!s)return;clearTimeout(timer);$('tt-match').hidden=false;$('tt-menu').hidden=true;
 $('tt-players').replaceChildren(...s.hands.map((h,i)=>{const d=document.createElement('div');d.className='tt-player'+(i===s.turn&&s.winner===null?' active':'');const a=document.createElement('strong');a.textContent=name(i);const b=document.createElement('small');b.textContent=h.length+(kind==='dominos'?' pièce(s)':' carte(s)');d.append(a,b);return d;}));
 $('tt-status').textContent=s.winner!==null?'Manche terminée':name(s.turn)+' joue · '+s.last;
 const board=$('tt-board');board.replaceChildren();if(kind==='dominos'){const l=document.createElement('div');l.className='tt-board-label';l.textContent=s.chain.length?'Extrémités : '+s.chain[0][0]+' et '+s.chain.at(-1)[1]:'La chaîne est vide';const chain=document.createElement('div');chain.className='tt-chain';chain.append(...s.chain.map(d=>domino(d)));board.append(l,chain);}
 else if(kind==='rami'){const l=document.createElement('div');l.className='tt-board-label';l.textContent='Défausse visible · '+s.deck.length+' cartes au talon';board.append(l);if(s.discard.length)board.append(face(s.discard.at(-1)));}
 else {const l=document.createElement('div');l.className='tt-board-label';l.textContent=s.trick.length?'Combinaison à battre':'Nouveau pli';board.append(l,...s.trick.map(c=>face(c)));}
 $('tt-result').hidden=s.winner===null;
 if(s.winner!==null){const tied=s.winner.length>1,empty=!s.winner.length;const outcome=empty?'draw':s.mode==='solo'?(s.winner.includes(0)?(tied?'draw':'win'):'loss'):(tied?'draw':'win');const label=s.mode==='solo'&&tied&&s.winner.includes(0)?'Tu es premier ex æquo !':s.mode==='local'&&!empty?(tied?'Ex æquo : '+s.winner.map(name).join(' et '):'Victoire de '+name(s.winner[0])):null;window.PlayBedMotion?.result($('tt-winner'),outcome,label);$('tt-winner').textContent=s.winner.length?s.winner.map(name).join(' et ')+' gagne !'+(kind==='president'?' Classement : '+s.order.map(name).join(', '):''):'Match nul';$('tt-handoff').hidden=true;$('tt-hand-panel').hidden=true;return;}
 window.PlayBedMotion?.result($('tt-winner'));
 const robot=s.mode==='solo'&&s.turn!==0, hidden=s.mode==='local'&&shown!==s.turn;
 $('tt-handoff').hidden=!hidden;$('tt-handoff-title').textContent='Passe le téléphone à '+name(s.turn);
 $('tt-hand-panel').hidden=hidden||robot;$('tt-hand').replaceChildren();$('tt-controls').replaceChildren();
 if(robot){const local=gen;timer=setTimeout(()=>{if(local===gen&&s&&s.winner===null){bot(s);render();}},350);return;}if(hidden)return;
 const hand=s.hands[s.turn];$('tt-hand').replaceChildren(...hand.map((c,i)=>{const b=(kind==='dominos'?domino:face)(c,()=>{if(kind==='president'){if(selected.includes(i))selected=selected.filter(j=>j!==i);else selected.push(i);}else selected=[i];render();});b.classList.toggle('chosen',selected.includes(i));return b;}));
 const i=selected[0]??-1, controls=$('tt-controls');
 if(kind==='dominos'){const l=btn('Poser à gauche',()=>action(()=>dominoMove(s,i,'left'))),r=btn('Poser à droite',()=>action(()=>dominoMove(s,i,'right'))),d=btn(s.deck.length?'Piocher ('+s.deck.length+')':'Passer',()=>action(()=>dominoDraw(s)));l.disabled=!dominoLegal(s,i,'left');r.disabled=!dominoLegal(s,i,'right');d.disabled=hand.some((_,j)=>dominoLegal(s,j,'left')||dominoLegal(s,j,'right'));controls.append(l,r,d);}
 else if(kind==='rami'){if(s.phase==='draw'){const a=btn('Piocher au talon',()=>action(()=>ramiDraw(s,false))),b=btn('Prendre la défausse',()=>action(()=>ramiDraw(s,true)));b.disabled=!s.discard.length;controls.append(a,b);}else{const b=btn('Défausser la carte',()=>action(()=>ramiDiscard(s,i)));b.disabled=i<0;controls.append(b);}}
 else{const b=btn('Jouer la sélection',()=>action(()=>presPlay(s,selected))),p=btn('Passer',()=>action(()=>presPass(s)));b.disabled=!presLegal(s,selected);p.disabled=!s.trick.length;controls.append(b,p);}
}
function start(mode,n){gen++;clearTimeout(timer);s=create(kind,n,mode);shown=null;selected=[];render();}
root.querySelectorAll('[data-mode]').forEach(b=>b.onclick=()=>start(b.dataset.mode,Number($('tt-count')?.value||2)));
$('tt-reveal').onclick=()=>{shown=s.turn;render();};$('tt-back').onclick=()=>{gen++;clearTimeout(timer);s=null;$('tt-match').hidden=true;$('tt-menu').hidden=false;};
$('tt-restart').onclick=()=>start(s.mode,s.hands.length);
})();
