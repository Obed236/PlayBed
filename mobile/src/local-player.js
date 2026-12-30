// Hydrate explicitly marked display labels before any deferred game engine runs.
// This affects names only; local records remain device-wide and web identity is separate.
(() => {
  'use strict';
  let storage;try { storage=window.localStorage; } catch {}
  const alias=globalThis.PlayBedLocalProfile.readProfile(storage);
  if(!alias)return; // The offline gate redirects a missing/invalid profile.
  for(const node of document.querySelectorAll('[data-local-player="true"]'))node.dataset.player=alias;
  for(const node of document.querySelectorAll('[data-local-player-text="true"]'))node.textContent=alias;
})();
