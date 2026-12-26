(function(root,factory){
  const api=factory();
  if(typeof module==="object"&&module.exports)module.exports=api;
  else root.DepechesCodees=api;
})(typeof globalThis!=="undefined"?globalThis:this,function(){
  "use strict";
  const alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZ";
  // Eight original sets. All words are shown in a finite bank; decoys
  // are genuine French words, and no meaning-based guess is required.
  const source=[
    ["Étiquettes du matin","FKWMALCNJRDQZTGXOIYVEUBHPS",["LE SAC","LE SEL"],["LE","LA","SAC","SEL","SOL","LAC"],"S"],
    ["Le chat du jour","GXPRJNKLZHYQUOSWTFABVEMIDC",["LE CHAT DORT","LE CHAT SORT"],["LE","LA","CHAT","CHOU","DORT","SORT","PORT","FORT","CHIEN"],"DS"],
    ["La cachette","RZBOUYDIQAXWLTSVCNFEPJHGMK",["UN RAT COURT","LE RAT SE CACHE"],["UN","LE","LA","SE","DE","RAT","RUE","CHAT","COURT","ROUGE","CACHE","CHUTE","NICHE"],"LS"],
    ["À la gare","GZRPVAUSHTICELMJDOQWBNKYFX",["LE TRAIN PART","LA PORTE GRINCE","LE TRAIN ROULE"],["LE","LA","UN","TRAIN","GRAIN","PART","PORT","PORTE","ROUTE","GRINCE","BRILLE","ROULE","COULE"],"T"],
    ["Les compagnons","VZLMBCYETINFSPJQRXDAWOUKGH",["UN CHAT NOIR DORT","UN CHIEN BRUN JOUE","LE CHAT SUIT LE CHIEN"],["UN","LE","LA","CHAT","CHOU","NOIR","SOIR","DORT","PORT","CHIEN","CHIOT","BRUN","BREF","JOUE","JOUR","SUIT","SUIE"],"D"],
    ["Au bord de la mer","BWPNHUQFMLSGYKRCXVTDEOZIAJ",["LE VENT SOUFFLE","LA MER MONTE","LE PHARE BRILLE"],["LE","LA","UN","VENT","VERS","MER","SEL","MONTE","MONDE","PHARE","PLAGE","SOUFFLE","SOUFFRE","BRILLE","GRILLE"],"B"],
    ["Le ciel gris","FSQPNARMBKWXTEVLGJYUDIOZHC",["LA PLUIE TOMBE","LE CIEL RESTE GRIS","LE CHEMIN BRILLE"],["LA","LE","UN","PLUIE","PLUME","TOMBE","TOMME","CIEL","MIEL","RESTE","GESTE","GRIS","CRIS","CHEMIN","CHEVAL","BRILLE","GRILLE"],""],
    ["Le courrier du soir","YIDBOLZTPWUGNQFXJCKEAHVMSR",["LE FACTEUR SONNE","UN VOISIN OUVRE","LA LETTRE ARRIVE","LE GRAND JOURNAL GLISSE"],["LE","LA","UN","FACTEUR","CHANTER","SONNE","BONNE","VOISIN","JARDIN","OUVRE","LIVRE","LETTRE","PEINTRE","ARRIVE","ARROSE","ATTIRE","GRAND","GRAIN","GANTS","JOURNAL","COURANT","GLISSE","PLISSE"],""]
  ];
  const levels=Object.freeze(source.map(([name,key,plain,bank,reveals])=>{
    const encode=ch=>key[alphabet.indexOf(ch)];
    const messages=plain.map(line=>line.replace(/[A-Z]/g,encode));
    const symbols=[...new Set(messages.join("").replace(/[^A-Z]/g,""))];
    const solution=Object.fromEntries(symbols.map(sym=>[sym,alphabet[key.indexOf(sym)]]));
    const givens=Object.fromEntries([...reveals].map(letter=>[encode(letter),letter]));
    const letters=[...new Set(bank.join(""))].sort();
    return Object.freeze({name,messages:Object.freeze(messages),symbols:Object.freeze(symbols),
      letters:Object.freeze(letters),bank:Object.freeze([...bank].sort((a,b)=>a.length-b.length||a.localeCompare(b))),
      solution:Object.freeze(solution),givens:Object.freeze(givens),attempts:3,hints:1});
  }));
  function start(index=0){
    if(!Number.isInteger(index)||!levels[index])throw new RangeError("Lot inconnu");
    return {index,mapping:{...levels[index].givens},hinted:[],hintsUsed:0,mistakes:0,tried:[],
      status:"playing",history:[]};
  }
  function locked(state,symbol){
    return Object.hasOwn(levels[state.index].givens,symbol)||state.hinted.includes(symbol);
  }
  function owner(state,letter){
    return levels[state.index].symbols.find(sym=>state.mapping[sym]===letter)||null;
  }
  function editable(state,symbol){
    return state.status==="playing"&&levels[state.index].symbols.includes(symbol)&&!locked(state,symbol);
  }
  function progress(state){
    const level=levels[state.index];
    const filled=level.symbols.filter(sym=>Boolean(state.mapping[sym])).length;
    return {filled,total:level.symbols.length,attempts:level.attempts-state.mistakes,hints:level.hints-state.hintsUsed};
  }
  function record(state,mapping,hinted=state.hinted,extra={}){
    return {...state,mapping,hinted,...extra,history:[...state.history,{mapping:state.mapping,hinted:state.hinted}]};
  }
  function assign(state,symbol,letter){
    if(!editable(state,symbol)||!levels[state.index].letters.includes(letter))return {state,reason:"refused"};
    if(state.mapping[symbol]===letter)return {state,reason:"unchanged"};
    const other=owner(state,letter);
    if(other&&other!==symbol)return {state,reason:"collision",other};
    return {state:record(state,{...state.mapping,[symbol]:letter}),reason:"assigned"};
  }
  function clear(state,symbol){
    if(!editable(state,symbol)||!state.mapping[symbol])return {state,reason:"refused"};
    const mapping={...state.mapping};delete mapping[symbol];
    return {state:record(state,mapping),reason:"cleared"};
  }
  function undo(state){
    if(state.status!=="playing"||!state.history.length)return {state,reason:"refused"};
    const prev=state.history[state.history.length-1];
    // Spent attempts and hints are not refunded. Only the mapping changes.
    return {state:{...state,mapping:prev.mapping,hinted:prev.hinted,history:state.history.slice(0,-1)},reason:"undo"};
  }
  function hint(state,preferred){
    const level=levels[state.index];
    if(state.status!=="playing"||state.hintsUsed>=level.hints||progress(state).filled===level.symbols.length)return {state,reason:"refused"};
    // Choose only an empty sign. Looking at the correctness of filled
    // signs here would disclose information without a validation.
    const empty=level.symbols.filter(sym=>editable(state,sym)&&!state.mapping[sym]);
    if(!empty.length)return {state,reason:"refused"};
    const symbol=empty.includes(preferred)?preferred:empty[0];
    const letter=level.solution[symbol],other=owner(state,letter),mapping={...state.mapping};
    if(other&&other!==symbol)delete mapping[other];
    mapping[symbol]=letter;
    return {state:record(state,mapping,[...state.hinted,symbol],{hintsUsed:state.hintsUsed+1}),
      reason:"hint",symbol,letter,other:other===symbol?null:other};
  }
  function signature(state){
    return levels[state.index].symbols.map(sym=>state.mapping[sym]||"_").join("");
  }
  function validate(state){
    const level=levels[state.index];
    if(state.status!=="playing"||progress(state).filled!==level.symbols.length)return {state,reason:"refused"};
    if(level.symbols.every(sym=>state.mapping[sym]===level.solution[sym]))return {state:{...state,status:"won"},reason:"won"};
    const sig=signature(state);
    if(state.tried.includes(sig))return {state,reason:"already-tried"};
    const mistakes=state.mistakes+1,status=mistakes>=level.attempts?"lost":"playing";
    return {state:{...state,mistakes,tried:[...state.tried,sig],status},reason:status==="lost"?"lost":"wrong"};
  }
  function decoded(state){
    return levels[state.index].messages.map(line=>line.replace(/[A-Z]/g,sym=>state.mapping[sym]||"·"));
  }
  return Object.freeze({levels,start,locked,owner,editable,progress,assign,clear,undo,hint,validate,decoded,signature});
});
