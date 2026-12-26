(()=>{
"use strict";
const root=document.querySelector("[data-abstract]");if(!root)return;
const $=s=>root.querySelector(s),game=root.dataset.game,endpoint=root.dataset.endpoint,points=JSON.parse(root.dataset.points);
const board=$(".ag-board"),menu=$(".ag-menu"),play=$(".ag-play"),resume=$(".ag-resume"),first=$('[data-player="1"] strong').textContent;
let match=null,saved=root.dataset.resume,busy=false,selected=null;
const el=(tag,cls,text)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e};
const msg=t=>{const e=$(".ag-error");e.textContent=t||"";e.hidden=!t};
const screen=s=>{menu.hidden=s!==menu;play.hidden=s!==play};
async function api(data,code){
 const res=await fetch(endpoint+(data?"":"?code="+encodeURIComponent(code)),{method:data?"POST":"GET",headers:data?{"Content-Type":"application/json","X-Abstract-Token":root.dataset.token}:{},body:data?JSON.stringify(data):undefined,cache:"no-store"});
 let out;try{out=await res.json()}catch{out={}}
 if(!res.ok){const e=new Error(out.error||(res.status===404?"Partie introuvable.":"Connexion interrompue ou coup impossible."));e.status=res.status;throw e}return out
}
async function act(data){if(busy)return;busy=true;msg("");try{
   const next=await api(data);
   if(match&&next.code===match.code&&window.PlayBedMotion?.enabled()){
     for(const frame of next.motion_frames||[]){
       render({...next,state:frame,wins:match.wins,legal:[]});await window.PlayBedMotion.settle();
     }
   }
   render(next);
 }catch(e){msg(e.message)}finally{busy=false}}
function move(m){act({action:"move",code:match.code,revision:match.revision,move:m})}
function choose(i){
 if(busy||!match||match.state.winner!==null)return;
 if(game==="go"||game==="hex"){if(match.legal.some(m=>m[0]===i))move([i]);return}
 if(selected!==null&&match.legal.some(m=>m[0]===selected&&m[1]===i)){move([selected,i]);return}
 if(match.legal.some(m=>m[0]===i)){selected=i;redraw()}
}
function stone(side){const s=el("span","ag-stone p"+side);if(game==="renard-poules")s.textContent=side===1?"R":"P";return s}
function drawCross(){
 const ns="http://www.w3.org/2000/svg",svg=document.createElementNS(ns,"svg");svg.setAttribute("class","ag-cross-svg");svg.setAttribute("viewBox","0 0 100 100");
 for(const [r,c] of points)for(const [dr,dc] of [[1,0],[0,1]]){
  if(points.some(([rr,cc])=>rr===r+dr&&cc===c+dc)){const l=document.createElementNS(ns,"line");l.setAttribute("x1",8+c*14);l.setAttribute("y1",8+r*14);l.setAttribute("x2",8+(c+dc)*14);l.setAttribute("y2",8+(r+dr)*14);l.setAttribute("stroke","#674d36");l.setAttribute("stroke-width",".65");svg.append(l)}
 }board.append(svg)
}
function gridLines(n){
 const ns="http://www.w3.org/2000/svg",svg=document.createElementNS(ns,"svg");svg.setAttribute("class","ag-grid-lines");svg.setAttribute("viewBox","0 0 "+n+" "+n);
 for(let i=0;i<n;i++)for(const vertical of [true,false]){
   const l=document.createElementNS(ns,"line");l.setAttribute("x1",vertical?i+.5:.5);l.setAttribute("y1",vertical?.5:i+.5);l.setAttribute("x2",vertical?i+.5:n-.5);l.setAttribute("y2",vertical?n-.5:i+.5);l.setAttribute("stroke","#674c36");l.setAttribute("stroke-width",".85");l.setAttribute("vector-effect","non-scaling-stroke");svg.append(l)
 }
 board.append(svg)
}
function redraw(){
 const s=match.state;board.replaceChildren();if(game==="renard-poules")drawCross();if(game==="go")gridLines(9);
 s.board.forEach((v,i)=>{
   const b=el("button");b.type="button";b.dataset.index=i;b.setAttribute("aria-label","Case "+(i+1)+(v?", pièce du joueur "+v:", vide"));
   const target=selected!==null&&match.legal.some(m=>m[0]===selected&&m[1]===i);
   b.disabled=!(target||match.legal.some(m=>m[0]===i));b.classList.toggle("target",target);b.classList.toggle("selected",selected===i);
   if(s.last&&s.last.includes(i))b.classList.add("last");
   if(game==="hex"){
     const r=Math.floor(i/9),c=i%9;b.style.left=(100*(c+r*.5+.5)/13)+"%";b.style.top=(100*(r*.75+.5)/7)+"%";
     if(r===0)b.classList.add("top");if(r===8)b.classList.add("bottom");if(c===0)b.classList.add("left");if(c===8)b.classList.add("right");
   }else if(game==="dames-chinoises"){
     const [r,c]=points[i];b.style.left=(4+c/24*92)+"%";b.style.top=(5+r/16*90)+"%";if(r>=13)b.classList.add("camp1");if(r<=3)b.classList.add("camp2");
   }else if(game==="renard-poules"){
     const [r,c]=points[i];b.style.left=(8+c*14)+"%";b.style.top=(8+r*14)+"%";
   }else if(game==="lignes-action"&&(Math.floor(i/8)+i%8)%2)b.classList.add("dark");
   if(v){
    const piece=stone(v),path=s.last;
    if(path?.length===2&&path[0]>=0&&path[1]===i){
      piece.dataset.motionPath=JSON.stringify(path);
      if(game==='ataxx')piece.dataset.motionCopy='true';
    }
    b.append(piece);
   }b.addEventListener("click",()=>choose(i));board.append(b)
 });
 $(".ag-cancel").hidden=selected===null;
}
function render(next){
 match=next;saved=next.code;selected=null;const s=next.state;screen(play);
 const names=[first,next.mode==="solo"?"Robot":"Joueur 2"];
 for(let i=0;i<2;i++){
  const p=$('[data-player="'+(i+1)+'"]');p.querySelector("strong").textContent=names[i];
  let label=next.wins[i]+" victoire(s)";
  if(game==="renard-poules")label=(i===0?"Renard":"Poules")+" · "+label;
  if(game==="go"||game==="ataxx")label=s.board.filter(v=>v===i+1).length+" pièces · "+label;
  p.querySelector("small").textContent=label;p.classList.toggle("active",s.winner===null&&s.turn===i+1)
 }
 let status=s.winner===null?"Tour de "+names[s.turn-1]:s.winner===0?"Match nul":names[s.winner-1]+" gagne";
 if(s.winner!==null)status+=" · "+s.reason+(s.score?" ("+s.score.join(" / ")+")":"");
 else if(s.notice)status+=" · "+s.notice;
 if(game==="go"&&s.passes===1&&s.winner===null)status+=" · Une passe, encore une pour compter";
 $(".ag-status").textContent=status;
 window.PlayBedMotion?.duelResult($(".ag-status"),s.winner,1,next.mode,[null,...names],0);
 $(".ag-pass").hidden=!(game==="go"&&next.legal.some(m=>m[0]===-1));
 $(".ag-bot").hidden=!(next.mode==="solo"&&s.turn===2&&s.winner===null);
 $(".ag-rematch").hidden=s.winner===null;redraw()
}
root.querySelectorAll("[data-mode]").forEach(b=>b.addEventListener("click",()=>act({action:"create",mode:b.dataset.mode})));
$(".ag-pass").addEventListener("click",()=>move([-1]));
$(".ag-bot").addEventListener("click",()=>act({action:"bot",code:match.code,revision:match.revision}));
$(".ag-rematch").addEventListener("click",()=>act({action:"rematch",code:match.code,revision:match.revision}));
$(".ag-cancel").addEventListener("click",()=>{selected=null;redraw()});
$(".ag-back").addEventListener("click",()=>{if(busy)return;resume.hidden=!match||match.state.winner!==null;match=null;screen(menu);msg("")});
async function restore(){if(!saved||busy)return;busy=true;try{render(await api(null,saved));msg("")}catch(e){if(e.status===404)resume.hidden=true;msg(e.message)}finally{busy=false}}
resume.addEventListener("click",restore);
if(saved)api(null,saved).then(n=>{if(!match)resume.hidden=n.state.winner!==null}).catch(()=>{});
})();
