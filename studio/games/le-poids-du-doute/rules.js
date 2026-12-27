"use strict";
function enquete(lourde) {
  if (!Number.isInteger(lourde) || lourde < 1 || lourde > 9) throw RangeError();
  const places = Array(9).fill(0);
  let essais = 2, fini = false;
  function plateau(cote) {
    return places.flatMap((p,i) => p === cote ? [i+1] : []);
  }
  function possible() {
    return !fini && essais > 0 && plateau(1).length > 0 && plateau(1).length === plateau(2).length;
  }
  return {
    placer(n) {
      if (!fini && essais && Number.isInteger(n) && n>=1 && n<=9)
        places[n-1] = (places[n-1]+1)%3;
    },
    plateau, possible,
    peser() {
      if (!possible()) return null;
      const resultat = {gauche:plateau(1), droite:plateau(2), cote:places[lourde-1]};
      essais--;
      places.fill(0);
      return resultat;
    },
    accuser(n) {
      if (fini || !Number.isInteger(n) || n<1 || n>9) return null;
      fini = true;
      return lourde;
    },
    get reste() { return essais; }
  };
}
if (typeof module !== "undefined") module.exports = enquete;
