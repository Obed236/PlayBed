(() => {
'use strict';
const randomInt=(n,rng=Math.random)=>Math.floor(rng()*n);
const lines=[[0,1,2],[3,4,5],[6,7,8],[0,3,6],[1,4,7],[2,5,8],[0,4,8],[2,4,6]];
function ticWinner(b){for(const line of lines)if(b[line[0]]&&line.every(i=>b[i]===b[line[0]]))return {winner:b[line[0]],line};return b.every(Boolean)?{winner:'draw',line:[]}:null;}
function ticBot(b,side='O'){
 const other=side==='X'?'O':'X';
 function score(board,turn,depth){const w=ticWinner(board);if(w)return w.winner==='draw'?0:w.winner===side?10-depth:depth-10;let best=turn===side?-99:99;for(let i=0;i<9;i++)if(!board[i]){board[i]=turn;const n=score(board,turn===side?other:side,depth+1);board[i]='';best=turn===side?Math.max(best,n):Math.min(best,n);}return best;}
 let best=-99,move=-1;for(const i of [4,0,2,6,8,1,3,5,7])if(!b[i]){b[i]=side;const s=score(b,other,1);b[i]='';if(s>best){best=s;move=i;}}return move;
}
function codeFeedback(secret,guess){let exact=0;const a=Array(6).fill(0),b=a.slice();for(let i=0;i<4;i++){if(secret[i]===guess[i])exact++;else{a[secret[i]]++;b[guess[i]]++;}}return {exact,near:a.reduce((sum,n,i)=>sum+Math.min(n,b[i]),0)};}
function adjacent(a,b,w){return Math.abs(Math.floor(a/w)-Math.floor(b/w))+Math.abs(a%w-b%w)===1;}
function solvedTaquin(b){return b.every((v,i)=>v===(i===b.length-1?0:i+1));}
function scrambleTaquin(n,rng=Math.random){const b=Array.from({length:n*n},(_,i)=>(i+1)%(n*n));let z=b.length-1,previous=-1;for(let i=0;i<n*n*25;i++){const opts=b.map((_,j)=>j).filter(j=>adjacent(j,z,n)&&j!==previous);const j=opts[randomInt(opts.length,rng)];[b[z],b[j]]=[b[j],b[z]];previous=z;z=j;}if(solvedTaquin(b)){const j=z-1;[b[z],b[j]]=[b[j],b[z]];}return b;}
function matchSet(board,w=8){const set=new Set();for(let r=0;r<w;r++)for(let c=0;c<w;c++){const i=r*w+c,v=board[i];if(c<=w-3&&v===board[i+1]&&v===board[i+2]){let j=c;while(j<w&&board[r*w+j]===v)set.add(r*w+j++);}if(r<=w-3&&v===board[i+w]&&v===board[i+2*w]){let j=r;while(j<w&&board[j*w+c]===v)set.add(j++*w+c);}}return set;}
function swap(b,a,c){const n=b.slice();[n[a],n[c]]=[n[c],n[a]];return n;}
function matchMove(b,w=8){for(let i=0;i<b.length;i++)for(const j of [i+1,i+w])if(j<b.length&&adjacent(i,j,w)&&matchSet(swap(b,i,j),w).size)return [i,j];return null;}
function matchBoard(w=8,rng=Math.random){for(let tries=0;tries<100;tries++){const b=[];for(let i=0;i<w*w;i++){const candidates=[0,1,2,3,4,5].filter(v=>!(i%w>=2&&b[i-1]===v&&b[i-2]===v)&&!(i>=2*w&&b[i-w]===v&&b[i-2*w]===v));b.push(candidates[randomInt(candidates.length,rng)]);}if(matchMove(b,w))return b;}return null;}
function collapse(board,set,w=8,rng=Math.random){const b=board.slice();for(let c=0;c<w;c++){const keep=[];for(let r=w-1;r>=0;r--)if(!set.has(r*w+c))keep.push(b[r*w+c]);for(let r=w-1;r>=0;r--)b[r*w+c]=keep.length?keep.shift():randomInt(6,rng);}return b;}
const scoreRows=['As','Deux','Trois','Quatre','Cinq','Six','Brelan','Carré','Full','Petite suite','Grande suite','Yams','Chance'];
function yamsScore(d,key){const counts=Array.from({length:6},(_,i)=>d.filter(n=>n===i+1).length),sum=d.reduce((a,b)=>a+b,0);if(key<6)return counts[key]*(key+1);if(key===6)return counts.some(c=>c>=3)?sum:0;if(key===7)return counts.some(c=>c>=4)?sum:0;if(key===8)return counts.includes(2)&&counts.includes(3)?25:0;if(key===9)return [0,1,2].some(i=>counts.slice(i,i+4).every(Boolean))?30:0;if(key===10)return [0,1].some(i=>counts.slice(i,i+5).every(Boolean))?40:0;if(key===11)return counts.includes(5)?50:0;return sum;}
function yamsTotal(row){const upper=row.slice(0,6).reduce((a,b)=>a+(b||0),0),bonus=upper>=63?35:0;return {upper,bonus,total:row.reduce((a,b)=>a+(b||0),0)+bonus};}
if(typeof module!=='undefined'&&module.exports){module.exports={ticWinner,ticBot,codeFeedback,adjacent,solvedTaquin,scrambleTaquin,matchSet,swap,matchMove,matchBoard,collapse,yamsScore,yamsTotal};return;}
const root=document.querySelector('[data-casual]');if(!root)return;
const game=root.dataset.casual, field=document.getElementById('casual-field'),actions=document.getElementById('casual-actions'),stats=document.getElementById('casual-stats'),status=document.getElementById('casual-status'),newBtn=document.getElementById('casual-new');
let mode='solo', generation=0, resetGame=()=>{};
function element(tag,cls,text){const el=document.createElement(tag);if(cls)el.className=cls;if(text!==undefined)el.textContent=text;return el;}
function button(text,fn,cls=''){const b=element('button',cls,text);b.type='button';b.addEventListener('click',fn);return b;}
function metrics(...items){stats.replaceChildren(...items.map(([label,value])=>{const el=element('div','casual-stat');el.append(element('span','',label),element('strong','',value));return el;}));}
function bestRead(key){try{return +localStorage.getItem('pb-casual:'+key)||0;}catch{return 0;}}
function bestWrite(key,v,lower=false){const old=bestRead(key);if(!old||(lower?v<old:v>old))try{localStorage.setItem('pb-casual:'+key,String(v));}catch{}return bestRead(key);}
function grid(w,extra=''){const el=element('div','casual-grid '+extra);el.style.gridTemplateColumns=`repeat(${w}, minmax(0,1fr))`;field.replaceChildren(el);return el;}
function modeChange(next){mode=next;root.querySelectorAll('[data-mode]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.mode===mode)));resetGame(true);}
root.querySelectorAll('[data-mode]').forEach(b=>b.addEventListener('click',()=>modeChange(b.dataset.mode)));
newBtn.addEventListener('click',()=>resetGame(true));
if(game==='morpion'){
 let b,turn,wins=[0,0,0],result,waiting=false,first='X';
 function start(clear=false){generation++;if(clear){wins=[0,0,0];first='X';}b=Array(9).fill('');turn=first;result=null;waiting=false;draw();if(mode==='solo'&&turn==='O')bot();}
 function play(i){if(result||b[i]||waiting)return;b[i]=turn;result=ticWinner(b);if(result){wins[result.winner==='X'?0:result.winner==='O'?1:2]++;draw();return;}turn=turn==='X'?'O':'X';draw();if(mode==='solo'&&turn==='O')bot();}
 function bot(){waiting=true;draw();const id=generation;setTimeout(()=>{if(generation!==id)return;waiting=false;play(ticBot(b));},260);}
 function draw(){metrics(['X',wins[0]],['Nuls',wins[2]],['O',wins[1]]);status.textContent=result?(result.winner==='draw'?'Match nul':result.winner+' gagne la manche'):(waiting?'Le robot réfléchit…':'Tour de '+turn);window.PlayBedMotion?.duelResult(status,result?.winner??null,'X',mode,{X:'X',O:'O'},'draw');const g=grid(3);b.forEach((v,i)=>{const c=button(v,()=>play(i),'casual-cell');c.dataset.value=v;c.disabled=Boolean(v||result||waiting);if(result?.line.includes(i))c.classList.add('win');c.setAttribute('aria-label',`Case ${i+1}${v?', '+v:', vide'}`);g.append(c);});actions.replaceChildren();if(result)actions.append(button('Revanche',()=>{first=first==='X'?'O':'X';start(false);},'primary'));}
 resetGame=start;start(true);
}else if(game==='code-secret'){
 const colors=['Rouge','Jaune','Vert','Bleu','Violet','Orange'];let secret,history,guess,done;
 function start(){secret=Array.from({length:4},()=>randomInt(6));history=[];guess=[];done=false;draw();}
 function peg(v){const c=element('span','code-peg',v===undefined?'':colors[v].slice(0,1));if(v!==undefined){c.dataset.color=v;c.setAttribute('aria-label',colors[v]);}return c;}
 function row(values,r,feedback,current=false){const el=element('div','code-row'+(current?' current':''));el.append(element('span','code-number',r));for(let i=0;i<4;i++)el.append(peg(values[i]));const h=element('div','code-hints');for(let i=0;i<4;i++)h.append(element('i',feedback?(i<feedback.exact?'exact':i<feedback.exact+feedback.near?'near':''):''));if(feedback)h.setAttribute('aria-label',`${feedback.exact} bien placées, ${feedback.near} mal placées`);el.append(h);return el;}
 function submit(){if(guess.length!==4||done)return;const feedback=codeFeedback(secret,guess);history.push({guess:guess.slice(),feedback});guess=[];done=feedback.exact===4||history.length===10;if(feedback.exact===4)bestWrite(game,history.length,true);draw();}
 function draw(){metrics(['Essais',`${history.length}/10`],['Record',bestRead(game)||'-']);status.textContent=done?(history.at(-1).feedback.exact===4?'Code trouvé !':'Code révélé'):'Choisis quatre couleurs.';window.PlayBedMotion?.result(status,done?(history.at(-1).feedback.exact===4?'win':'loss'):null);const rows=element('div','casual-code');history.forEach((h,i)=>rows.append(row(h.guess,i+1,h.feedback)));if(!done)rows.append(row(guess,history.length+1,null,true));else rows.append(row(secret,'Code',null));field.replaceChildren(rows);actions.replaceChildren();if(!done){const palette=element('div','code-palette');colors.forEach((name,i)=>{const b=button(name.slice(0,1),()=>{if(guess.length<4){guess.push(i);draw();}},'code-peg');b.dataset.color=i;b.setAttribute('aria-label',name);b.disabled=guess.length===4;palette.append(b);});const erase=button('Effacer',()=>{guess.pop();draw();});erase.disabled=!guess.length;const verify=button('Valider',submit,'primary');verify.disabled=guess.length!==4;actions.append(palette,erase,verify);}else actions.append(button('Rejouer',start,'primary'));actions.append(element('p','code-legend','Indice plein : bonne place. Indice vide : couleur présente, autre place.'));}
 resetGame=start;start();
}else if(game==='taquin'){
 let w,b,moves,done;const size=document.getElementById('casual-size');
 function start(){w=+size.value;b=scrambleTaquin(w);moves=0;done=false;draw();}
 function move(i){if(done||!adjacent(i,b.indexOf(0),w))return;const z=b.indexOf(0);[b[i],b[z]]=[b[z],b[i]];moves++;done=solvedTaquin(b);if(done)bestWrite(game+w,moves,true);draw();}
 function draw(){metrics(['Coups',moves],['Record',bestRead(game+w)||'-']);status.textContent=done?'Grille reconstituée !':'Fais glisser les tuiles vers la case vide.';window.PlayBedMotion?.result(status,done?'win':null);const g=grid(w);b.forEach((v,i)=>{const c=button(v||'',()=>move(i),'casual-cell '+(v?'tile':'empty-tile'));c.disabled=!v||done;c.setAttribute('aria-label',v?`Tuile ${v}`:'Case vide');g.append(c);});actions.replaceChildren();if(done)actions.append(button('Rejouer',start,'primary'));}
 size.addEventListener('change',start);root.addEventListener('keydown',e=>{if(!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.key))return;e.preventDefault();const z=b.indexOf(0),delta={ArrowLeft:1,ArrowRight:-1,ArrowUp:w,ArrowDown:-w}[e.key];if(z+delta>=0&&z+delta<b.length)move(z+delta);});resetGame=start;start();
}else if(game==='match3'){
 const w=8,gemNames=['Rouge','Jaune','Vert','Bleu','Violet','Orange'];let b,selected,moves,level,score,target,total,done,busy;
 function start(clear=true){generation++;if(clear){level=1;total=0;}b=matchBoard(w);selected=null;moves=20;score=0;target=350+(level-1)*150;done=false;busy=false;draw();}
 const gemAt=i=>field.querySelectorAll('.casual-cell')[i]?.querySelector('.casual-gem');
 const gemRects=()=>Array.from(field.querySelectorAll('.casual-cell')).map(e=>e.getBoundingClientRect());
 async function tap(i){
   if(done||busy)return;
   if(selected===null){selected=i;draw();return;}
   if(selected===i){selected=null;draw();return;}
   if(!adjacent(selected,i,w)){selected=i;draw();return;}
   const source=selected,next=swap(b,selected,i);selected=null;
   let matches=matchSet(next,w),motion=window.PlayBedMotion;
   if(!matches.size){status.textContent='Cet échange ne crée pas de ligne.';draw(false);motion?.effect(gemAt(source),[{translate:'-3px 0'},{translate:'3px 0'},{translate:'0 0'}],{duration:135});return;}
   const old=gemRects();b=next;moves--;busy=true;const id=generation;
   if(motion?.enabled()){
     draw();motion.slide(gemAt(i),old[source].left-old[i].left,old[source].top-old[i].top,{duration:145});motion.slide(gemAt(source),old[i].left-old[source].left,old[i].top-old[source].top,{duration:145});
     await new Promise(r=>setTimeout(r,160));if(id!==generation)return;
   }
   let cascade=1;
   while(matches.size&&cascade<=30){
     score+=matches.size*10*cascade;
     if(motion?.enabled()){for(const j of matches)motion.effect(gemAt(j),[{scale:'1',opacity:1},{scale:'.12',opacity:0}],{duration:115});await new Promise(r=>setTimeout(r,115));if(id!==generation)return;}
     for(const j of matches)b[j]=-1;draw();await new Promise(r=>setTimeout(r,60));if(id!==generation)return;
     const origins=gemRects();b=collapse(b,matches,w);draw();
     if(motion?.enabled())for(let c=0;c<w;c++){let dest=w-1;for(let r=w-1;r>=0;r--){const src=r*w+c;if(matches.has(src))continue;const to=dest--*w+c;if(src!==to)motion.slide(gemAt(to),0,origins[src].top-origins[to].top,{duration:145});}for(let r=dest;r>=0;r--){const to=r*w+c;motion.slide(gemAt(to),0,origins[c].top-origins[to].top-Math.max(14,origins[c].height*.65),{duration:145});}}
     await new Promise(r=>setTimeout(r,160));if(id!==generation)return;matches=matchSet(b,w);cascade++;
   }
   if(matches.size||!matchMove(b,w)){b=matchBoard(w);}busy=false;done=moves===0||score>=target;if(done)bestWrite(game,total+score);draw();
 }
 function draw(message=true){metrics(['Niveau',level],['Coups',moves],['Score',`${score}/${target}`]);if(message)status.textContent=done?(score>=target?'Objectif atteint !':'Plus de coups'):(busy?'Cascade…':'Échange deux gemmes voisines.');window.PlayBedMotion?.result(status,done?(score>=target?'win':'loss'):null,done&&score>=target?'Niveau réussi !':null);const g=grid(w,'casual-match');b.forEach((v,i)=>{const c=button('',()=>tap(i),'casual-cell');c.dataset.gem=v;c.disabled=busy||done;c.setAttribute('aria-label',v<0?'Vide':`${gemNames[v]} ${Math.floor(i/w)+1},${i%w+1}`);if(v>=0)c.append(element('span','casual-gem'));if(selected===i)c.classList.add('selected');g.append(c);});actions.replaceChildren();if(done)actions.append(button(score>=target?'Niveau suivant':'Rejouer',()=>{if(score>=target){total+=score;level++;start(false);}else start(true);},'primary'));else actions.append(element('p','code-legend',`Record : ${bestRead(game)} points`));}
 resetGame=start;start(true);
}else if(game==='yams'){
 let sheets,player,dice,held,rolls,done,rolling;const names=()=>mode==='local'?[root.dataset.player,'Joueur 2']:[root.dataset.player];
 function start(){generation++;sheets=names().map(()=>Array(13).fill(null));player=0;dice=[1,1,1,1,1];held=Array(5).fill(false);rolls=0;done=false;rolling=false;draw();}
 function roll(){if(rolls>=3||rolling||done)return;rolling=true;const id=generation;draw();let frames=0;const timer=setInterval(()=>{if(id!==generation){clearInterval(timer);return;}dice=dice.map((v,i)=>held[i]?v:1+randomInt(6));draw();if(++frames>=6){clearInterval(timer);rolling=false;rolls++;draw();}},65);}
 function mark(key){if(!rolls||rolling||done||sheets[player][key]!==null)return;sheets[player][key]=yamsScore(dice,key);if(sheets.every(s=>s.every(v=>v!==null))){done=true;if(mode==='solo')bestWrite(game,yamsTotal(sheets[0]).total);draw();return;}player=(player+1)%sheets.length;rolls=0;held.fill(false);dice.fill(1);draw();}
 function draw(){const totals=sheets.map(yamsTotal);metrics(...totals.map((v,i)=>[names()[i],v.total]),['Lancers',`${rolls}/3`]);status.textContent=done?(sheets.length===1?'Partie terminée !':totals[0].total===totals[1].total?'Égalité !':names()[totals[0].total>totals[1].total?0:1]+' gagne !'):`Tour de ${names()[player]}`;window.PlayBedMotion?.result(status,!done?null:sheets.length===1?'complete':totals[0].total===totals[1].total?'draw':'win',done&&sheets.length>1&&totals[0].total!==totals[1].total?'Victoire de '+names()[totals[0].total>totals[1].total?0:1]:null);const card=element('div','casual-yams'),d=element('div','yams-dice');dice.forEach((v,i)=>{const c=button(rolls||rolling?String(v):'?',()=>{if(rolls&&!rolling){held[i]=!held[i];draw();}},'yams-die'+(held[i]?' held':'')+(rolling&&!held[i]?' rolling':''));c.disabled=done||!rolls||rolling;c.setAttribute('aria-pressed',String(held[i]));c.setAttribute('aria-label',`Dé ${i+1} ${v}${held[i]?', gardé':''}`);d.append(c);});card.append(d);const rollBtn=button(rolls?'Relancer les dés':'Lancer les dés',roll,'primary');rollBtn.disabled=rolls===3||rolling||done;actions.replaceChildren(rollBtn);if(done)actions.append(button('Rejouer',start));const t=element('table','yams-sheet'),thead=element('thead'),tr=element('tr');tr.append(element('th','','Combinaison'));names().forEach((name,i)=>tr.append(element('th',i===player?'active-col':'',name)));tr.append(element('th','','Choix'));thead.append(tr);t.append(thead);const body=element('tbody');scoreRows.forEach((label,key)=>{const r=element('tr');r.append(element('th','',label));sheets.forEach(s=>r.append(element('td','score-cell',s[key]??'·')));const td=element('td'),value=rolls?yamsScore(dice,key):null;const markBtn=button(sheets[player][key]===null&&value!==null?String(value):'·',()=>mark(key));markBtn.disabled=done||rolling||!rolls||sheets[player][key]!==null;markBtn.setAttribute('aria-label',`Marquer ${label}${value!==null?', '+value+' points':''}`);td.append(markBtn);r.append(td);body.append(r);if(key===5){const subtotal=element('tr','upper-total');subtotal.append(element('th','','Bonus haut'));totals.forEach(v=>subtotal.append(element('td','score-cell',v.bonus)));subtotal.append(element('td','','63 → 35'));body.append(subtotal);}});t.append(body);card.append(t);field.replaceChildren(card);}
 resetGame=start;start();
}
})();
