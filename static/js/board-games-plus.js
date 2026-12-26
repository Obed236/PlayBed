(()=>{
"use strict";
const root=document.querySelector("[data-board-plus]");if(!root)return;
const $=s=>root.querySelector(s), game=root.dataset.game, endpoint=root.dataset.endpoint;
const board=$(".bp-board"),menu=$(".bp-menu"),play=$(".bp-play"),resume=$(".bp-resume");
let match=null,saved=root.dataset.resume,busy=false,prefix=[],choices=[];
const firstName=$('[data-player="1"] strong').textContent;
const msg=t=>{const el=$(".bp-error");el.textContent=t||"";el.hidden=!t};
const screen=s=>{menu.hidden=s!==menu;play.hidden=s!==play};
async function api(data,code){
 const res=await fetch(endpoint+(data?"":"?code="+encodeURIComponent(code)),{method:data?"POST":"GET",headers:data?{"Content-Type":"application/json","X-Board-Plus-Token":root.dataset.token}:{},body:data?JSON.stringify(data):undefined,cache:"no-store"});
 let out;try{out=await res.json()}catch{out={}}
 if(!res.ok){const e=new Error(out.error||(res.status===404?"Partie introuvable.":"Connexion interrompue ou coup impossible."));e.status=res.status;throw e}return out
}
async function act(data){
 if(busy)return;busy=true;msg("");
 try{
   const next=await api(data);
   if(match&&next.code===match.code&&window.PlayBedMotion?.enabled()){
     for(const frame of next.motion_frames||[]){
       render({...next,state:frame,wins:match.wins,legal:[]});await window.PlayBedMotion.settle();
     }
   }
   render(next);
 }
 catch(e){msg(e.message)}
 finally{busy=false}
}
function move(m){act({action:"move",code:match.code,revision:match.revision,move:m})}
function el(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e}
function button(index,cls,label){const b=el("button",cls);b.type="button";b.dataset.index=index;b.setAttribute("aria-label",label);b.addEventListener("click",()=>choose(index));return b}
function stone(side){return el("span","bp-stone"+(side===2?" p2":""))}
const candidates=()=>match.legal.filter(m=>prefix.every((v,i)=>v===m[i]));
function choose(i){
 if(busy||!match||match.state.winner!==null)return;
 if(game==="gomoku"||game==="awale"){if(match.legal.some(m=>m[0]===i))move([i]);return}
 if(prefix.length){
   const next=candidates().filter(m=>m[prefix.length]===i);
   if(next.length){
      prefix.push(i);
      if(game==="backgammon"&&prefix.length===2){
         if(next.length===1){move(next[0]);return}
         choices=next;redraw();return
      }
      const complete=next.find(m=>m.length===prefix.length);
      if(complete){move(complete);return}
      redraw();return
   }
 }
 if(match.legal.some(m=>m[0]===i)){prefix=[i];choices=[];redraw()}
}
function toggle(b,i){const target=!choices.length&&prefix.length&&candidates().some(m=>m[prefix.length]===i);b.classList.toggle("target",!!target);b.classList.toggle("selected",prefix.includes(i));b.disabled=choices.length>0||!(target||match.legal.some(m=>m[0]===i))}
function gridLines(n){
 const ns="http://www.w3.org/2000/svg",svg=document.createElementNS(ns,"svg");svg.setAttribute("class","bp-grid-lines");svg.setAttribute("viewBox","0 0 "+n+" "+n);
 for(let i=0;i<n;i++)for(const vertical of [true,false]){
   const l=document.createElementNS(ns,"line");l.setAttribute("x1",vertical?i+.5:.5);l.setAttribute("y1",vertical?.5:i+.5);l.setAttribute("x2",vertical?i+.5:n-.5);l.setAttribute("y2",vertical?n-.5:i+.5);l.setAttribute("stroke","#674c36");l.setAttribute("stroke-width",".85");l.setAttribute("vector-effect","non-scaling-stroke");svg.append(l)
 }board.append(svg)
}
function redraw(){
 const s=match.state;board.replaceChildren();$(".bp-choices").replaceChildren();$(".bp-choices").hidden=!choices.length;
 if(game==="gomoku"){
   gridLines(15);s.board.forEach((v,i)=>{const b=button(i,"","Ligne "+(Math.floor(i/15)+1)+", colonne "+(i%15+1)+(v?", pierre "+(v===1?"noire":"blanche"):", vide"));b.disabled=!match.legal.some(m=>m[0]===i);if(v)b.append(stone(v));if(s.last&&s.last[0]===i)b.classList.add("last");board.append(b)});
 }else if(game==="awale"){
   const top=el("div","bp-awale-total");top.append(el("span","","Camp 2"),el("span","",s.captures[1]+" graines capturées"));board.append(top);
   for(const indices of [[11,10,9,8,7,6],[0,1,2,3,4,5]]){
      const row=el("div","bp-awale-row");
      for(const i of indices){const v=s.board[i],b=button(i,"","Case "+(i+1)+", "+v+" graines");b.disabled=!match.legal.some(m=>m[0]===i);for(let n=0;n<Math.min(v,12);n++){
       const seed=el("i","bp-seed");
       if(s.last?.length===1&&s.last[0]!==i){seed.dataset.motionPath=JSON.stringify([s.last[0],i]);seed.dataset.motionCopy='true';}
       b.append(seed);
      }b.append(el("strong","",v));row.append(b)}
      board.append(row)
   }
   const bottom=el("div","bp-awale-total");bottom.append(el("span","","Camp 1"),el("span","",s.captures[0]+" graines capturées"));board.append(bottom);
 }else if(game==="moulin"){
   for(let r=0;r<3;r++)board.append(el("div","bp-morris-ring r"+r));
   for(const dir of ["n","s","e","w"])board.append(el("div","bp-morris-cross "+dir));
   const b2=s.board.slice();
   if(prefix.length>=2){if(prefix[0]>=0)b2[prefix[0]]=0;b2[prefix[1]]=s.turn}
   for(let i=0;i<24;i++){const r=Math.floor(i/8),p=i%8,a=8+14*r,z=100-a,xy=[[a,a],[50,a],[z,a],[z,50],[z,z],[50,z],[a,z],[a,50]][p];
      const b=button(i,"","Intersection "+(i+1)+(b2[i]?", pion "+(b2[i]===1?"noir":"blanc"):", vide"));b.style.left=xy[0]+"%";b.style.top=xy[1]+"%";toggle(b,i);
      if(b2[i]){
        const piece=stone(b2[i]),path=prefix.length>=2?prefix.slice(0,2):s.last?.slice(0,2);
        if(path?.length===2&&path[0]>=0&&path[1]===i)piece.dataset.motionPath=JSON.stringify(path);
        b.append(piece);
      }
      board.append(b)}
 }else{
   const row=(indices,dir)=>{
      const r=el("div","bp-bg-row "+dir);
      indices.forEach((i,n)=>{
        if(n===6)r.append(el("div","bp-bar-area"));
        const v=s.board[i],b=button(i,"bp-point","Point "+(i+1)+", "+Math.abs(v)+" pions"+(v>0?" noirs":v<0?" blancs":""));
        toggle(b,i);for(let k=0;k<Math.min(5,Math.abs(v));k++){
          const piece=stone(v>0?1:2);
          if(k===Math.min(5,Math.abs(v))-1&&s.last?.length===3&&s.last[1]===i&&s.last[0]>=0){
            piece.dataset.motionPath=JSON.stringify(s.last.slice(0,2));piece.dataset.motionCopy='true';
          }
          b.append(piece);
        }if(Math.abs(v)>5)b.append(el("strong","",Math.abs(v)));r.append(b)
      });return r
   };
   board.append(row([12,13,14,15,16,17,18,19,20,21,22,23],"top"));
   const middle=el("div","bp-bg-middle");
   const bar=button(-1,"bp-bar","Barre : "+s.bar[s.turn-1]+" pions à rentrer");bar.textContent="Barre "+s.bar[0]+" / "+s.bar[1];toggle(bar,-1);
   const off=button(24,"bp-off","Sortir un pion");off.textContent="Sortie "+s.off[0]+" / "+s.off[1];toggle(off,24);
   middle.append(bar,el("span","","← Noirs / Blancs →"),off);board.append(middle,row([11,10,9,8,7,6,5,4,3,2,1,0],"bottom"));
   if(choices.length)for(const m of choices){const b=el("button","", "Utiliser le "+m[2]);b.type="button";b.addEventListener("click",()=>move(m));$(".bp-choices").append(b)}
 }
 $(".bp-cancel").hidden=!prefix.length||(game==="moulin"&&prefix.length===1&&prefix[0]===-1);
 const names=[firstName,match.mode==="solo"?"Robot":"Joueur 2"];
 let status=s.winner===null?"Tour de "+names[s.turn-1]:s.winner===0?"Match nul":names[s.winner-1]+" gagne";
 if(s.winner!==null)status+=" · "+s.reason;
 if(s.winner===null){
   if(game==="moulin")status+=prefix.length>=2?" · Prends un pion":s.reserve[s.turn-1]>0?" · Place un pion":" · Déplace un pion";
   if(game==="backgammon"&&s.phase==="roll")status+=" · Lance les dés";
   if(s.notice)status+=" · "+s.notice;
 }
 $(".bp-message").textContent=status;
 window.PlayBedMotion?.duelResult($(".bp-message"),s.winner,1,match.mode,[null,...names],0);
}
function render(next){
 match=next;saved=next.code;prefix=[];choices=[];const s=next.state;
 if(game==="moulin"&&s.reserve[s.turn-1]>0)prefix=[-1];
 screen(play);
 for(let i=0;i<2;i++){
   const p=$('[data-player="'+(i+1)+'"]');
   if(i===1)p.querySelector("strong").textContent=next.mode==="solo"?"Robot":"Joueur 2";
   let label=next.wins[i]+" victoire(s)";
   if(game==="moulin")label=s.reserve[i]+" à placer · "+label;
   p.querySelector("small").textContent=label;p.classList.toggle("active",s.winner===null&&s.turn===i+1);
 }
 $(".bp-rematch").hidden=s.winner===null;
 $(".bp-dice").hidden=game!=="backgammon";
 if(game==="backgammon"){
   const faces=$(".bp-dice-faces");faces.replaceChildren();
   for(const d of s.dice)faces.append(el("span","bp-die",d));
   $(".bp-roll").hidden=s.phase!=="roll"||s.winner!==null;
 }
 redraw()
}
root.querySelectorAll("[data-mode]").forEach(b=>b.addEventListener("click",()=>act({action:"create",mode:b.dataset.mode})));
$(".bp-rematch").addEventListener("click",()=>act({action:"rematch",code:match.code,revision:match.revision}));
$(".bp-roll").addEventListener("click",()=>act({action:"roll",code:match.code,revision:match.revision}));
$(".bp-cancel").addEventListener("click",()=>{prefix=game==="moulin"&&match.state.reserve[match.state.turn-1]>0?[-1]:[];choices=[];redraw()});
$(".bp-back").addEventListener("click",()=>{if(busy)return;resume.hidden=!match||match.state.winner!==null;match=null;screen(menu);msg("")});
async function restore(){if(!saved||busy)return;busy=true;try{render(await api(null,saved));msg("")}catch(e){if(e.status===404)resume.hidden=true;msg(e.message)}finally{busy=false}}
resume.addEventListener("click",restore);
if(saved)api(null,saved).then(n=>{if(!match)resume.hidden=n.state.winner!==null}).catch(()=>{});
})();
