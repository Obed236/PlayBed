"use strict";
// Le même groupe de lettres termine un mot et commence le suivant.
const puzzles=[
  ["CHA","TON","NERRE","Jeune félin","Grondement pendant un orage"],
  ["JAR","DIN","DE","Espace où poussent les légumes","Volaille souvent servie à Noël"],
  ["POM","ME","LON","Fruit du pommier","Fruit dont le cœur renferme de nombreux pépins"],
  ["MAI","SON","NETTE","Habitation","On appuie dessus devant une porte"],
  ["SOU","RIS","QUE","Petit rongeur","Possibilité qu’un danger survienne"],
  ["LAM","PE","TIT","Source de lumière sur une table de nuit","Contraire de grand"],
  ["COU","PE","RLE","Trophée du vainqueur","Trésor nacré d’une huître"],
  ["MAR","CHE","VAL","Degré d’un escalier","Monture du cavalier"],
  ["CAN","ARD","OISE","Oiseau qui cancane","Petite tablette sur laquelle on écrit à la craie"],
  ["TRA","IN","DICE","Il roule sur des rails","Piste laissée à un enquêteur"],
  ["SA","PIN","CE","Arbre décoré en décembre","Outil pour serrer ou saisir"],
  ["BIJ","OU","RS","Objet précieux que l’on porte","Grand mammifère qui hiberne"],
  ["RE","PAS","SAGE","Déjeuner ou dîner","Chemin étroit entre deux bâtiments"],
  ["SA","BLE","SSURE","Il recouvre la plage","Lésion après une chute"],
  ["RO","BOT","TE","Machine programmable","Chaussure montant au-dessus de la cheville"],
  ["LU","NE","IGE","Satellite naturel de la Terre","Elle tombe en flocons"],
  ["VA","CHE","MISE","Femelle du taureau","Vêtement à col et à boutons"],
  ["SAV","ON","DE","Il mousse entre les mains","Vibration qui se propage"],
  ["CHA","LET","TRE","Maison de montagne","Courrier dans une enveloppe"],
  ["POI","SON","GE","Substance toxique","Rêve pendant le sommeil"],
  ["RA","DIO","DE","Appareil pour écouter les émissions","Composant qui laisse passer le courant dans un sens"],
  ["LA","PIN","CEAU","Animal aux longues oreilles","Outil du peintre"],
  ["PAN","DA","ME","Mammifère amateur de bambou","Pièce la plus mobile aux échecs"]
];
const el=id=>document.getElementById(id);
function shuffle(items) {
  const copy=items.slice();
  for(let i=copy.length-1;i>0;i--) {
    const j=Math.floor(Math.random()*(i+1));
    [copy[i],copy[j]]=[copy[j],copy[i]];
  }
  return copy;
}
let deck, index, lives, score, streak, state, hintUsed;
function status() {
  el("progress").textContent="Duo "+(index+1)+" / "+deck.length;
  el("score").textContent=score+" pts";
  el("lives").textContent=lives+" "+(lives===1?"essai":"essais");
}
function reveal(answer) {
  el("left").textContent=answer;
  el("right").textContent=answer;
}
function choose(button,value) {
  if(state!=="playing" || button.disabled) return;
  const [a,answer,b]=deck[index];
  if(value!==answer) {
    button.disabled=true;streak=0;lives--;
    el("info").textContent="Ce fragment ne convient pas aux deux mots.";
    status();
    if(lives) return;
  }
  if(lives) {
    streak++;
    score+=(hintUsed?5:10)+Math.min(streak-1,4)*2;
  }
  reveal(answer);
  state=lives===0?"lost":index===deck.length-1?"won":"correct";
  el("info").textContent=(state==="lost"?"Fin de partie. ":state==="won"?"Série terminée ! ":"Bien joué ! ")+
    a+answer+" et "+answer+b+". "+(state==="correct"?"Série : "+streak+".":"Total : "+score+" points.");
  el("hint").disabled=true;
  Array.from(el("options").children).forEach(item=>{
    item.disabled=true;
    if(item.textContent===answer) item.className="answer";
  });
  status();
  el("next").hidden=false;
  el("next").textContent=state==="correct"?"Duo suivant":"Rejouer";
  el("next").focus();
}
function show() {
  state="playing";hintUsed=false;
  const [prefix,answer,suffix,first,second]=deck[index];
  el("prefix").textContent=prefix;el("suffix").textContent=suffix;
  el("first").textContent=first;el("second").textContent=second;
  reveal("·".repeat(answer.length));
  el("next").hidden=true;el("hint").disabled=false;
  el("info").textContent="Un seul fragment doit compléter les deux mots.";
  el("options").replaceChildren();
  const decoys=shuffle([...new Set(puzzles.map(p=>p[1]))].filter(s=>s!==answer && s.length===answer.length));
  for(const s of shuffle([answer,...decoys.slice(0,3)])) {
    const button=document.createElement("button");
    button.textContent=s;
    button.onclick=()=>choose(button,s);
    el("options").append(button);
  }
  status();
}
function begin() {
  deck=shuffle(puzzles).slice(0,10);
  index=0;lives=4;score=0;streak=0;show();
}
el("hint").onclick=()=>{
  if(state!=="playing" || hintUsed) return;
  hintUsed=true;el("hint").disabled=true;
  const answer=deck[index][1];
  const wrong=Array.from(el("options").children).filter(b=>!b.disabled && b.textContent!==answer);
  if(wrong.length) wrong[0].disabled=true;
  el("info").textContent="Le fragment commence par "+answer[0]+". Ce duo vaut cinq points de base.";
};
el("next").onclick=()=>{
  if(state==="correct"){index++;show();}else begin();
  el("options").firstElementChild.focus();
};
el("reset").onclick=begin;
begin();
