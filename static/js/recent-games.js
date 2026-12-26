(() => {
  // Only game screens load this script. Keep the existing browser-local list;
  // no request, account association, or change to favorites is needed.
  const key = "playbed-recent-v1";
  let lastRecorded = null;
  function record(slug) {
    if (typeof slug !== "string" || !/^[a-z0-9][a-z0-9-]{0,95}$/.test(slug) || slug === lastRecorded) return;
    lastRecorded = slug;
    try {
      const raw = localStorage.getItem(key);
      const previous = raw === null ? [] : JSON.parse(raw);
      // A blocked/corrupt read must not overwrite previously saved history.
      if (!Array.isArray(previous)) return;
      if (previous[0] === slug && previous.lastIndexOf(slug) === 0) return;
      localStorage.setItem(key, JSON.stringify([slug, ...previous.filter(item => item !== slug)].slice(0, 6)));
    } catch { /* Storage may be unavailable; the game remains usable. */ }
  }
  const marker = document.currentScript?.dataset;
  // Only public catalogue Party games have a reliable destination to reopen.
  const partyGames = new Set((marker?.recentParty || "").split(" ").filter(Boolean));
  window.PlayBedRecents = { recordParty(game) { if (partyGames.has(game)) record("party-" + game); } };
  record(marker?.recentGame);
})();
