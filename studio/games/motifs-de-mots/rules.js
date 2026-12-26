(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Motifs = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";
  // Retrouver le mot d'une définition dont les lettres suivent un motif
  // de répétitions imposé (même chiffre = même lettre, chiffres différents
  // = lettres différentes). Parmi les propositions, une seule répond à la
  // fois à la définition et au motif.
  const rounds = [
    { definition: "Fruit à pépins que l’on mange souvent avec sa peau.",
      pattern: [1, 2, 3, 3, 4], answer: "pomme",
      options: ["poire", "pomme", "balle", "prune", "melon", "figue"] },
    { definition: "Fruit tropical que l’on consomme souvent cru.",
      pattern: [1, 2, 1, 2, 3, 4], answer: "papaye",
      options: ["citron", "orange", "tatami", "papaye", "cerise", "banane"] },
    { definition: "Embarcation légère propulsée à la pagaie.",
      pattern: [1, 2, 3, 2, 1], answer: "kayak",
      options: ["radar", "canoë", "kayak", "selle", "maman", "voile"] },
    { definition: "Une femme de la famille.",
      pattern: [1, 2, 1, 2, 3], answer: "maman",
      options: ["lilas", "papas", "panda", "maman", "radar", "tante"] },
    { definition: "Lumière ou objet lumineux que l’on peut observer dans le ciel.",
      pattern: [1, 2, 3, 4, 3, 5], answer: "aurore",
      options: ["comète", "étoile", "orbite", "soleil", "aurore", "raisin"] },
    { definition: "Bâtiment destiné au culte.",
      pattern: [1, 2, 3, 4, 5, 1], answer: "église",
      options: ["érable", "temple", "citron", "église", "banane", "soleil"] },
    { definition: "Mammifère terrestre.",
      pattern: [1, 2, 1, 3, 4], answer: "tatou",
      options: ["pépin", "panda", "koala", "tatou", "bison", "zèbre"] },
    { definition: "Agrume.",
      pattern: [1, 2, 3, 4, 5, 6], answer: "citron",
      options: ["banane", "cerise", "citron", "marche", "raisin", "pomelo"] }
  ];
  rounds.forEach(round=>{Object.freeze(round.pattern);Object.freeze(round.options);Object.freeze(round)});
  Object.freeze(rounds);
  const ATTEMPTS=3,HISTORY_LIMIT=128;
  function normalize(word){
    if(typeof word!=="string")return "";
    return word.toLowerCase().normalize("NFD")
      .replace(/[\u0300-\u036f]/g,"").replace(/œ/g,"oe").replace(/æ/g,"ae");
  }
  function patternOf(word){
    const seen=new Map();
    return [...normalize(word)].map(letter=>{
      if(!seen.has(letter))seen.set(letter,seen.size+1);
      return seen.get(letter);
    });
  }
  function matches(word,pattern){
    if(typeof word!=="string"||!Array.isArray(pattern))return false;
    const actual=patternOf(word);
    return actual.length===pattern.length&&actual.every((value,i)=>value===pattern[i]);
  }
  function shuffle(items,random){
    const copy=items.slice();
    for(let i=copy.length-1;i>0;i--){
      const j=Math.floor(random()*(i+1));
      [copy[i],copy[j]]=[copy[j],copy[i]];
    }
    return Object.freeze(copy);
  }
  function start(index=0,random=Math.random,completed=[]){
    if(!Number.isInteger(index)||!rounds[index])throw new RangeError("Manche inconnue");
    return {index,options:shuffle(rounds[index].options,random),attempts:ATTEMPTS,wrong:[],
      selected:null,hinted:false,history:[],completed:[...new Set(completed)].filter(i=>Number.isInteger(i)&&rounds[i]),status:"playing"};
  }
  function available(state,word){
    return state.status==="playing"&&state.attempts>0&&state.options.includes(word)&&!state.wrong.includes(word);
  }
  function select(state,word){
    if(!available(state,word))return {state,reason:"refused"};
    const selected=state.selected===word?null:word;
    return {state:{...state,selected,history:[...state.history,state.selected].slice(-HISTORY_LIMIT)},
      reason:selected===null?"removed":"selected"};
  }
  // Validation primitive: selection alone never spends an attempt.
  function choose(state,word){
    if(!available(state,word))return {state,reason:"refused"};
    const round=rounds[state.index];
    if(word===round.answer)
      return {state:{...state,selected:null,history:[],completed:[...new Set([...state.completed,state.index])],status:"won"},reason:"won"};
    const attempts=state.attempts-1;
    return {state:{...state,attempts,wrong:[...state.wrong,word],selected:null,history:[],
      status:attempts>0?"playing":"lost"},reason:"wrong"};
  }
  function submit(state){
    if(state.status!=="playing"||state.attempts<=0)return {state,reason:"refused"};
    if(state.selected===null)return {state,reason:"incomplete"};
    return choose(state,state.selected);
  }
  function hintText(round){
    const groups=new Map();
    round.pattern.forEach((value,i)=>{
      if(!groups.has(value))groups.set(value,[]);
      groups.get(value).push(i+1);
    });
    const repeated=[...groups.values()].filter(g=>g.length>1).map(g=>"les lettres "+g.join(" et ")+" sont identiques");
    const first=[...round.answer][0].toLocaleUpperCase("fr");
    return "Le mot commence par « "+first+" »"+(repeated.length?" et "+repeated.join(", "):". Toutes ses lettres sont différentes")+".";
  }
  function hint(state){
    if(state.status!=="playing"||state.hinted)return {state,reason:"refused",text:""};
    return {state:{...state,hinted:true},reason:"hint",text:hintText(rounds[state.index])};
  }
  function undo(state){
    // Undo an unvalidated choice, not knowledge already revealed nor a spent try.
    if(state.status!=="playing"||!state.history.length)return state;
    return {...state,selected:state.history.at(-1),history:state.history.slice(0,-1)};
  }
  function resetRound(state,index=state.index,random=Math.random){
    return start(index,random,state.completed);
  }
  function next(state,random=Math.random){
    if(state.status!=="won"||state.index>=rounds.length-1)return state;
    return resetRound(state,state.index+1,random);
  }
  return Object.freeze({rounds,ATTEMPTS,normalize,patternOf,matches,start,select,choose,submit,hint,hintText,undo,resetRound,next});
});
