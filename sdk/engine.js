(function (root) {
  'use strict';
  var VERSION = '0.1.0';

  // Deterministic gameplay only. Never use as a security RNG.
  function createRng(seed) {
    var a = (typeof seed === 'number' && Number.isFinite(seed) ? seed : 0) >>> 0;
    return function next() {
      a = (a + 0x6d2b79f5) | 0;
      var t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function rngInt(rng, max) {
    if (!Number.isSafeInteger(max) || max <= 0 || typeof rng !== 'function') { return 0; }
    var n = rng();
    return Number.isFinite(n) && n >= 0 && n < 1 ? Math.min(max - 1, Math.floor(n * max)) : 0;
  }
  function rngPick(rng, items) {
    if (!items || !Number.isSafeInteger(items.length) || items.length <= 0) { return undefined; }
    return items[rngInt(rng, items.length)];
  }

  // Fixed timestep with bounded catch-up and a single cancellable RAF chain.
  function createLoop(handlers, options) {
    var h = handlers || {}, o = options || {};
    var step = Number.isFinite(o.step) && o.step >= 1 / 1000 && o.step <= 1 ? o.step : 1 / 60;
    var maxSteps = Number.isFinite(o.maxSteps) && o.maxSteps >= 1 ? Math.min(120, Math.floor(o.maxSteps)) : 5;
    var update = typeof h.update === 'function' ? h.update : function () {};
    var render = typeof h.render === 'function' ? h.render : function () {};
    var running = false, last = null, rafId = null, accumulator = 0, generation = 0, ticking = false;

    function tick(dt, expectedGeneration) {
      if (ticking) { return 0; }
      if (!Number.isFinite(dt) || dt < 0 || dt > 1) { dt = step; }
      ticking = true;
      var steps = 0;
      try {
        accumulator += dt;
        while (accumulator + step * 1e-10 >= step && steps < maxSteps) {
          accumulator = Math.max(0, accumulator - step);
          update(step);
          steps += 1;
          if (expectedGeneration !== undefined && expectedGeneration !== generation) { return steps; }
        }
        if (accumulator >= step) { accumulator %= step; }
        render(Math.max(0, Math.min(accumulator / step, 1)));
        return steps;
      } finally { ticking = false; }
    }
    function schedule(token) {
      rafId = root.requestAnimationFrame(function (now) {
        if (!running || generation !== token) { return; }
        rafId = null;
        var dt = last === null ? 0 : (now - last) / 1000;
        last = now;
        try { tick(dt, token); } catch (error) { stop(); throw error; }
        if (running && generation === token) { schedule(token); }
      });
    }
    function start() {
      if (running) { return true; }
      if (typeof root.requestAnimationFrame !== 'function') { return false; }
      running = true; last = null; generation += 1;
      schedule(generation); return true;
    }
    function stop() {
      running = false; generation += 1; last = null;
      if (rafId !== null && typeof root.cancelAnimationFrame === 'function') { root.cancelAnimationFrame(rafId); }
      rafId = null;
    }
    function reset() { accumulator = 0; last = null; }
    return {start: start, stop: stop, tick: function (dt) { return tick(dt); }, reset: reset,
      isRunning: function () { return running; }};
  }

  // Independent physical sources; releasing one of two keys does not release an action.
  function createInput(bindings, options) {
    var o = options || {}, actions = Object.create(null), byCode = Object.create(null);
    var pointerActions = Object.create(null), pressed = Object.create(null), detach = null;
    function valid(value) { return typeof value === 'string' && value.length > 0 && value.length <= 80; }
    function add(action) { if (!actions[action]) { actions[action] = new Set(); } }
    Object.keys(bindings || {}).forEach(function (action) {
      if (!valid(action) || !Array.isArray(bindings[action])) { return; }
      add(action);
      bindings[action].forEach(function (code) { if (valid(code)) { byCode[code] = action; } });
    });
    (Array.isArray(o.pointer) ? o.pointer : []).forEach(function (action) {
      if (valid(action)) { pointerActions[action] = true; add(action); }
    });
    function apply(action, source, isDown) {
      var sources = actions[action];
      if (isDown) { if (!sources.size) { pressed[action] = true; } sources.add(source); }
      else { sources.delete(source); }
      return action;
    }
    function handleKey(code, isDown) {
      var action = typeof code === 'string' ? byCode[code] : undefined;
      return action ? apply(action, 'key:' + code, isDown !== false) : null;
    }
    function handlePointer(action, isDown, pointerId) {
      return typeof action === 'string' && pointerActions[action] ? apply(action, 'pointer:' + (pointerId === undefined ? 'manual' : pointerId), isDown !== false) : null;
    }
    function releaseAll() {
      Object.keys(actions).forEach(function (action) { actions[action].clear(); });
      pressed = Object.create(null);
    }
    function attach(target) {
      if (detach) { detach(); }
      target = target || (typeof window !== 'undefined' ? window : null);
      if (!target || typeof target.addEventListener !== 'function') { return null; }
      var ownerWindow = target.ownerDocument && target.ownerDocument.defaultView || (typeof window !== 'undefined' ? window : target);
      var ownerDocument = ownerWindow.document;
      var listeners = [];
      function on(el, type, fn) { if (el && typeof el.addEventListener === 'function') { el.addEventListener(type, fn); listeners.push([el,type,fn]); } }
      function interactive(e) {
        var el = e.target;
        return el && (el.isContentEditable || typeof el.closest === 'function' && el.closest('input,textarea,select,button,a[href],[contenteditable]:not([contenteditable="false"])'));
      }
      function prevent(e) { if (o.preventDefault !== false && e.cancelable) { e.preventDefault(); } }
      function kd(e) { if (!interactive(e) && !e.ctrlKey && !e.metaKey && !e.altKey && handleKey(e.code, true)) { prevent(e); } }
      function ku(e) { var action = byCode[e.code]; var held = action && actions[action].has('key:' + e.code); handleKey(e.code, false); if (held && !interactive(e)) { prevent(e); } }
      function pd(e) { if (!interactive(e) && (e.button === 0 || e.pointerType === 'touch') && handlePointer('pointer', true, e.pointerId)) { prevent(e); } }
      function pu(e) { handlePointer('pointer', false, e.pointerId); }
      on(target, 'keydown', kd); on(ownerWindow, 'keyup', ku); on(ownerWindow, 'blur', releaseAll);
      on(target, 'focusout', function (e) { if (!target.contains || !target.contains(e.relatedTarget)) { releaseAll(); } });
      on(ownerDocument, 'visibilitychange', function () { if (ownerDocument.hidden) { releaseAll(); } });
      if (o.pointerEnabled !== false) { on(target, 'pointerdown', pd); on(ownerWindow, 'pointerup', pu); on(ownerWindow, 'pointercancel', pu); on(target, 'lostpointercapture', pu); }
      var remove = function () {
        listeners.forEach(function (l) { l[0].removeEventListener(l[1], l[2]); });
        listeners = [];
        if (detach === remove) { detach = null; releaseAll(); }
      };
      detach = remove; return remove;
    }
    return {attach: attach, detach: function () { if (detach) { detach(); } }, handleKey: handleKey,
      handlePointer: handlePointer, isDown: function (action) { return !!actions[action] && actions[action].size > 0; },
      wasPressed: function (action) { return !!pressed[action]; }, endFrame: function () { pressed = Object.create(null); }, releaseAll: releaseAll};
  }

  // Explicit per-game namespace; omitting it gives isolated memory only.
  // This is a convenience wrapper, not an isolation boundary for untrusted JS.
  function createStorage(namespace, storage) {
    var mem = new Map(), real = null;
    var prefix = typeof namespace === 'string' && /^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(namespace) && namespace.length <= 64 ? 'pb-sdk:' + namespace + ':' : null;
    try {
      var candidate = prefix ? (storage || (typeof localStorage !== 'undefined' ? localStorage : null)) : null;
      if (candidate && typeof candidate.getItem === 'function' && typeof candidate.setItem === 'function' && typeof candidate.removeItem === 'function') { candidate.getItem(prefix + 'probe'); real = candidate; }
    } catch (error) { real = null; }
    function valid(key) { return typeof key === 'string' && /^[a-zA-Z0-9_.-]{1,80}$/.test(key); }
    function get(key, fallback) {
      if (!valid(key)) { return fallback; }
      var raw = mem.get(key);
      if (real) { try { raw = real.getItem(prefix + key); if (raw === null) { mem.delete(key); } else { mem.set(key,raw); } } catch (error) { real = null; } }
      try { return raw == null ? fallback : JSON.parse(raw); } catch (error) { return fallback; }
    }
    function set(key, value) {
      if (!valid(key)) { return false; }
      var raw;
      try { raw = JSON.stringify(value); } catch (error) { return false; }
      if (typeof raw !== 'string' || raw.length > 65536) { return false; }
      mem.set(key, raw);
      if (real) { try { real.setItem(prefix + key, raw); } catch (error) { real = null; } }
      return true;
    }
    function remove(key) {
      if (!valid(key)) { return false; }
      mem.delete(key);
      if (real) { try { real.removeItem(prefix + key); } catch (error) { real = null; return false; } }
      return true;
    }
    return {get persistent() { return !!real; }, get: get, set: set, remove: remove};
  }

  // Dynamic motion preference and one polite atomic announcement region.
  function createA11y(options) {
    var o = options || {}, region = o.region || null, owned = false, timer = null, destroyed = false;
    function ensureRegion() {
      if (destroyed || typeof document === 'undefined' || !document.body) { return null; }
      if (!region) { region = document.createElement('div'); region.className = 'pb-visually-hidden'; document.body.appendChild(region); owned = true; }
      region.setAttribute('aria-live', 'polite'); region.setAttribute('role', 'status'); region.setAttribute('aria-atomic', 'true');
      return region;
    }
    function announce(text) {
      var node = ensureRegion();
      if (!node || typeof window === 'undefined') { return false; }
      if (timer !== null) { window.clearTimeout(timer); }
      node.textContent = '';
      timer = window.setTimeout(function () { if (!destroyed) { node.textContent = String(text); } timer = null; }, 30);
      return true;
    }
    function destroy() {
      destroyed = true;
      if (timer !== null && typeof window !== 'undefined') { window.clearTimeout(timer); }
      timer = null; if (owned && region) { region.remove(); } region = null;
    }
    return {announce: announce, region: ensureRegion, destroy: destroy, prefersReducedMotion: function () {
      try { return typeof root.matchMedia === 'function' && root.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (error) { return false; }
    }};
  }
  root.PB = {VERSION: VERSION, createRng: createRng, rngInt: rngInt, rngPick: rngPick, createLoop: createLoop, createInput: createInput, createStorage: createStorage, createA11y: createA11y};
  if (typeof module !== 'undefined' && module.exports) { module.exports = root.PB; }
})(typeof globalThis !== 'undefined' ? globalThis : this);
