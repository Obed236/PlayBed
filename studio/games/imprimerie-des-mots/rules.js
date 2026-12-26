/* L'imprimerie : les rotatives sont couplées, chaque levier conserve les lettres. */
(function(root){
  "use strict";
  const entries = [
    {name:"Première édition", words:["CHAT","LUNE","ROIS"], clues:["Animal domestique qui miaule.","Satellite naturel de la Terre.","Souverains portant une couronne."], shifts:[1,0,-1], budget:3},
    {name:"Le tirage du matin", words:["MIEL","VENT","SODA"], clues:["Produit sucré fabriqué par les abeilles.","Air qui se déplace.","Boisson gazeuse sucrée."], shifts:[-1,1,-1], budget:4},
    {name:"La page des étals", words:["POMME","TAPIS","LUNDI"], clues:["Fruit du pommier.","Revêtement souple posé au sol.","Jour qui suit le dimanche."], shifts:[1,0,-1,1], budget:4},
    {name:"Les nouvelles du jour", words:["BRISE","CHAUD","LAPIN"], clues:["Vent léger.","Contraire de froid.","Animal aux longues oreilles."], shifts:[1,-1,1,-1], budget:5},
    {name:"La grande rotative", words:["PAIN","JUPE","CIEL","BLOC"], clues:["Aliment cuit à partir de farine.","Vêtement qui entoure la taille et descend sur les jambes.","Étendue visible au-dessus de nous.","Masse compacte d'un seul tenant."], shifts:[2,-2,1], budget:6},
    {name:"Le supplément", words:["FLEUR","ROBOT","TARIF","CHIEN"], clues:["Partie d'une plante qui produit les graines ou les fruits.","Machine programmable qui accomplit des actions.","Prix fixé pour un service.","Animal domestique qui aboie."], shifts:[2,-1,2,-1], budget:7},
    {name:"Les caractères d'or", words:["GANTS","MÉTRO","BOCAL","VIEUX"], clues:["Accessoires qui protègent les mains.","Transport urbain circulant sur des rails, souvent sous terre.","Récipient en verre muni d'un couvercle.","Contraire de jeune."], shifts:[2,-2,2,-2], budget:9},
    {name:"L'ultime édition", words:["PLANTE","FOURMI","BATEAU","MIROIR"], clues:["Être vivant végétal.","Petit insecte qui vit en colonie.","Véhicule qui flotte et navigue.","Surface qui renvoie notre reflet."], shifts:[2,-2,2,-2,2], budget:10}
  ];
  const rotate=(board,lever,dir)=>{
    const rows=board.length;
    return board.map((row,r)=>row.map((letter,c)=>
      c===lever?board[(r-dir+rows)%rows][c]:
      c===lever+1?board[(r+dir+rows)%rows][c]:letter));
  };
  const makeLevel=(entry,i)=>{
    const words=entry.words.slice(), clues=entry.clues.slice(), goal=words.map(word=>Array.from(word));
    let initial=goal.map(row=>row.slice());
    for(const [lever,shift] of entry.shifts.entries()){
      for(let j=0;j<Math.abs(shift);j++)initial=rotate(initial,lever,Math.sign(shift));
    }
    const bank=words.slice().sort((a,b)=>a.localeCompare(b,"fr"));
    return Object.freeze({id:i,name:entry.name,words:Object.freeze(words),clues:Object.freeze(clues),bank:Object.freeze(bank),
      initial:Object.freeze(initial.map(Object.freeze)),rows:goal.length,cols:goal[0].length,budget:entry.budget});
  };
  const levels=Object.freeze(entries.map(makeLevel));
  const matchCount=(level,board)=>board.reduce((sum,row,i)=>sum+Number(row.join("")===level.words[i]),0);
  const create=(levelId=0)=>{
    if(!Number.isInteger(levelId)||!levels[levelId])throw new RangeError("Tableau inconnu");
    return {level:levelId,board:levels[levelId].initial.map(row=>row.slice()),moves:0,history:[],status:"playing"};
  };
  function move(state,lever,dir){
    const level=levels[state.level];
    if(state.status!=="playing"||!Number.isInteger(lever)||lever<0||lever>=level.cols-1||!(dir===1||dir===-1))return state;
    const board=rotate(state.board,lever,dir),moves=state.moves+1;
    const status=matchCount(level,board)===level.rows?"won":moves>=level.budget?"lost":"playing";
    return {level:state.level,board,moves,history:[...state.history,{board:state.board,moves:state.moves}],status};
  }
  function undo(state){
    if(!state.history.length)return state;
    const previous=state.history[state.history.length-1];
    return {level:state.level,board:previous.board,moves:previous.moves,history:state.history.slice(0,-1),status:"playing"};
  }
  const api=Object.freeze({levels,create,move,undo,matchCount});
  if(typeof module==="object"&&module.exports)module.exports=api;
  else root.ImprimerieRules=api;
})(globalThis);
