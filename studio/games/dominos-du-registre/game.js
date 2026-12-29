(function(){
"use strict";
const R=globalThis.DominosRules, $=id=>document.getElementById(id);
const level=$("level"),board=$("board"),legend=$("legend"),info=$("info"),count=$("progress"),bar=$("progress-bar"),check=$("check"),next=$("next"),hint=$("hint"),undo=$("undo"),reset=$("reset");
const labels="ABCDEFGHIJKLMNOPQRSTUVWXYZ";let current=0,pairs=[],selected=null,won=false,cells=[],tiles=[];
const model=()=>R.levels[current];
function message(text,kind=""){info.textContent=text;info.dataset.outcome=kind;}
function create(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e;}
function build(){
 const l=model();board.replaceChildren();legend.replaceChildren();board.dataset.cols=String(l.cols);cells=[];tiles=[];
 for(let i=0;i<l.cells.length;i++){
  const cell=create("button","cell");cell.type="button";cell.dataset.index=String(i);cell.append(create("strong","digit",String(l.cells[i])),create("small","pair-mark","·"));
  cell.addEventListener("click",()=>choose(i));cells.push(cell);board.append(cell);
 }
 R.inventory(l).forEach((key,i)=>{const chip=create("span","tile",labels[i]+" · "+key);chip.dataset.type=key;tiles.push(chip);legend.append(chip);});
}
function render(){
 const l=model(),keys=R.inventory(l),used=new Map();
 for(const p of pairs){let k=R.type(l,...p),n=keys.indexOf(k);used.set(p[0],{index:n,other:p[1]});used.set(p[1],{index:n,other:p[0]});}
 cells.forEach((b,i)=>{
  const p=used.get(i),chosen=i===selected; b.dataset.link=p?String(p.other-i):"none";b.dataset.paired=String(!!p);b.dataset.group=p?String(p.index%6):"none";
  b.setAttribute("aria-pressed",String(chosen));b.setAttribute("aria-disabled",String(won||!!p));b.children[1].textContent=p?labels[p.index]:"·";
  b.setAttribute("aria-label",`Ligne ${Math.floor(i/l.cols)+1}, colonne ${i%l.cols+1}, chiffre ${l.cells[i]}${p?", domino "+labels[p.index]+", relié":chosen?", sélectionné":", libre"}`);
 });
 const placed=new Set(pairs.map(p=>R.type(l,...p)));
 tiles.forEach((t,i)=>{t.dataset.used=String(placed.has(keys[i]));t.textContent=(placed.has(keys[i])?"✓ ":"")+labels[i]+" · "+keys[i];});
 count.textContent=`${pairs.length} / ${keys.length}`;bar.max=keys.length;bar.value=pairs.length;
 next.hidden=!won||current===R.levels.length-1;check.disabled=won;hint.disabled=won;undo.disabled=!pairs.length&&selected===null;
}
function choose(i){
 if(won)return;
 if(pairs.some(p=>p.includes(i))){message("Cette case est déjà reliée. Annule la dernière paire pour la libérer.","invalid");return;}
 if(selected===i){selected=null;message("Sélection retirée.");render();return;}
 if(selected===null){selected=i;message("Choisis une case voisine de ce chiffre.");render();return;}
 const result=R.add(model(),pairs,selected,i);
 if(!result.ok){message(result.reason,"invalid");render();return;}
 pairs=result.pairs;selected=null;message("Domino inscrit dans le registre.");render();
}
function load(i,focus=false){
 current=i;level.value=String(i);pairs=[];selected=null;won=false;build();message("Relie les cases deux par deux.");render();if(focus)level.focus();
}
function validate(){
 if(won)return;
 if(!R.complete(model(),pairs)){message("Registre incomplet : relie toutes les cases avec des paires distinctes.","invalid");render();return;}
 won=true;message(current===R.levels.length-1?"Tous les registres sont complets !":"Registre complet !","won");render();(next.hidden?reset:next).focus();
}
function takeBack(){
 if(!pairs.length&&selected===null)return false;
 const wasWon=won,fromUndo=document.activeElement===undo;
 if(selected!==null){selected=null;message("Sélection retirée.");}
 else {pairs=pairs.slice(0,-1);won=false;message("Dernier domino retiré.");}
 render();if(wasWon||(fromUndo&&undo.disabled))check.focus();return true;
}
level.addEventListener("change",()=>{const n=Number(level.value);if(Number.isInteger(n)&&n>=0&&n<R.levels.length)load(n);});
check.addEventListener("click",validate);undo.addEventListener("click",takeBack);
next.addEventListener("click",()=>{if(won&&current<R.levels.length-1)load(current+1,true);});
reset.addEventListener("click",()=>load(current,true));
hint.addEventListener("click",()=>{
 if(won)return;
 const q=R.hint(model(),pairs);
 if(q.undo){message("Cette disposition ne peut pas être terminée. Annule une paire.","invalid");return;}
 if(!q.pair){message("Toutes les paires sont placées. Valide le registre.");return;}
 const l=model();let [a,b]=q.pair; message(`Essaie L${Math.floor(a/l.cols)+1} C${a%l.cols+1} avec L${Math.floor(b/l.cols)+1} C${b%l.cols+1}.`);
});
document.addEventListener("keydown",event=>{
 const target=event.target;
 if(!(event.ctrlKey||event.metaKey)||event.shiftKey||event.altKey||String(event.key).toLowerCase()!=="z"||/^(SELECT|INPUT|TEXTAREA|A|SUMMARY)$/.test(target?.tagName||"")||target?.isContentEditable)return;
 if(takeBack())event.preventDefault();
});
R.levels.forEach((l,i)=>{const opt=create("option","",`${i+1}. ${l.title}`);opt.value=String(i);level.append(opt);});load(0);
})();
