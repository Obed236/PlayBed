/* Les malles du depart - regles pures (UMD, sans DOM).
   Mecanique originale PlayBed : une malle de capacite limitee,
   des objets avec un poids (kg) et une valeur (points). Le
   joueur choisit librement les objets a emporter ; il gagne
   quand le poids total tient dans la malle et que la valeur
   totale atteint le maximum possible. Ce maximum, et
   l'ensemble qui l'atteint, sont calcules ici par enumeration
   exhaustive des sous-ensembles (au plus 13 objets) : les
   tests verifient par un oracle independant que l'optimum est
   unique a chaque niveau et que le choix glouton par ratio
   valeur/poids ne suffit jamais. Aucune solution n'est stockee
   dans les donnees. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.MallesRules = factory();
  }
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  var LEVELS = [
  {
    "capacity": 12,
    "items": [
      {
        "name": "écharpe",
        "weight": 5,
        "value": 9
      },
      {
        "name": "lampe",
        "weight": 1,
        "value": 20
      },
      {
        "name": "bougie",
        "weight": 1,
        "value": 16
      },
      {
        "name": "multiprise",
        "weight": 1,
        "value": 10
      },
      {
        "name": "loupe",
        "weight": 7,
        "value": 20
      },
      {
        "name": "serviette",
        "weight": 2,
        "value": 14
      },
      {
        "name": "miroir",
        "weight": 9,
        "value": 20
      },
      {
        "name": "montre",
        "weight": 1,
        "value": 7
      }
    ]
  },
  {
    "capacity": 18,
    "items": [
      {
        "name": "filet",
        "weight": 2,
        "value": 7
      },
      {
        "name": "hamac",
        "weight": 1,
        "value": 15
      },
      {
        "name": "bâton",
        "weight": 4,
        "value": 8
      },
      {
        "name": "gamelle",
        "weight": 9,
        "value": 15
      },
      {
        "name": "éventail",
        "weight": 9,
        "value": 10
      },
      {
        "name": "clavier",
        "weight": 1,
        "value": 5
      },
      {
        "name": "manteau",
        "weight": 6,
        "value": 8
      },
      {
        "name": "adaptateur",
        "weight": 7,
        "value": 18
      },
      {
        "name": "sifflet",
        "weight": 8,
        "value": 16
      }
    ]
  },
  {
    "capacity": 18,
    "items": [
      {
        "name": "souris",
        "weight": 6,
        "value": 7
      },
      {
        "name": "jumelles",
        "weight": 6,
        "value": 15
      },
      {
        "name": "boussole",
        "weight": 2,
        "value": 12
      },
      {
        "name": "réchaud",
        "weight": 5,
        "value": 6
      },
      {
        "name": "gourde",
        "weight": 1,
        "value": 6
      },
      {
        "name": "flûte",
        "weight": 9,
        "value": 8
      },
      {
        "name": "clé USB",
        "weight": 3,
        "value": 2
      },
      {
        "name": "matelas",
        "weight": 1,
        "value": 3
      },
      {
        "name": "oreiller",
        "weight": 8,
        "value": 15
      },
      {
        "name": "peigne",
        "weight": 1,
        "value": 11
      }
    ]
  },
  {
    "capacity": 21,
    "items": [
      {
        "name": "sacoche",
        "weight": 2,
        "value": 12
      },
      {
        "name": "brosse",
        "weight": 7,
        "value": 8
      },
      {
        "name": "lunettes",
        "weight": 8,
        "value": 3
      },
      {
        "name": "maillot",
        "weight": 5,
        "value": 11
      },
      {
        "name": "pyjama",
        "weight": 2,
        "value": 20
      },
      {
        "name": "piles",
        "weight": 2,
        "value": 11
      },
      {
        "name": "tablette",
        "weight": 1,
        "value": 14
      },
      {
        "name": "carte",
        "weight": 9,
        "value": 18
      },
      {
        "name": "pelle",
        "weight": 7,
        "value": 9
      },
      {
        "name": "livre",
        "weight": 1,
        "value": 4
      },
      {
        "name": "serviette de plage",
        "weight": 5,
        "value": 15
      }
    ]
  },
  {
    "capacity": 22,
    "items": [
      {
        "name": "dentifrice",
        "weight": 7,
        "value": 10
      },
      {
        "name": "chaussettes",
        "weight": 6,
        "value": 8
      },
      {
        "name": "gants",
        "weight": 3,
        "value": 16
      },
      {
        "name": "disque dur",
        "weight": 4,
        "value": 8
      },
      {
        "name": "écouteurs",
        "weight": 1,
        "value": 11
      },
      {
        "name": "carnet",
        "weight": 5,
        "value": 13
      },
      {
        "name": "couteau",
        "weight": 5,
        "value": 19
      },
      {
        "name": "médicaments",
        "weight": 5,
        "value": 16
      },
      {
        "name": "crème solaire",
        "weight": 2,
        "value": 18
      },
      {
        "name": "chargeur",
        "weight": 5,
        "value": 2
      },
      {
        "name": "thermos",
        "weight": 4,
        "value": 11
      },
      {
        "name": "casquette",
        "weight": 6,
        "value": 11
      }
    ]
  },
  {
    "capacity": 33,
    "items": [
      {
        "name": "assiette",
        "weight": 9,
        "value": 5
      },
      {
        "name": "câble",
        "weight": 8,
        "value": 6
      },
      {
        "name": "trousse",
        "weight": 3,
        "value": 14
      },
      {
        "name": "sac de couchage",
        "weight": 2,
        "value": 2
      },
      {
        "name": "appareil",
        "weight": 7,
        "value": 2
      },
      {
        "name": "pansements",
        "weight": 8,
        "value": 17
      },
      {
        "name": "couverture",
        "weight": 9,
        "value": 14
      },
      {
        "name": "bottes",
        "weight": 5,
        "value": 3
      },
      {
        "name": "parapluie",
        "weight": 2,
        "value": 14
      },
      {
        "name": "savon",
        "weight": 6,
        "value": 18
      },
      {
        "name": "tente",
        "weight": 6,
        "value": 17
      },
      {
        "name": "tasse",
        "weight": 7,
        "value": 19
      },
      {
        "name": "bocal",
        "weight": 5,
        "value": 14
      }
    ]
  }
];

  /* Optimum exact par enumeration de tous les sous-ensembles. */
  function optimum(levelIndex) {
    var level = LEVELS[levelIndex];
    var n = level.items.length;
    var best = -1;
    var bestMask = 0;
    for (var mask = 0; mask < (1 << n); mask++) {
      var weight = 0;
      var value = 0;
      for (var i = 0; i < n; i++) {
        if (mask & (1 << i)) {
          weight += level.items[i].weight;
          value += level.items[i].value;
        }
      }
      if (weight <= level.capacity && value > best) {
        best = value;
        bestMask = mask;
      }
    }
    var picks = [];
    for (var j = 0; j < n; j++) {
      if (bestMask & (1 << j)) picks.push(j);
    }
    return { value: best, picks: picks };
  }

  var OPTIMA = LEVELS.map(function (_, i) { return optimum(i); });

  function createState(levelIndex) {
    return { level: levelIndex, chosen: [], history: [],
             hints: 0, won: false };
  }

  function totals(state) {
    var level = LEVELS[state.level];
    var weight = 0;
    var value = 0;
    state.chosen.forEach(function (i) {
      weight += level.items[i].weight;
      value += level.items[i].value;
    });
    return { weight: weight, value: value,
             capacity: level.capacity,
             target: OPTIMA[state.level].value };
  }

  function refreshWon(state) {
    var t = totals(state);
    state.won = t.weight <= t.capacity && t.value === t.target;
    return state.won;
  }

  function applyToggle(state, index) {
    var at = state.chosen.indexOf(index);
    if (at === -1) state.chosen.push(index);
    else state.chosen.splice(at, 1);
    state.history.push(index);
    refreshWon(state);
    return at === -1;
  }

  function toggle(state, index) {
    var level = LEVELS[state.level];
    if (index < 0 || index >= level.items.length) {
      return { ok: false, reason: 'Objet inconnu.' };
    }
    var added = applyToggle(state, index);
    var item = level.items[index];
    var t = totals(state);
    var reason;
    if (state.won) {
      reason = 'Malle parfaite : ' + t.weight + ' kg sur ' +
        t.capacity + ' et ' + t.value + ' points, le maximum ' +
        'possible. Bon départ !';
    } else if (t.weight > t.capacity) {
      reason = (added ? '« ' + item.name + ' » ajouté, mais la ' +
        'malle déborde : ' : '« ' + item.name + ' » retiré, mais ' +
        'la malle déborde encore : ') + t.weight + ' kg pour ' +
        t.capacity + ' kg maximum. Retire quelque chose.';
    } else {
      reason = (added ? '« ' + item.name + ' » entre dans la malle. '
        : '« ' + item.name + ' » sort de la malle. ') +
        t.weight + '/' + t.capacity + ' kg, ' + t.value + '/' +
        t.target + ' points.';
    }
    return { ok: true, index: index, added: added,
             won: state.won, reason: reason };
  }

  /* Indice : rapproche la malle de l'optimum d'un objet
     (retire un objet de trop, sinon ajoute un objet manquant).
     Repete, il termine toujours sur la malle parfaite. */
  function hint(state) {
    if (state.won) return { ok: false, reason: 'Malle déjà parfaite.' };
    var goal = OPTIMA[state.level].picks;
    var level = LEVELS[state.level];
    var i;
    for (i = 0; i < state.chosen.length; i++) {
      if (goal.indexOf(state.chosen[i]) === -1) {
        var extra = state.chosen[i];
        state.hints += 1;
        applyToggle(state, extra);
        return { ok: true, index: extra, won: state.won,
          reason: 'Indice : retire « ' + level.items[extra].name +
            ' », il prend la place d’objets plus rentables.' };
      }
    }
    for (i = 0; i < goal.length; i++) {
      if (state.chosen.indexOf(goal[i]) === -1) {
        var missing = goal[i];
        state.hints += 1;
        applyToggle(state, missing);
        return { ok: true, index: missing, won: state.won,
          reason: 'Indice : ajoute « ' + level.items[missing].name +
            ' » à la malle.' +
            (state.won ? ' Malle parfaite !' : '') };
      }
    }
    return { ok: false, reason: 'Malle déjà parfaite.' };
  }

  function undo(state) {
    var last = state.history[state.history.length - 1];
    if (last === undefined) {
      return { ok: false, reason: 'Rien à annuler.' };
    }
    state.history.pop();
    var at = state.chosen.indexOf(last);
    if (at === -1) state.chosen.push(last);
    else state.chosen.splice(at, 1);
    refreshWon(state);
    return { ok: true, index: last, won: state.won,
      reason: 'Dernier choix annulé : « ' +
        LEVELS[state.level].items[last].name + ' ».' };
  }

  function levelLabel(i) {
    return 'Niveau ' + (i + 1) + ' : malle de ' +
      LEVELS[i].capacity + ' kg, ' + LEVELS[i].items.length +
      ' objets';
  }

  function progressLabel(state) {
    var t = totals(state);
    return 'Objets : ' + state.chosen.length + ' · Poids : ' +
      t.weight + '/' + t.capacity + ' kg · Valeur : ' + t.value +
      '/' + t.target + ' points · Indices : ' + state.hints;
  }

  function shelfLabel(state) {
    var t = totals(state);
    var names = state.chosen.slice().sort(function (a, b) {
      return a - b;
    }).map(function (i) {
      return LEVELS[state.level].items[i].name;
    });
    return 'Dans la malle (' + t.weight + '/' + t.capacity +
      ' kg, ' + t.value + '/' + t.target + ' points) : ' +
      (names.length ? names.join(', ')
        : 'rien pour le moment, touche un objet pour l’ajouter.');
  }

  function boardMarkup(state) {
    var level = LEVELS[state.level];
    return level.items.map(function (item, i) {
      var picked = state.chosen.indexOf(i) !== -1;
      return '<button type="button" class="pick' +
        (picked ? ' picked' : '') + '" data-index="' + i +
        '" aria-pressed="' + picked + '" aria-label="' +
        (picked ? 'Retirer' : 'Ajouter') + ' « ' + item.name +
        ' », ' + item.weight + ' kilos, ' + item.value +
        ' points">' + (picked ? '✓ ' : '') + item.name +
        '<small>' + item.weight + ' kg · ' + item.value +
        ' pts</small></button>';
    }).join('');
  }

  function startMessage(state) {
    var level = LEVELS[state.level];
    return 'La malle supporte ' + level.capacity + ' kg. Choisis ' +
      'les objets à emporter pour atteindre ' +
      OPTIMA[state.level].value + ' points, le maximum possible, ' +
      'sans dépasser le poids. Touche un objet pour l’ajouter ' +
      'ou le retirer, librement et sans pénalité.';
  }

  return {
    LEVELS: LEVELS,
    OPTIMA: OPTIMA,
    createState: createState,
    totals: totals,
    toggle: toggle,
    hint: hint,
    undo: undo,
    levelLabel: levelLabel,
    progressLabel: progressLabel,
    shelfLabel: shelfLabel,
    boardMarkup: boardMarkup,
    startMessage: startMessage
  };
});
