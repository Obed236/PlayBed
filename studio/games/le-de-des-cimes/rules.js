"use strict";
const sommets = [
  ["S.61","##.#","1..#","...F"],
  ["S..13","..#..",".2.1#",".#..1","..1.F"],
  ["S.#4.","...13",".4#..","#14.#","....F"],
  ["S....","#.#2.","4..5#","3#1..","...#F"],
  ["S5.#.4",".#23..",".1.#1.",".#..13","...#.F"],
  ["S36.5#",".#.#44","...1..",".#.2#.","4..#..","..1.6F"]
];
function rouler([haut,nord,est],dir){
  switch(dir){
    case "N":return [7-nord,haut,est];
    case "S":return [nord,7-haut,est];
    case "E":return [7-est,nord,haut];
    case "O":return [est,nord,7-haut];
    default:return null;
  }
}
function avancer(carte,position,dir){
  const faces=rouler(position.faces,dir);
  if(!faces)return null;
  const x=position.x+Number(dir==="E")-Number(dir==="O");
  const y=position.y+Number(dir==="S")-Number(dir==="N");
  const caseSuivante=carte[y]?.[x];
  if(!caseSuivante||caseSuivante==="#"||(+caseSuivante && +caseSuivante!==faces[0]))return null;
  return {x,y,faces};
}
function depart(){return {x:0,y:0,faces:[1,2,3]};}
if(typeof module!=="undefined")module.exports={sommets,rouler,avancer,depart};
