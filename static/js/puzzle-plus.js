(() => {
 'use strict';
 function shuffle(a,r=Math.random){for(let i=a.length-1;i>0;i--){let j=Math.floor(r()*(i+1));[a[i],a[j]]=[a[j],a[i]];}return a;}
 const TANGRAM_BASE=[[[0,0],[4,0],[2,2]],[[0,0],[0,4],[2,2]],[[4,4],[4,2],[2,4]],[[4,0],[4,2],[3,1]],[[1,3],[2,2],[3,3]],[[2,2],[3,1],[4,2],[3,3]],[[0,4],[2,4],[3,3],[1,3]]];
 const COLORS=['#e78a64','#569ea0','#e3c85c','#8ab477','#bd8cb2','#7799bd','#d86868'];
 function tangram(index){
  const targets=TANGRAM_BASE.map(p=>p.map(c=>c.slice()));
  if(index>=1)targets[0]=[[4,0],[4,4],[6,2]];
  if(index>=2)targets[1]=[[0,4],[4,4],[2,6]];
  return targets;
 }
 function centered(points){const center=points.reduce((s,p)=>[s[0]+p[0]/points.length,s[1]+p[1]/points.length],[0,0]);return points.map(p=>[p[0]-center[0],p[1]-center[1]]);}
 function rotation(points,turn){const r=turn*Math.PI/4,c=Math.cos(r),s=Math.sin(r);return points.map(([x,y])=>[x*c-y*s,x*s+y*c]);}
 function signature(points){return centered(points).map(([x,y])=>Math.round(x*1000)+','+Math.round(y*1000)).sort().join(';');}
 function fits(piece,turn,target){return signature(rotation(centered(TANGRAM_BASE[piece]),turn))===signature(target);}
 const DIRS=[[0,-1,1,4],[1,0,2,8],[0,1,4,1],[-1,0,8,2]];
 function pipeRotate(mask){return ((mask<<1)&15)|(mask>>3);}
 function pipeNeighbors(i,n){const x=i%n,y=Math.floor(i/n);return DIRS.map(([dx,dy,bit,back])=>[x+dx,y+dy,bit,back]).filter(([x,y])=>x>=0&&x<n&&y>=0&&y<n).map(([x,y,bit,back])=>[y*n+x,bit,back]);}
 function pipeCheck(masks,n){
  let leaks=0;const lit=new Set([0]),queue=[0];
  masks.forEach((mask,i)=>{const near=pipeNeighbors(i,n);for(const [,,bit] of DIRS)if(mask&bit){const edge=near.find(a=>a[1]===bit);if(!edge||!(masks[edge[0]]&edge[2]))leaks++;}});
  while(queue.length){const i=queue.pop();for(const [j,bit,back] of pipeNeighbors(i,n))if((masks[i]&bit)&&(masks[j]&back)&&!lit.has(j)){lit.add(j);queue.push(j);}}
  return {leaks,lit,won:leaks===0&&lit.size===masks.length};
 }
 function pipeNetwork(n,random=Math.random){
  const solution=Array(n*n).fill(0),seen=new Set([0]),stack=[0];
  while(stack.length){const i=stack.at(-1),choices=pipeNeighbors(i,n).filter(a=>!seen.has(a[0]));if(!choices.length){stack.pop();continue;}
   const [j,bit,back]=choices[Math.floor(random()*choices.length)];solution[i]|=bit;solution[j]|=back;seen.add(j);stack.push(j);
  }
  const masks=solution.map(mask=>{let r=Math.floor(random()*4);while(r--)mask=pipeRotate(mask);return mask;});
  if(pipeCheck(masks,n).won)masks[0]=pipeRotate(masks[0]);
  return {solution,masks};
 }
 function jigsaw(n,random=Math.random){const a=shuffle(Array.from({length:n*n},(_,i)=>i),random);if(a.every((v,i)=>v===i))[a[0],a[1]]=[a[1],a[0]];return a;}
 function swap(a,i,j){const b=a.slice();[b[i],b[j]]=[b[j],b[i]];return b;}
 function solvedPuzzle(a){return a.every((v,i)=>v===i);}
 function latinRelations(solution,n){
  const out=[];for(let i=0;i<n*n;i++){if(i%n<n-1)out.push([i,i+1,solution[i]<solution[i+1]?-1:1]);if(i+n<n*n)out.push([i,i+n,solution[i]<solution[i+n]?-1:1]);}return out;
 }
 function latinOptions(board,n,relations,i){
  const row=Math.floor(i/n),col=i%n;
  return Array.from({length:n},(_,k)=>k+1).filter(v=>{
   for(let j=0;j<n;j++)if((row*n+j!==i&&board[row*n+j]===v)||(j*n+col!==i&&board[j*n+col]===v))return false;
   for(const [a,b,sign] of relations){
    if(a===i){if(board[b]&&Math.sign(v-board[b])!==sign)return false;if(!board[b]&&((sign<0&&v===n)||(sign>0&&v===1)))return false;}
    if(b===i){if(board[a]&&Math.sign(board[a]-v)!==sign)return false;if(!board[a]&&((sign>0&&v===n)||(sign<0&&v===1)))return false;}
   }
   return true;
  });
 }
 function latinSolve(board,n,relations,limit=2){
  board=board.slice();if(board.some((v,i)=>v&&!latinOptions(board,n,relations,i).includes(v)))return {count:0,solution:null};
  let count=0,solution=null;
  function search(){
   if(count>=limit)return;
   let pos=-1,choices=null;
   for(let i=0;i<board.length;i++)if(!board[i]){const opts=latinOptions(board,n,relations,i);if(!opts.length)return;if(!choices||opts.length<choices.length){pos=i;choices=opts;if(opts.length===1)break;}}
   if(pos<0){count++;if(!solution)solution=board.slice();return;}
   for(const v of choices){board[pos]=v;search();board[pos]=0;if(count>=limit)return;}
  }
  search();return {count,solution};
 }
 function futoshiki(n,random=Math.random){
  const a=shuffle(Array.from({length:n},(_,i)=>i),random),b=shuffle(Array.from({length:n},(_,i)=>i),random),digits=shuffle(Array.from({length:n},(_,i)=>i+1),random);
  const solution=Array.from({length:n*n},(_,i)=>digits[(a[Math.floor(i/n)]+b[i%n])%n]);
  let givens=solution.slice(),relations=latinRelations(solution,n),clues=n*n;
  const target=n===4?4:n===5?5:7;
  for(const i of shuffle(Array.from({length:n*n},(_,i)=>i),random)){if(clues<=target)break;givens[i]=0;if(latinSolve(givens,n,relations).count===1)clues--;else givens[i]=solution[i];}
  for(const relation of shuffle(relations.slice(),random)){if(relations.length<=n*n-2)break;const shorter=relations.filter(r=>r!==relation);if(latinSolve(givens,n,shorter).count===1)relations=shorter;}
  return {n,givens,relations,solution};
 }
 const KAKURO=[
  ['####','#71#','#83#','####'],
  ['#####','#124#','#358#','#####'],
  ['######','#93###','#1598#','###57#','######'],
  ['#######','#31#64#','#16#52#','#28431#','##41###','##97###','#######'],
  ['#######','#98#48#','#86#24#','#52619#','##53###','##14###','#######'],
 ];
 function kakuro(index){
  const rows=KAKURO[index],w=rows[0].length,h=rows.length,solution=rows.join('').split('').map(v=>v==='#'?-1:Number(v)),runs=[];
  for(let i=0;i<solution.length;i++)if(solution[i]===-1){
   for(const [direction,step] of [['right',1],['down',w]]){
    const cells=[];let j=i+step;
    while(j<solution.length&&solution[j]>=0&&(direction==='down'||Math.floor(j/w)===Math.floor(i/w))){cells.push(j);j+=step;}
    if(cells.length)runs.push({clue:i,direction,cells,sum:cells.reduce((s,x)=>s+solution[x],0)});
   }
  }
  return {w,h,solution,runs};
 }
 function kakuroRun(board,run){
  const digits=run.cells.map(i=>board[i]).filter(Boolean),sum=digits.reduce((s,n)=>s+n,0);
  return {bad:new Set(digits).size!==digits.length||sum>run.sum||(sum===run.sum&&digits.length<run.cells.length)||(digits.length===run.cells.length&&sum!==run.sum),done:digits.length===run.cells.length&&sum===run.sum&&new Set(digits).size===digits.length};
 }
 function kakuroWin(board,game){return game.runs.every(r=>kakuroRun(board,r).done);}
 const HASHI=[
 [[0,0,3],[2,0,2],[4,0,3],[0,2,4],[4,2,5],[0,4,2],[2,4,3],[4,4,4]],
 [[0,0,1],[2,0,3],[4,0,2],[0,1,1],[4,1,2],[2,2,1],[0,3,4],[4,3,3],[0,4,2],[2,4,1],[4,4,2]],
 [[0,0,2],[2,0,1],[4,0,2],[6,0,2],[0,2,3],[4,2,4],[6,2,1],[0,4,4],[2,4,6],[4,4,4],[6,4,3],[0,6,2],[2,6,2],[6,6,2]],
 ];
 function hashi(index){
  const nodes=HASHI[index].map(([x,y,n])=>({x,y,n})),edges=[];
  nodes.forEach((a,i)=>nodes.slice(i+1).forEach((b,k)=>{
   const j=i+k+1;
   if(a.x===b.x&&!nodes.some(c=>c.x===a.x&&c.y>Math.min(a.y,b.y)&&c.y<Math.max(a.y,b.y)))edges.push([i,j]);
   else if(a.y===b.y&&!nodes.some(c=>c.y===a.y&&c.x>Math.min(a.x,b.x)&&c.x<Math.max(a.x,b.x)))edges.push([i,j]);
  }));
  return {nodes,edges,w:Math.max(...nodes.map(n=>n.x))+1,h:Math.max(...nodes.map(n=>n.y))+1};
 }
 function crosses(game,e,f){
  const [a,b]=game.edges[e].map(i=>game.nodes[i]),[c,d]=game.edges[f].map(i=>game.nodes[i]);
  if(a.x===b.x&&c.y===d.y)return Math.min(c.x,d.x)<a.x&&a.x<Math.max(c.x,d.x)&&Math.min(a.y,b.y)<c.y&&c.y<Math.max(a.y,b.y);
  if(a.y===b.y&&c.x===d.x)return crosses(game,f,e);
  return false;
 }
 function degrees(game,values){const out=game.nodes.map(()=>0);game.edges.forEach(([a,b],i)=>{out[a]+=values[i];out[b]+=values[i];});return out;}
 function connected(game,values){const seen=new Set([0]),q=[0];while(q.length){const a=q.pop();game.edges.forEach(([x,y],i)=>{if(!values[i])return;const b=x===a?y:y===a?x:-1;if(b>=0&&!seen.has(b)){seen.add(b);q.push(b);}});}return seen.size===game.nodes.length;}
 function hashiWin(game,values){return degrees(game,values).every((n,i)=>n===game.nodes[i].n)&&connected(game,values)&&values.every((v,i)=>!v||!values.some((w,j)=>w&&crosses(game,i,j)));}
 function bridge(game,values,a,b){
  const i=game.edges.findIndex(e=>e.includes(a)&&e.includes(b));if(a===b||i<0)return null;
  const next=values.slice(),count=(next[i]+1)%3;
  if(count&&next.some((v,j)=>v&&crosses(game,i,j)))return null;next[i]=count;return next;
 }
 if(typeof module!=='undefined'&&module.exports){module.exports={TANGRAM_BASE,tangram,centered,rotation,fits,signature,pipeRotate,pipeCheck,pipeNetwork,jigsaw,swap,solvedPuzzle,latinOptions,latinSolve,futoshiki,KAKURO,kakuro,kakuroRun,kakuroWin,HASHI,hashi,crosses,degrees,connected,hashiWin,bridge};return;}
 const shell=document.querySelector('[data-plus]');if(!shell)return;
 const $=id=>document.getElementById(id),board=$('plus-board'),overlay=$('plus-overlay'),status=$('plus-status'),undo=$('plus-undo'),level=$('plus-level'),extra=$('plus-extra');
 const svg=(tag,attrs={})=>{const el=document.createElementNS('http://www.w3.org/2000/svg',tag);Object.entries(attrs).forEach(([k,v])=>el.setAttribute(k,v));return el;};
 function levels(labels){labels.forEach((label,i)=>level.add(new Option(label,String(i))));}
 function stats(a,v,b,w){$('plus-label-a').textContent=a;$('plus-a').textContent=v;$('plus-label-b').textContent=b;$('plus-b').textContent=w;}
 function show(title,detail){window.PlayBedMotion?.result($('plus-result'));
    window.PlayBedMotion?.result($('plus-result'),'win');$('plus-result').textContent=title;$('plus-detail').textContent=detail;overlay.hidden=false;status.textContent=title;$('plus-next').focus();}
 function startOver(){overlay.hidden=true;status.textContent='';}
 function next(){if(level.selectedIndex<level.options.length-1)level.selectedIndex++;}
 $('plus-inspect').addEventListener('click',()=>{overlay.hidden=true;$('plus-reset').focus();});
 function keyboardActivate(el,fn){el.setAttribute('tabindex','0');el.setAttribute('role','button');el.addEventListener('click',fn);el.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();fn();}});}
 const game=shell.dataset.plus;
 if(game==='tangram'){
  levels(['Carré','Flèche','Étoile']);const tray=$('plus-pieces');
  let targets,turns,placed,selection,history,complete;
  function reset(){targets=tangram(Number(level.value));turns=Array.from({length:7},()=>Math.floor(Math.random()*8));placed=Array(7).fill(-1);selection=0;history=[];complete=false;startOver();render(false);}
  function remember(){history.push({turns:turns.slice(),placed:placed.slice(),selection});}
  function render(animate=true){
   const motion=window.PlayBedMotion,origins=new Map();
   if(animate&&motion?.enabled()){
    for(let i=0;i<7;i++){
     const was=board.querySelector('.tangram-target.is-placed[data-motion-key="'+i+'"]'),is=placed.includes(i);
     if(Boolean(was)===is)continue;
     const from=was||tray.querySelector('polygon[data-motion-key="'+i+'"]');
     if(from){motion.stop(from);origins.set(i,motion.snapshot(from));}
    }
   }
   const points=targets.flat(),minX=Math.min(...points.map(p=>p[0])),maxX=Math.max(...points.map(p=>p[0])),minY=Math.min(...points.map(p=>p[1])),maxY=Math.max(...points.map(p=>p[1]));
   const art=svg('svg',{viewBox:[minX-.2,minY-.2,maxX-minX+.4,maxY-minY+.4].join(' ')});
   targets.forEach((shape,i)=>{
    const piece=placed[i],el=svg('polygon',{points:shape.map(p=>p.join(',')).join(' '),class:'tangram-target'+(piece>=0?' is-placed':''),'aria-label':piece<0?'Zone '+(i+1):'Zone '+(i+1)+' occupée','aria-pressed':String(piece>=0)});
    el.dataset.motionKey=String(piece);if(piece>=0)el.style.fill=COLORS[piece];keyboardActivate(el,()=>choose(i));art.append(el);
   });board.replaceChildren(art);tray.replaceChildren();
   TANGRAM_BASE.forEach((shape,i)=>{
    const button=document.createElement('button');button.type='button';button.className='tangram-piece'+(selection===i?' is-selected':'');button.disabled=complete||placed.includes(i);button.setAttribute('aria-label','Pièce '+(i+1)+' angle '+turns[i]*45+' degrés');button.setAttribute('aria-pressed',String(selection===i));
    const icon=svg('svg',{viewBox:'-2.7 -2.7 5.4 5.4'}),poly=svg('polygon',{points:rotation(centered(shape),turns[i]).map(p=>p.join(',')).join(' '),fill:COLORS[i],stroke:'#17292c','stroke-width':'.1'});
    poly.dataset.motionKey=String(i);poly.classList.add('tangram-tray-piece');icon.append(poly);button.append(icon);button.addEventListener('click',()=>{selection=i;status.textContent='Pièce '+(i+1)+' sélectionnée.';render();});tray.append(button);
   });
   for(const [i,source] of origins){
    const to=board.querySelector('.tangram-target.is-placed[data-motion-key="'+i+'"]')||tray.querySelector('polygon[data-motion-key="'+i+'"]');
    motion.slideFrom(to,source,{duration:360});
   }
   stats('Pièces placées',placed.filter(n=>n>=0).length+' / 7','Rotation',selection>=0?turns[selection]*45+'°':'--');undo.disabled=complete||!history.length;extra.disabled=complete||selection<0;
  }
  function choose(i){
   if(complete)return;
   if(placed[i]>=0){remember();selection=placed[i];placed[i]=-1;render();return;}
   if(selection<0){status.textContent='Sélectionne une pièce.';return;}
   if(!fits(selection,turns[selection],targets[i])){status.textContent='La forme ou son orientation ne correspond pas.';return;}
   remember();placed[i]=selection;selection=turns.findIndex((_,p)=>!placed.includes(p));status.textContent='Pièce ajustée.';
   if(placed.every(n=>n>=0)){complete=true;render();show('Silhouette complète !','Les sept pièces sont assemblées.');}else render();
  }
  extra.addEventListener('click',()=>{if(!complete&&selection>=0){remember();turns[selection]=(turns[selection]+1)%8;render();}});
  undo.addEventListener('click',()=>{if(!complete&&history.length){({turns,placed,selection}=history.pop());render();}});
  $('plus-reset').addEventListener('click',reset);level.addEventListener('change',reset);$('plus-next').addEventListener('click',()=>{next();reset();});reset();
 }else if(game==='tuyaux'){
  levels(['4 × 4','5 × 5','6 × 6']);let n,state,history,complete,cells,focusIndex;
  function reset(){
   const wasInGrid=board.contains(document.activeElement);
   n=4+Number(level.value);state=pipeNetwork(n).masks;history=[];complete=false;cells=[];focusIndex=0;startOver();
   board.style.gridTemplateColumns='repeat('+n+',minmax(0,1fr))';board.replaceChildren();
   state.forEach((_,i)=>{const b=document.createElement('button');b.type='button';b.className='pipe-cell'+(i===0?' is-source':'');b.tabIndex=i===focusIndex?0:-1;
    b.addEventListener('focus',()=>moveFocus(i));
    b.addEventListener('click',()=>{if(complete)return;moveFocus(i,true,true);history.push(state.slice());state[i]=pipeRotate(state[i]);render();window.PlayBedMotion?.effect(b.querySelector('svg'),[{rotate:'-90deg'},{rotate:'0deg'}],{duration:185});});
    b.addEventListener('keydown',e=>{const delta={ArrowLeft:-1,ArrowRight:1,ArrowUp:-n,ArrowDown:n}[e.key];if(delta===undefined)return;e.preventDefault();const j=i+delta;if(cells[j]&&!(e.key==='ArrowLeft'&&i%n===0)&&!(e.key==='ArrowRight'&&i%n===n-1))moveFocus(j,true);});
    cells.push(b);board.append(b);
   });render();if(wasInGrid)cells[focusIndex].focus({preventScroll:true});
  }
  function moveFocus(i,focus=false,preventScroll=false){
   if(i!==focusIndex){cells[focusIndex].tabIndex=-1;focusIndex=i;cells[focusIndex].tabIndex=0;}
   if(focus)cells[focusIndex].focus({preventScroll});
  }
  function render(){
   const result=pipeCheck(state,n);
   cells.forEach((b,i)=>{
    b.dataset.motionKey=String(state[i]);b.classList.toggle('is-powered',result.lit.has(i));const s=svg('svg',{viewBox:'0 0 100 100'});
    const d=[];if(state[i]&1)d.push('M50 50 V0');if(state[i]&2)d.push('M50 50 H100');if(state[i]&4)d.push('M50 50 V100');if(state[i]&8)d.push('M50 50 H0');
    s.append(svg('path',{d:d.join(' '),class:'pipe-tube'}),svg('path',{d:d.join(' '),class:'pipe-inner'}),svg('circle',{cx:50,cy:50,r:8,fill:result.lit.has(i)?'#efc76a':'#b8c2ad'}));b.replaceChildren(s);
    const near=pipeNeighbors(i,n),localLeaks=DIRS.filter(([,,bit])=>(state[i]&bit)&&!near.some(([j,edge,back])=>edge===bit&&(state[j]&back))).length;
    b.setAttribute('aria-label','Tuyau '+(i+1)+', ligne '+(Math.floor(i/n)+1)+', colonne '+(i%n+1)+', '+['haut','droite','bas','gauche'].filter((_,j)=>state[i]&(1<<j)).join(', ')+(result.lit.has(i)?', connecté':', non connecté')+(localLeaks?', fuites : '+localLeaks:', sans fuite'));
   });
   stats('Tuyaux connectés',result.lit.size+' / '+state.length,'Fuites',result.leaks);undo.disabled=complete||!history.length;
   if(!complete&&result.won){complete=true;undo.disabled=true;show('Réseau connecté !','Tous les tuyaux sont reliés sans fuite.');}
  }
  undo.addEventListener('click',()=>{if(!complete&&history.length){state=history.pop();render();}});
  $('plus-reset').addEventListener('click',reset);level.addEventListener('change',reset);$('plus-next').addEventListener('click',()=>{next();reset();});reset();
 }else if(game==='puzzle'){
  levels(['3 × 3','4 × 4','5 × 5']);let n,state,history,complete,selection,preview,drag=null;
  function scene(s,index){
   function shape(tag,attrs){s.append(svg(tag,attrs));}
   function path(d,fill){shape('path',{d,fill});}
   if(index===0){
    shape('rect',{width:300,height:300,fill:'#b7d9cf'});shape('circle',{cx:225,cy:72,r:45,fill:'#f0b765'});
    path('M0 160 L77 59 L147 151 L202 102 L300 175 V300 H0 Z','#436c70');
    path('M0 180 L64 141 L130 192 L209 158 L300 185 V300 H0 Z','#72a49a');
    path('M0 203 Q80 178 164 214 T300 203 V300 H0 Z','#e0ca9e');
    path('M0 234 Q86 207 163 247 T300 236 V300 H0 Z','#347b83');
    path('M0 268 Q40 246 90 272 T180 267 T300 273 V300 H0 Z','#b9d9cf');
    shape('path',{d:'M37 213 L81 213 L55 179 Z',fill:'#f7f3e5'});shape('path',{d:'M52 218 H89 L80 225 H55 Z',fill:'#8f543e'});
    shape('path',{d:'M110 62 Q118 51 129 61 Q140 51 149 62 M161 43 Q169 33 177 43 Q185 34 194 43',fill:'none',stroke:'#3d6264','stroke-width':3,'stroke-linecap':'round'});
   }else if(index===1){
    shape('rect',{width:300,height:300,fill:'#e5bda2'});shape('circle',{cx:74,cy:76,r:48,fill:'#f8d879'});
    path('M0 177 L65 141 L110 185 L179 73 L264 178 L300 149 V300 H0 Z','#b06659');
    path('M0 198 Q85 128 161 207 T300 190 V300 H0 Z','#d38b61');
    path('M0 241 Q70 179 153 240 T300 226 V300 H0 Z','#e7b578');
    path('M0 276 Q87 232 147 275 T300 253 V300 H0 Z','#966f53');
    [48,240].forEach((x,i)=>{const y=i?207:229;shape('path',{d:'M'+x+' '+y+' v-48 q0 -9 6 -9 h3 q6 0 6 9 v19 h8 v-12 q0 -6 5 -6 q5 0 5 6 v13 q0 9 -9 9 H'+(x+15)+' v19 Z',fill:'#48674f'});});
    shape('path',{d:'M141 239 L161 219 L181 239 Z',fill:'#f5e4bd'});shape('rect',{x:145,y:238,width:32,height:20,fill:'#a96052'});
   }else{
    shape('rect',{width:300,height:300,fill:'#a8bdd3'});shape('circle',{cx:235,cy:58,r:42,fill:'#ffde9e'});
    const buildings=[[12,132,62,136,'#55727b'],[74,82,57,186,'#927b94'],[131,117,43,151,'#d7a57f'],[174,60,65,208,'#4e637d'],[239,149,61,119,'#c38d77']];
    buildings.forEach(([x,y,w,h,c],i)=>{shape('rect',{x,y,width:w,height:h,fill:c});for(let a=x+8;a<x+w-4;a+=14)for(let b=y+14;b<250;b+=19)shape('rect',{x:a,y:b,width:6,height:10,fill:(a+b+i)%3?'#dce4cb':'#61717b'});});
    path('M0 268 H300 V300 H0 Z','#344651');shape('path',{d:'M0 284 H300',stroke:'#d6c6a0','stroke-width':3,'stroke-dasharray':'18 10'});
    shape('rect',{x:45,y:259,width:48,height:15,rx:4,fill:'#e7b84f'});shape('circle',{cx:57,cy:275,r:5,fill:'#27383d'});shape('circle',{cx:82,cy:275,r:5,fill:'#27383d'});
    shape('path',{d:'M102 80 V49 H110 V80 M195 60 V27 H203 V60',fill:'#4e637d'});
   }
   // Fine engraved marks are part of the original artwork, ensuring even
   // plain-sky puzzle fragments can be distinguished visually.
   const unit=300/n;
   for(let i=0;i<n*n;i++){
    const x=(i%n)*unit+unit*(.18+(i%5)*.11),y=Math.floor(i/n)*unit+unit*(.22+(i%3)*.17);
    shape('path',{d:'M'+x+' '+y+' l'+(unit*(.10+(i%4)*.03))+' '+(unit*((i%2?.04:-.04)))+' m-2 4 l'+(unit*.08)+' -1',stroke:'#273d3a','stroke-width':'1.1','stroke-linecap':'round',opacity:'.22',fill:'none'});
   }
  }
  function imagePart(piece){const unit=300/n,x=piece%n*unit,y=Math.floor(piece/n)*unit,s=svg('svg',{viewBox:x+' '+y+' '+unit+' '+unit,preserveAspectRatio:'none','aria-hidden':'true'});scene(s,Number(level.value));return s;}
  function reset(){n=3+Number(level.value);state=jigsaw(n);history=[];complete=false;selection=-1;preview=false;startOver();render();}
  function exchange(i,j){if(complete||i===j||i<0||j<0)return;history.push(state);state=swap(state,i,j);selection=-1;render();}
  function choose(i){if(complete)return;if(selection===i){selection=-1;render();}else if(selection>=0)exchange(selection,i);else{selection=i;render();}}
  function render(){
   board.classList.toggle('is-preview',preview);extra.setAttribute('aria-pressed',String(preview));board.replaceChildren();
   board.style.gridTemplateColumns='repeat('+n+',minmax(0,1fr))';board.style.gridTemplateRows='repeat('+n+',minmax(0,1fr))';
   if(preview){const full=svg('svg',{viewBox:'0 0 300 300'});scene(full,Number(level.value));board.append(full);}
   else state.forEach((piece,i)=>{const b=document.createElement('button');b.type='button';b.draggable=!complete;b.className='jigsaw-cell'+(selection===i?' is-selected':'');b.setAttribute('aria-label','Pièce '+(piece+1)+', position '+(i+1));b.setAttribute('aria-pressed',String(selection===i));const art=imagePart(piece);art.classList.add('jigsaw-piece');art.dataset.motionKey=String(piece);b.append(art);
    b.addEventListener('click',()=>choose(i));b.addEventListener('dragstart',e=>{drag=i;e.dataTransfer.setData('text/plain',String(i));});b.addEventListener('dragover',e=>e.preventDefault());b.addEventListener('drop',e=>{e.preventDefault();if(drag!==null)exchange(drag,i);drag=null;});b.addEventListener('dragend',()=>drag=null);board.append(b);});
   stats('Pièces en place',state.filter((v,i)=>v===i).length+' / '+state.length,'Échanges',history.length);undo.disabled=complete||!history.length;
   if(!complete&&solvedPuzzle(state)){complete=true;undo.disabled=true;show('Image reconstituée !',history.length+' échanges.');}
  }
  extra.addEventListener('click',()=>{preview=!preview;render();});undo.addEventListener('click',()=>{if(!complete&&history.length){state=history.pop();selection=-1;render();}});
  $('plus-reset').addEventListener('click',reset);level.addEventListener('change',reset);$('plus-next').addEventListener('click',()=>{next();reset();});reset();
 }else if(game==='futoshiki'||game==='kakuro'){
  const isFuto=game==='futoshiki';levels(isFuto?['4 × 4','5 × 5','6 × 6']:['Mini 1','Mini 2','Escalier','Classique 1','Classique 2']);
  let model,state,history,selected,cells,complete,w,h;
  function reset(){
   model=isFuto?futoshiki(4+Number(level.value)):kakuro(Number(level.value));w=isFuto?model.n:model.w;h=isFuto?model.n:model.h;
   state=isFuto?model.givens.slice():model.solution.map(v=>v<0?-1:0);history=[];selected=state.indexOf(0);cells=[];complete=false;startOver();board.replaceChildren();
   if(isFuto){
    const template=Array.from({length:w*2-1},(_,i)=>i%2===0?'minmax(0,1fr)':'minmax(12px,.28fr)').join(' ');
    board.style.gridTemplateColumns=template;board.style.gridTemplateRows=template;
    for(let y=0;y<h*2-1;y++)for(let x=0;x<w*2-1;x++){
     if(x%2===0&&y%2===0)board.append(numberCell(y/2*w+x/2,'futo-cell'));
     else{
      const clue=document.createElement('span');clue.className='futo-sign';
      if(y%2===0&&x%2===1){const a=y/2*w+(x-1)/2;const r=model.relations.find(r=>r[0]===a&&r[1]===a+1);if(r)clue.textContent=r[2]<0?'<':'>';}
      if(y%2===1&&x%2===0){const a=(y-1)/2*w+x/2;const r=model.relations.find(r=>r[0]===a&&r[1]===a+w);if(r){clue.textContent=r[2]<0?'<':'>';clue.classList.add('vertical');}}
      board.append(clue);
     }
    }
   }else{
    board.style.gridTemplateColumns='repeat('+w+',minmax(0,1fr))';board.style.gridTemplateRows='repeat('+h+',minmax(0,1fr))';
    state.forEach((v,i)=>{
     if(v!==-1)board.append(numberCell(i,'kak-cell'));
     else{const clue=document.createElement('div');clue.className='kak-clue';model.runs.filter(r=>r.clue===i).forEach(r=>{const span=document.createElement('span');span.className=r.direction;span.textContent=r.sum;clue.classList.add('has-clue');clue.append(span);});board.append(clue);}
    });
   }
   $('plus-keypad').querySelectorAll('[data-number]').forEach(b=>b.hidden=isFuto&&Number(b.dataset.number)>w);
   if(isFuto)$('plus-keypad').style.gridTemplateColumns='repeat('+w+',minmax(0,1fr))';render();
  }
  function numberCell(i,cls){const b=document.createElement('button');b.className=cls;b.type='button';b.addEventListener('click',()=>{selected=i;render();});b.addEventListener('keydown',e=>{const delta={ArrowLeft:-1,ArrowRight:1,ArrowUp:-w,ArrowDown:w}[e.key];if(delta===undefined)return;const j=i+delta;if(cells[j]&&!(e.key==='ArrowLeft'&&i%w===0)&&!(e.key==='ArrowRight'&&i%w===w-1)){e.preventDefault();selected=j;render();cells[j].focus();}});cells[i]=b;return b;}
  function render(){
   cells.forEach((b,i)=>{b.textContent=state[i]||'';const given=isFuto&&model.givens[i];b.classList.toggle('is-given',Boolean(given));b.classList.toggle('is-selected',i===selected);
    const bad=state[i]>0&&(isFuto?!latinOptions(state,w,model.relations,i).includes(state[i]):model.runs.some(r=>r.cells.includes(i)&&kakuroRun(state,r).bad));b.classList.toggle('is-conflict',bad);b.setAttribute('aria-label','Ligne '+(Math.floor(i/w)+1)+', colonne '+(i%w+1)+', '+(state[i]||'vide')+(given?', donnée':''));
   });
   const remaining=state.filter(v=>v===0).length,errors=cells.filter(b=>b.classList.contains('is-conflict')).length;
   stats('Cases restantes',remaining,'Conflits',errors);undo.disabled=complete||!history.length;extra.disabled=complete;
   if(!complete&&!remaining&&!errors&&(isFuto?latinSolve(state,w,model.relations,1).count===1:kakuroWin(state,model))){complete=true;undo.disabled=true;show('Grille résolue !','Toutes les contraintes sont respectées.');}
  }
  function input(v){if(complete||selected<0||(isFuto&&model.givens[selected])||state[selected]===v||(isFuto&&v>w))return;history.push(state.slice());state[selected]=v;render();}
  $('plus-keypad').querySelectorAll('[data-number]').forEach(b=>b.addEventListener('click',()=>input(Number(b.dataset.number))));
  extra.addEventListener('click',()=>input(0));document.addEventListener('keydown',e=>{if(e.target.closest('input,textarea,select')||e.ctrlKey||e.altKey||e.metaKey||!overlay.hidden)return;if(/^[1-9]$/.test(e.key)){e.preventDefault();input(Number(e.key));}else if(e.key==='Backspace'||e.key==='Delete'||e.key==='0'){e.preventDefault();input(0);}});
  undo.addEventListener('click',()=>{if(!complete&&history.length){state=history.pop();render();}});$('plus-reset').addEventListener('click',reset);level.addEventListener('change',reset);$('plus-next').addEventListener('click',()=>{next();reset();});reset();
 }else{
  levels(['8 îles','11 îles','14 îles']);let model,state,history,selected,complete;
  function reset(){model=hashi(Number(level.value));state=model.edges.map(()=>0);history=[];selected=-1;complete=false;startOver();render();}
  function choose(i){
   if(complete)return;
   if(selected===i){selected=-1;render();return;}
   if(selected<0){selected=i;status.textContent='Choisis une autre île alignée.';render();return;}
   const next=bridge(model,state,selected,i);
   if(!next){selected=i;status.textContent='Pont interdit ou îles non voisines.';render();return;}
   history.push({state,selected});state=next;selected=-1;status.textContent='';render();
  }
  function render(){
   const art=svg('svg',{viewBox:'-.65 -.65 '+(model.w+.3)+' '+(model.h+.3)}),counts=degrees(model,state);
   model.edges.forEach(([a,b],i)=>{const p=model.nodes[a],q=model.nodes[b],v=state[i];
    if(!v){art.append(svg('line',{x1:p.x,y1:p.y,x2:q.x,y2:q.y,class:'pont-guide'}));return;}
    const offsets=v===2?[-.1,.1]:[0];offsets.forEach(off=>art.append(svg('line',{x1:p.x+(p.x===q.x?off:0),y1:p.y+(p.y===q.y?off:0),x2:q.x+(p.x===q.x?off:0),y2:q.y+(p.y===q.y?off:0),class:'pont-line'})));
   });
   model.nodes.forEach((p,i)=>{
    const g=svg('g',{class:'pont-island'+(selected===i?' is-selected':'')+(counts[i]===p.n?' is-complete':counts[i]>p.n?' is-over':''),'aria-label':'Île '+(i+1)+', '+counts[i]+' ponts sur '+p.n});
    g.append(svg('circle',{cx:p.x,cy:p.y,r:.36}));const t=svg('text',{x:p.x,y:p.y});t.textContent=p.n;g.append(t);keyboardActivate(g,()=>choose(i));art.append(g);
   });board.replaceChildren(art);
   stats('Îles complètes',counts.filter((n,i)=>n===model.nodes[i].n).length+' / '+model.nodes.length,'Ponts',state.reduce((s,n)=>s+n,0));
   undo.disabled=complete||!history.length;if(!complete&&hashiWin(model,state)){complete=true;undo.disabled=true;show('Archipel connecté !','Toutes les îles sont reliées.');}
  }
  undo.addEventListener('click',()=>{if(!complete&&history.length){({state,selected}=history.pop());render();}});$('plus-reset').addEventListener('click',reset);level.addEventListener('change',reset);$('plus-next').addEventListener('click',()=>{next();reset();});reset();
 }
})();
