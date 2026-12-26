(() => {
  const FAVORITES_KEY = "playbed-favorites-v1";
  const RECENT_KEY = "playbed-recent-v1";
  const PLAYERS_KEY = "playbed-followed-players-v1";
  // Analytics disabled until a separate, valid opt-in configuration exists.
  const push = () => {};

  const sessionLists = new Map();
  const readList = (key) => {
    if (sessionLists.has(key)) return sessionLists.get(key);
    try {
      const value = JSON.parse(localStorage.getItem(key));
      return Array.isArray(value) ? value : [];
    } catch {
      return [];
    }
  };
  const writeList = (key, value) => {
    sessionLists.set(key, value);
    try {
      localStorage.setItem(key, JSON.stringify(value));
    } catch {
      // Keep controls usable when browser storage is unavailable.
      const notice = document.getElementById("favoriteStorageNotice");
      if (notice) notice.hidden = false;
    }
  };

  const gameCards = [...document.querySelectorAll("[data-game-card]")];
  const favoritesOnly = document.getElementById("favoritesOnly");
  const catalogueFavorites = document.getElementById("catalogueFavorites");

  if (favoritesOnly && catalogueFavorites) {
    favoritesOnly.hidden = false;
    favoritesOnly.addEventListener("click", () => {
      catalogueFavorites.hidden = !catalogueFavorites.hidden;
      favoritesOnly.setAttribute("aria-expanded", String(!catalogueFavorites.hidden));
      if (!catalogueFavorites.hidden) renderQuickLists();
    });
  }

  const syncFavoriteButtons = () => {
    const favorites = new Set(readList(FAVORITES_KEY));
    document.querySelectorAll("[data-favorite-game]").forEach((button) => {
      const active = favorites.has(button.dataset.favoriteGame);
      button.classList.toggle("active", active);
      button.setAttribute("aria-pressed", String(active));
      button.title = active ? "Retirer des favoris" : "Ajouter aux favoris";
      button.textContent = active ? "-" : "+";
    });
  };

  const syncFollowButtons = () => {
    const followed = new Set(readList(PLAYERS_KEY));
    document.querySelectorAll("[data-follow-player]").forEach((button) => {
      const pseudo = button.dataset.followPlayer;
      const active = followed.has(pseudo);
      button.classList.toggle("active", active);
      button.setAttribute("aria-pressed", String(active));
      button.textContent = active ? "Joueur suivi" : "Suivre ce joueur";
    });
  };

  document.addEventListener("click", (event) => {
    const favoriteButton = event.target.closest("[data-favorite-game]");
    if (favoriteButton) {
      event.preventDefault();
      const slug = favoriteButton.dataset.favoriteGame;
      const favorites = readList(FAVORITES_KEY);
      const exists = favorites.includes(slug);
      const next = exists ? favorites.filter((item) => item !== slug) : [slug, ...favorites].slice(0, 20);
      writeList(FAVORITES_KEY, next);
      syncFavoriteButtons();
      renderQuickLists();
      push("favorite_toggle", { game: slug, favorite: !exists });
      return;
    }

    const followButton = event.target.closest("[data-follow-player]");
    if (followButton) {
      event.preventDefault();
      const pseudo = followButton.dataset.followPlayer;
      const followed = readList(PLAYERS_KEY);
      const exists = followed.includes(pseudo);
      const next = exists ? followed.filter((item) => item !== pseudo) : [pseudo, ...followed].slice(0, 20);
      writeList(PLAYERS_KEY, next);
      syncFollowButtons();
      renderQuickLists();
      push("player_follow_toggle", { followed: !exists });
      return;
    }

    const startLink = event.target.closest("[data-game-start]");
    if (startLink) {
      const slug = startLink.dataset.gameStart;
      const recent = readList(RECENT_KEY).filter((item) => item !== slug);
      recent.unshift(slug);
      writeList(RECENT_KEY, recent.slice(0, 6));
      push("game_start", { game: slug, source: startLink.dataset.source || "unknown" });
    }

    const shareButton = event.target.closest("[data-share-url]");
    if (shareButton) {
      event.preventDefault();
      const url = shareButton.dataset.shareUrl;
      const title = shareButton.dataset.shareTitle || "PlayBed";
      if (navigator.share) {
        navigator.share({ title, url }).then(() => push("share", { method: "native" })).catch(() => {});
      } else if (navigator.clipboard) {
        navigator.clipboard.writeText(url).then(() => {
          const previous = shareButton.textContent;
          shareButton.textContent = "Lien copié ";
          push("share", { method: "clipboard" });
          setTimeout(() => { shareButton.textContent = previous || "Partager"; }, 1800);
        });
      }
    }
  });

  const gameMeta = new Map([...gameCards, ...document.querySelectorAll("[data-game-meta]")].map((card) => [card.dataset.gameSlug, {
    name: card.dataset.gameName,
    emoji: card.dataset.gameEmoji,
    url: card.dataset.gameStartUrl,
  }]));

  const renderGameList = (container, slugs, emptyText) => {
    if (!container) return;
    const items = slugs.map((slug) => ({ slug, ...gameMeta.get(slug) })).filter((item) => item.name && item.url);
    const homeSection = container.closest(".library-section");
    if (homeSection && homeSection !== catalogueFavorites) homeSection.hidden = !items.length;
    if (!items.length) {
      container.innerHTML = `<p class="growth-empty">${emptyText}</p>`;
      return;
    }
    container.innerHTML = items.map((item) => {
      const link = `<a class="quick-game-link" href="${escapeHtml(item.url)}" data-game-start="${escapeHtml(item.slug)}" data-source="quick-list">
        <span>${escapeHtml(item.emoji || "PB")}</span><strong>${escapeHtml(item.name)}</strong><small>Jouer →</small>
      </a>`;
      return container.id === "favoriteGames"
        ? `<div class="quick-favorite-row">${link}<button type="button" class="favorite-button quick-favorite-remove" data-favorite-game="${escapeHtml(item.slug)}" aria-label="Retirer ${escapeHtml(item.name)} des favoris" aria-pressed="true" title="Retirer des favoris">-</button></div>`
        : link;
    }).join("");
  };

  const renderPlayers = () => {
    const container = document.getElementById("followedPlayers");
    if (!container) return;
    const players = readList(PLAYERS_KEY);
    if (!players.length) {
      container.innerHTML = '<p class="growth-empty">Les profils que tu suis apparaîtront ici.</p>';
      return;
    }
    container.innerHTML = players.map((pseudo) => `
      <a class="quick-game-link" href="/joueur/${encodeURIComponent(pseudo)}">
        <span></span><strong>${escapeHtml(pseudo)}</strong><small>Profil →</small>
      </a>`).join("");
  };

  const escapeHtml = (value) => String(value).replace(/[&<>'"]/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", "'": "&#39;", '"': "&quot;"
  })[char]);

  let lookupVersion = 0;
  const renderQuickLists = async () => {
    const recentContainer = document.getElementById("recentGames");
    const favoriteContainer = document.getElementById("favoriteGames");
    const favorites = readList(FAVORITES_KEY).filter(slug => typeof slug === "string").slice(0, 20);
    const recents = readList(RECENT_KEY).filter(slug => typeof slug === "string").slice(0, 6);
    const render = () => {
      renderGameList(recentContainer, recents, "Tes jeux récents apparaîtront ici.");
      renderGameList(favoriteContainer, favorites, "Ajoute un jeu en favori avec le bouton +.");
      renderPlayers();
    };
    const version = ++lookupVersion;
    render();
    if (!recentContainer && !favoriteContainer) return;
    if (catalogueFavorites?.hidden) return;
    const requested = [...new Set([...(recentContainer ? recents : []), ...(favoriteContainer ? favorites : [])])]
      .filter(slug => /^[a-z0-9][a-z0-9-]{0,95}$/.test(slug) && !gameMeta.has(slug));
    if (!requested.length) return;
    try {
      // Only public game identifiers are resolved, never a full catalogue
      // payload or account identity. Local lists remain in the browser.
      const response = await fetch("/api/catalogue/jeux", {
        method: "POST", credentials: "same-origin", cache: "no-store",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({slugs: requested})
      });
      if (!response.ok) throw new Error("Catalogue indisponible");
      const items = await response.json();
      requested.forEach(slug => { if (items[slug]?.url) gameMeta.set(slug, items[slug]); });
      if (version === lookupVersion) render();
    } catch {
      if (version !== lookupVersion) return;
      const note = document.getElementById("favoriteStorageNotice");
      if (note) {
        note.textContent = "Certains jeux favoris ou récents sont momentanément indisponibles.";
        note.hidden = false;
      }
    }
  };

  syncFavoriteButtons();
  syncFollowButtons();
  renderQuickLists();

  const points = document.querySelector(".points-earned");
  if (points) {
    const shell = document.querySelector("[data-current-game]");
    push("game_complete", { game: shell?.dataset.currentGame || "unknown" });
  }

  const memoryResult = document.getElementById("memoryResult");
  if (memoryResult && window.MutationObserver) {
    let fired = false;
    new MutationObserver(() => {
      if (!fired && !memoryResult.hidden && /points|Bravo/i.test(memoryResult.textContent || "")) {
        fired = true;
        push("game_complete", { game: "memory" });
      }
    }).observe(memoryResult, { childList: true, characterData: true, subtree: true, attributes: true });
  }

  document.querySelectorAll("[data-mission-complete='true']").forEach((mission) => {
    push("mission_completed_view", { mission: mission.dataset.missionName || "unknown" });
  });

  if ("PerformanceObserver" in window) {
    let clsValue = 0;
    let lcpValue = 0;
    let inpValue = 0;
    try {
      new PerformanceObserver((list) => {
        const entries = list.getEntries();
        if (entries.length) lcpValue = entries[entries.length - 1].startTime;
      }).observe({ type: "largest-contentful-paint", buffered: true });
    } catch {}
    try {
      new PerformanceObserver((list) => {
        list.getEntries().forEach((entry) => { if (!entry.hadRecentInput) clsValue += entry.value; });
      }).observe({ type: "layout-shift", buffered: true });
    } catch {}
    try {
      new PerformanceObserver((list) => {
        list.getEntries().forEach((entry) => { inpValue = Math.max(inpValue, entry.duration || 0); });
      }).observe({ type: "event", durationThreshold: 40, buffered: true });
    } catch {}
    window.addEventListener("pagehide", () => {
      if (lcpValue) push("web_vital", { metric: "LCP", value: Math.round(lcpValue) });
      if (clsValue) push("web_vital", { metric: "CLS", value: Math.round(clsValue * 1000) / 1000 });
      if (inpValue) push("web_vital", { metric: "INP", value: Math.round(inpValue) });
    }, { once: true });
  }
})();
