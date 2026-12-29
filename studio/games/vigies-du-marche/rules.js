/* Les vigies du marche - regles pures (UMD, sans DOM).
   Mecanique originale PlayBed : des etals relies par des
   allees. Une vigie placee sur un etal surveille cet etal et
   tous ses voisins directs. Le joueur place librement des
   vigies ; il gagne quand tout le marche est surveille avec
   le nombre minimum possible de vigies. Ce minimum, et
   l'ensemble qui l'atteint, sont calcules ici par enumeration
   exhaustive des sous-ensembles (au plus 14 etals) : les
   tests verifient par un oracle independant que l'ensemble
   minimum est unique a chaque niveau. Aucune solution n'est
   stockee dans les donnees. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.VigiesRules = factory();
  }
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  var LEVELS = [
  {
    "nodes": [
      {
        "name": "Épices",
        "x": 50,
        "y": 85
      },
      {
        "name": "Poivrons",
        "x": 89,
        "y": 49
      },
      {
        "name": "Jouets",
        "x": 14,
        "y": 15
      },
      {
        "name": "Sels",
        "x": 14,
        "y": 51
      },
      {
        "name": "Pâtes",
        "x": 49,
        "y": 47
      },
      {
        "name": "Fenouil",
        "x": 10,
        "y": 87
      },
      {
        "name": "Gingembre",
        "x": 88,
        "y": 15
      },
      {
        "name": "Agrumes",
        "x": 89,
        "y": 85
      }
    ],
    "edges": [
      [
        0,
        1
      ],
      [
        0,
        3
      ],
      [
        0,
        4
      ],
      [
        0,
        5
      ],
      [
        1,
        4
      ],
      [
        1,
        6
      ],
      [
        1,
        7
      ],
      [
        2,
        3
      ],
      [
        3,
        5
      ],
      [
        4,
        5
      ]
    ]
  },
  {
    "nodes": [
      {
        "name": "Fleurs",
        "x": 11,
        "y": 86
      },
      {
        "name": "Melons",
        "x": 10,
        "y": 51
      },
      {
        "name": "Concombres",
        "x": 48,
        "y": 86
      },
      {
        "name": "Thé",
        "x": 47,
        "y": 47
      },
      {
        "name": "Persil",
        "x": 87,
        "y": 51
      },
      {
        "name": "Oignons",
        "x": 88,
        "y": 84
      },
      {
        "name": "Graines",
        "x": 51,
        "y": 11
      },
      {
        "name": "Vanille",
        "x": 86,
        "y": 17
      },
      {
        "name": "Cumin",
        "x": 12,
        "y": 16
      }
    ],
    "edges": [
      [
        0,
        3
      ],
      [
        1,
        2
      ],
      [
        1,
        6
      ],
      [
        1,
        8
      ],
      [
        2,
        4
      ],
      [
        2,
        5
      ],
      [
        3,
        4
      ],
      [
        3,
        5
      ],
      [
        3,
        7
      ],
      [
        3,
        8
      ],
      [
        4,
        5
      ],
      [
        4,
        7
      ],
      [
        6,
        7
      ]
    ]
  },
  {
    "nodes": [
      {
        "name": "Pâtisserie",
        "x": 11,
        "y": 13
      },
      {
        "name": "Citrons",
        "x": 63,
        "y": 53
      },
      {
        "name": "Betteraves",
        "x": 37,
        "y": 88
      },
      {
        "name": "Thym",
        "x": 12,
        "y": 84
      },
      {
        "name": "Avoine",
        "x": 13,
        "y": 52
      },
      {
        "name": "Fromages",
        "x": 88,
        "y": 50
      },
      {
        "name": "Anis",
        "x": 63,
        "y": 11
      },
      {
        "name": "Savons",
        "x": 90,
        "y": 11
      },
      {
        "name": "Volaille",
        "x": 40,
        "y": 48
      },
      {
        "name": "Bougies",
        "x": 40,
        "y": 12
      }
    ],
    "edges": [
      [
        0,
        9
      ],
      [
        1,
        2
      ],
      [
        1,
        5
      ],
      [
        1,
        7
      ],
      [
        3,
        4
      ],
      [
        3,
        8
      ],
      [
        4,
        9
      ],
      [
        6,
        7
      ],
      [
        6,
        8
      ],
      [
        8,
        9
      ]
    ]
  },
  {
    "nodes": [
      {
        "name": "Poires",
        "x": 90,
        "y": 52
      },
      {
        "name": "Jus",
        "x": 88,
        "y": 14
      },
      {
        "name": "Fruits",
        "x": 62,
        "y": 13
      },
      {
        "name": "Huiles",
        "x": 37,
        "y": 84
      },
      {
        "name": "Salades",
        "x": 62,
        "y": 53
      },
      {
        "name": "Poissons",
        "x": 36,
        "y": 48
      },
      {
        "name": "Légumes",
        "x": 61,
        "y": 85
      },
      {
        "name": "Tournesol",
        "x": 13,
        "y": 52
      },
      {
        "name": "Boulangerie",
        "x": 13,
        "y": 85
      },
      {
        "name": "Riz",
        "x": 89,
        "y": 86
      },
      {
        "name": "Raisins",
        "x": 13,
        "y": 16
      }
    ],
    "edges": [
      [
        0,
        1
      ],
      [
        0,
        4
      ],
      [
        0,
        9
      ],
      [
        1,
        2
      ],
      [
        2,
        4
      ],
      [
        2,
        5
      ],
      [
        3,
        4
      ],
      [
        3,
        6
      ],
      [
        3,
        7
      ],
      [
        5,
        6
      ],
      [
        5,
        7
      ],
      [
        5,
        10
      ],
      [
        6,
        9
      ],
      [
        7,
        8
      ]
    ]
  },
  {
    "nodes": [
      {
        "name": "Pois",
        "x": 36,
        "y": 89
      },
      {
        "name": "Œufs",
        "x": 35,
        "y": 16
      },
      {
        "name": "Menthe",
        "x": 91,
        "y": 16
      },
      {
        "name": "Maïs",
        "x": 61,
        "y": 13
      },
      {
        "name": "Paprika",
        "x": 64,
        "y": 51
      },
      {
        "name": "Basilic",
        "x": 61,
        "y": 88
      },
      {
        "name": "Lavande",
        "x": 11,
        "y": 86
      },
      {
        "name": "Poireaux",
        "x": 89,
        "y": 51
      },
      {
        "name": "Bijoux",
        "x": 86,
        "y": 85
      },
      {
        "name": "Muscade",
        "x": 35,
        "y": 51
      },
      {
        "name": "Ail",
        "x": 13,
        "y": 16
      },
      {
        "name": "Millet",
        "x": 15,
        "y": 49
      }
    ],
    "edges": [
      [
        0,
        4
      ],
      [
        0,
        5
      ],
      [
        0,
        11
      ],
      [
        1,
        9
      ],
      [
        2,
        3
      ],
      [
        2,
        4
      ],
      [
        2,
        7
      ],
      [
        4,
        5
      ],
      [
        4,
        7
      ],
      [
        4,
        9
      ],
      [
        5,
        8
      ],
      [
        6,
        9
      ],
      [
        9,
        10
      ],
      [
        9,
        11
      ],
      [
        10,
        11
      ]
    ]
  },
  {
    "nodes": [
      {
        "name": "Coriandre",
        "x": 65,
        "y": 16
      },
      {
        "name": "Chocolat",
        "x": 39,
        "y": 40
      },
      {
        "name": "Orge",
        "x": 88,
        "y": 86
      },
      {
        "name": "Choux",
        "x": 61,
        "y": 38
      },
      {
        "name": "Vinaigres",
        "x": 86,
        "y": 16
      },
      {
        "name": "Tissus",
        "x": 61,
        "y": 59
      },
      {
        "name": "Pommes",
        "x": 11,
        "y": 12
      },
      {
        "name": "Poterie",
        "x": 36,
        "y": 16
      },
      {
        "name": "Romarin",
        "x": 86,
        "y": 40
      },
      {
        "name": "Farines",
        "x": 64,
        "y": 85
      },
      {
        "name": "Noix",
        "x": 37,
        "y": 86
      },
      {
        "name": "Radis",
        "x": 9,
        "y": 61
      },
      {
        "name": "Poivres",
        "x": 86,
        "y": 64
      },
      {
        "name": "Champignons",
        "x": 11,
        "y": 39
      }
    ],
    "edges": [
      [
        0,
        8
      ],
      [
        1,
        3
      ],
      [
        1,
        6
      ],
      [
        1,
        7
      ],
      [
        1,
        11
      ],
      [
        1,
        13
      ],
      [
        2,
        5
      ],
      [
        2,
        9
      ],
      [
        2,
        12
      ],
      [
        3,
        4
      ],
      [
        3,
        5
      ],
      [
        3,
        8
      ],
      [
        3,
        12
      ],
      [
        4,
        8
      ],
      [
        5,
        8
      ],
      [
        5,
        10
      ],
      [
        5,
        12
      ],
      [
        6,
        7
      ],
      [
        6,
        13
      ],
      [
        8,
        12
      ],
      [
        9,
        10
      ],
      [
        10,
        11
      ],
      [
        11,
        13
      ]
    ]
  }
];

  function neighbours(levelIndex) {
    var level = LEVELS[levelIndex];
    var adj = level.nodes.map(function (_, i) { return [i]; });
    level.edges.forEach(function (e) {
      adj[e[0]].push(e[1]);
      adj[e[1]].push(e[0]);
    });
    return adj;
  }

  var ADJ = LEVELS.map(function (_, i) { return neighbours(i); });

  /* Minimum exact par enumeration de tous les sous-ensembles. */
  function optimum(levelIndex) {
    var n = LEVELS[levelIndex].nodes.length;
    var adj = ADJ[levelIndex];
    var best = n + 1;
    var bestMask = 0;
    for (var mask = 0; mask < (1 << n); mask++) {
      var count = 0;
      var covered = {};
      var coveredCount = 0;
      for (var i = 0; i < n; i++) {
        if (mask & (1 << i)) {
          count++;
          adj[i].forEach(function (j) {
            if (!covered[j]) { covered[j] = true; coveredCount++; }
          });
        }
      }
      if (coveredCount === n && count < best) {
        best = count;
        bestMask = mask;
      }
    }
    var picks = [];
    for (var k = 0; k < n; k++) {
      if (bestMask & (1 << k)) picks.push(k);
    }
    return { count: best, picks: picks };
  }

  var OPTIMA = LEVELS.map(function (_, i) { return optimum(i); });

  function createState(levelIndex) {
    return { level: levelIndex, chosen: [], history: [],
             hints: 0, won: false };
  }

  function coverage(state) {
    var adj = ADJ[state.level];
    var covered = LEVELS[state.level].nodes.map(function () {
      return false;
    });
    state.chosen.forEach(function (i) {
      adj[i].forEach(function (j) { covered[j] = true; });
    });
    var count = covered.filter(Boolean).length;
    return { covered: covered, coveredCount: count,
             total: covered.length,
             target: OPTIMA[state.level].count };
  }

  function refreshWon(state) {
    var c = coverage(state);
    state.won = c.coveredCount === c.total &&
      state.chosen.length === c.target;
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
    if (index < 0 || index >= level.nodes.length) {
      return { ok: false, reason: 'Étal inconnu.' };
    }
    var added = applyToggle(state, index);
    var name = level.nodes[index].name;
    var c = coverage(state);
    var reason;
    if (state.won) {
      reason = 'Marché entièrement surveillé avec seulement ' +
        c.target + ' vigies : impossible de faire mieux. Bravo !';
    } else if (c.coveredCount === c.total) {
      reason = 'Tout est surveillé, mais avec ' +
        state.chosen.length + ' vigies au lieu de ' + c.target +
        ' : retire les vigies en trop sans découvrir d’étal.';
    } else {
      reason = (added ? 'Vigie placée sur « ' + name + ' ». '
        : 'Vigie retirée de « ' + name + ' ». ') +
        c.coveredCount + '/' + c.total + ' étals surveillés, ' +
        state.chosen.length + '/' + c.target + ' vigies.';
    }
    return { ok: true, index: index, added: added,
             won: state.won, reason: reason };
  }

  /* Indice : rapproche les vigies de l'ensemble minimum d'un
     etal (retire une vigie de trop, sinon en ajoute une
     manquante). Repete, il termine toujours sur la victoire. */
  function hint(state) {
    if (state.won) {
      return { ok: false, reason: 'Marché déjà surveillé au minimum.' };
    }
    var goal = OPTIMA[state.level].picks;
    var level = LEVELS[state.level];
    var i;
    for (i = 0; i < state.chosen.length; i++) {
      if (goal.indexOf(state.chosen[i]) === -1) {
        var extra = state.chosen[i];
        state.hints += 1;
        applyToggle(state, extra);
        return { ok: true, index: extra, won: state.won,
          reason: 'Indice : la vigie de « ' +
            level.nodes[extra].name + ' » n’est pas indispensable ' +
            'au minimum, retire-la.' };
      }
    }
    for (i = 0; i < goal.length; i++) {
      if (state.chosen.indexOf(goal[i]) === -1) {
        var missing = goal[i];
        state.hints += 1;
        applyToggle(state, missing);
        return { ok: true, index: missing, won: state.won,
          reason: 'Indice : place une vigie sur « ' +
            level.nodes[missing].name + ' ».' +
            (state.won ? ' Marché surveillé au minimum !' : '') };
      }
    }
    return { ok: false, reason: 'Marché déjà surveillé au minimum.' };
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
        LEVELS[state.level].nodes[last].name + ' ».' };
  }

  function levelLabel(i) {
    return 'Niveau ' + (i + 1) + ' : ' + LEVELS[i].nodes.length +
      ' étals, ' + OPTIMA[i].count + ' vigies au minimum';
  }

  function progressLabel(state) {
    var c = coverage(state);
    return 'Étals surveillés : ' + c.coveredCount + '/' + c.total +
      ' · Vigies : ' + state.chosen.length + '/' + c.target +
      ' · Indices : ' + state.hints;
  }

  function shelfLabel(state) {
    var c = coverage(state);
    var names = state.chosen.slice().sort(function (a, b) {
      return a - b;
    }).map(function (i) {
      return LEVELS[state.level].nodes[i].name;
    });
    var uncovered = [];
    c.covered.forEach(function (ok, i) {
      if (!ok) uncovered.push(LEVELS[state.level].nodes[i].name);
    });
    return 'Vigies : ' + (names.length ? names.join(', ') : 'aucune') +
      ' · Étals non surveillés : ' +
      (uncovered.length ? uncovered.join(', ') : 'aucun') + '.';
  }

  function boardMarkup(state) {
    var level = LEVELS[state.level];
    var c = coverage(state);
    var lines = level.edges.map(function (e) {
      var a = level.nodes[e[0]];
      var b = level.nodes[e[1]];
      return '<line class="alley" x1="' + a.x + '" y1="' + a.y +
        '" x2="' + b.x + '" y2="' + b.y + '"/>';
    }).join('');
    var buttons = level.nodes.map(function (node, i) {
      var picked = state.chosen.indexOf(i) !== -1;
      var covered = c.covered[i];
      var around = ADJ[state.level][i].filter(function (j) {
        return j !== i;
      }).map(function (j) { return level.nodes[j].name; });
      return '<button type="button" class="pick' +
        (picked ? ' picked' : covered ? ' covered' : '') +
        '" data-index="' + i + '" style="left:' + node.x +
        '%;top:' + node.y + '%" aria-pressed="' + picked +
        '" aria-label="' + (picked ? 'Retirer la vigie de'
          : 'Placer une vigie sur') + ' « ' + node.name + ' »' +
        (covered ? ', étal surveillé' : ', étal non surveillé') +
        ', voisins : ' + around.join(', ') + '">' +
        (picked ? '◉ ' : '') + node.name + '</button>';
    }).join('');
    return '<svg viewBox="0 0 100 100" preserveAspectRatio="none" ' +
      'aria-hidden="true">' + lines + '</svg>' + buttons;
  }

  function startMessage(state) {
    var level = LEVELS[state.level];
    return 'Place des vigies sur les étals : une vigie surveille ' +
      'son étal et tous les étals voisins reliés par une allée. ' +
      'Surveille les ' + level.nodes.length + ' étals avec ' +
      'seulement ' + OPTIMA[state.level].count + ' vigies, le ' +
      'minimum possible. Touche un étal pour y placer ou en ' +
      'retirer une vigie, librement et sans pénalité.';
  }

  return {
    LEVELS: LEVELS,
    ADJ: ADJ,
    OPTIMA: OPTIMA,
    createState: createState,
    coverage: coverage,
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
