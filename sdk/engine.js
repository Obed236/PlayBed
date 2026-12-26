(function (root) {
  'use strict';

  var VERSION = '0.1.0';

  // ---- 1. Aleatoire deterministe (mulberry32) ----
  function createRng(seed) {
    var a = (typeof seed === 'number' ? seed : 0) >>> 0;
    if (a === 0) { a = 0x9e3779b9; }
    return function next() {
      a = (a + 0x6d2b79f5) | 0;
      var t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function rngInt(rng, max) {
    if (typeof max !== 'number' || !(max > 0)) { return 0; }
    return Math.floor(rng() * max);
  }

  function rngPick(rng, items) {
    if (!items || !items.length) { return undefined; }
    return items[rngInt(rng, items.length)];
  }

  // ---- 2. Boucle a pas fixe avec rattrapage plafonne ----
  function createLoop(handlers, options) {
    var o = options || {};
    var step = typeof o.step === 'number' && o.step > 0 ? o.step : 1 / 60;
    var maxSteps = typeof o.maxSteps === 'number' && o.maxSteps >= 1 ? Math.floor(o.maxSteps) : 5;
    var update = typeof handlers.update === 'function' ? handlers.update : function () {};
    var render = typeof handlers.render === 'function' ? handlers.render : function () {};
    var running = false;
    var last = 0;
    var rafId = 0;
    var accumulator = 0;

    function tick(dt) {
      if (typeof dt !== 'number' || !(dt >= 0) || dt > 1) { dt = step; }
      accumulator += dt;
      var steps = 0;
      while (accumulator >= step && steps < maxSteps) {
        update(step);
        accumulator -= step;
        steps += 1;
      }
      if (accumulator >= step * maxSteps) { accumulator = 0; }
      render(Math.max(0, Math.min(accumulator / step, 1)));
      return steps;
    }

    function frame(now) {
      if (!running) { return; }
      if (last === 0) { last = now; }
      tick((now - last) / 1000);
      last = now;
      if (typeof requestAnimationFrame === 'function') {
        rafId = requestAnimationFrame(frame);
      }
    }

    function start() {
      if (running) { return; }
      running = true;
      last = 0;
      if (typeof requestAnimationFrame === 'function') {
        rafId = requestAnimationFrame(frame);
      }
    }

    function stop() {
      running = false;
      if (rafId && typeof cancelAnimationFrame === 'function') {
        cancelAnimationFrame(rafId);
      }
      rafId = 0;
    }

    function reset() { accumulator = 0; last = 0; }

    return {
      start: start, stop: stop, tick: tick, reset: reset,
      isRunning: function () { return running; }
    };
  }

  // ---- 3. Entrees clavier + tactile unifiees ----
  function createInput(bindings, options) {
    var o = options || {};
    var preventDefault = o.preventDefault !== false;
    var down = {};
    var pressed = {};
    var byCode = {};
    var pointerActions = {};
    var detach = null;

    Object.keys(bindings || {}).forEach(function (action) {
      down[action] = false;
      (bindings[action] || []).forEach(function (code) { byCode[code] = action; });
    });
    (o.pointer || []).forEach(function (action) {
      pointerActions[action] = true;
      down[action] = false;
    });

    function apply(action, isDown) {
      if (isDown && !down[action]) { pressed[action] = true; }
      down[action] = isDown !== false;
      return action;
    }

    function handleKey(code, isDown) {
      var action = typeof code === 'string' ? byCode[code] : undefined;
      return action ? apply(action, isDown) : null;
    }

    function handlePointer(action, isDown) {
      return pointerActions[action] ? apply(action, isDown) : null;
    }

    function attach(target) {
      target = target || (typeof window !== 'undefined' ? window : null);
      if (!target || typeof target.addEventListener !== 'function') { return null; }
      function kd(e) { if (handleKey(e.code, true) && preventDefault) { e.preventDefault(); } }
      function ku(e) { if (handleKey(e.code, false) && preventDefault) { e.preventDefault(); } }
      function blur() { releaseAll(); }
      function pd(e) { if (handlePointer('pointer', true) && preventDefault) { e.preventDefault(); } }
      function pu() { handlePointer('pointer', false); }
      target.addEventListener('keydown', kd);
      target.addEventListener('keyup', ku);
      target.addEventListener('blur', blur);
      if (o.pointerEnabled !== false) {
        target.addEventListener('pointerdown', pd);
        target.addEventListener('pointerup', pu);
        target.addEventListener('pointercancel', pu);
      }
      detach = function () {
        target.removeEventListener('keydown', kd);
        target.removeEventListener('keyup', ku);
        target.removeEventListener('blur', blur);
        target.removeEventListener('pointerdown', pd);
        target.removeEventListener('pointerup', pu);
        target.removeEventListener('pointercancel', pu);
        detach = null;
      };
      return detach;
    }

    function isDown(action) { return !!down[action]; }
    function wasPressed(action) { return !!pressed[action]; }
    function endFrame() { pressed = {}; }
    function releaseAll() {
      for (var action in down) { down[action] = false; }
      pressed = {};
    }

    return {
      attach: attach,
      detach: function () { if (detach) { detach(); } },
      handleKey: handleKey,
      handlePointer: handlePointer,
      isDown: isDown,
      wasPressed: wasPressed,
      endFrame: endFrame,
      releaseAll: releaseAll
    };
  }

  // ---- 4. Stockage local sur (repli memoire, jamais d'exception) ----
  function createStorage(storage) {
    var mem = {};
    var real = null;
    try {
      var candidate = storage || (typeof localStorage !== 'undefined' ? localStorage : null);
      if (candidate) {
        candidate.setItem('__pb_probe__', '1');
        candidate.removeItem('__pb_probe__');
        real = candidate;
      }
    } catch (error) { real = null; }

    function get(key, fallback) {
      try {
        var raw = real ? real.getItem(key) : mem[key];
        return raw == null ? fallback : JSON.parse(raw);
      } catch (error) { return fallback; }
    }

    function set(key, value) {
      var raw;
      try { raw = JSON.stringify(value); } catch (error) { return false; }
      if (real) {
        try { real.setItem(key, raw); return true; } catch (error) { return false; }
      }
      mem[key] = raw;
      return true;
    }

    function remove(key) {
      if (real) { try { real.removeItem(key); } catch (error) {} }
      else { delete mem[key]; }
    }

    return { persistent: !!real, get: get, set: set, remove: remove };
  }

  // ---- 5. Accessibilite : annonces aria-live et mouvement reduit ----
  function createA11y(options) {
    var o = options || {};
    var region = o.region || null;
    var reduceMotion = false;
    try {
      reduceMotion = typeof matchMedia === 'function'
        && matchMedia('(prefers-reduced-motion: reduce)').matches;
    } catch (error) { reduceMotion = false; }

    function ensureRegion() {
      if (region) { return region; }
      if (typeof document === 'undefined' || !document.body) { return null; }
      region = document.createElement('div');
      region.setAttribute('aria-live', 'polite');
      region.setAttribute('role', 'status');
      region.style.position = 'absolute';
      region.style.width = '1px';
      region.style.height = '1px';
      region.style.overflow = 'hidden';
      region.style.clip = 'rect(0 0 0 0)';
      document.body.appendChild(region);
      return region;
    }

    function announce(text) {
      if (typeof document === 'undefined' || typeof window === 'undefined') { return false; }
      var node = ensureRegion();
      if (!node) { return false; }
      node.textContent = '';
      window.setTimeout(function () { node.textContent = String(text); }, 30);
      return true;
    }

    return {
      announce: announce,
      region: ensureRegion,
      prefersReducedMotion: function () { return reduceMotion; }
    };
  }

  root.PB = {
    VERSION: VERSION,
    createRng: createRng,
    rngInt: rngInt,
    rngPick: rngPick,
    createLoop: createLoop,
    createInput: createInput,
    createStorage: createStorage,
    createA11y: createA11y
  };
  if (typeof module !== 'undefined' && module.exports) { module.exports = root.PB; }
})(typeof globalThis !== 'undefined' ? globalThis : this);
