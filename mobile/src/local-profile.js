// A name on this device only. Never an account credential or server guest proof.
(() => {
  'use strict';
  const KEY = 'pb-mobile:profile:v1';
  const validAlias = value => typeof value === 'string' && /^[A-Za-z0-9_]{3,18}$/.test(value);
  function readProfile(storage) {
    try {
      const p = JSON.parse(storage.getItem(KEY));
      return p && typeof p === 'object' && !Array.isArray(p) && Object.keys(p).length === 1 && validAlias(p.alias) ? p.alias : null;
    } catch { return null; }
  }
  function saveProfile(storage, value) {
    if (!validAlias(value)) return false;
    try { storage.setItem(KEY, JSON.stringify({alias:value})); return readProfile(storage) === value; }
    catch { return false; }
  }
  globalThis.PlayBedLocalProfile = Object.freeze({KEY, validAlias, readProfile, saveProfile});
})();
