// Metadata is bundled, same-origin and local. No remote catalogue is trusted.
export const normalize = value => String(value).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
const SLUG = /^[a-z0-9][a-z0-9-]{0,127}$/;
const COVER = /^[0-9a-f]{24}\.svg$/;
export const ONLINE_ORIGIN = 'https://playbed.fr';

export function catalogueIndex(chunks, expected) {
  const all = [], bySlug = new Map();
  for (const chunk of chunks) {
    if (!Array.isArray(chunk) || chunk.length > 1000) throw new Error('Invalid catalogue chunk');
    for (const game of chunk) {
      if (!SLUG.test(game.slug) || bySlug.has(game.slug) || !COVER.test(game.cover)
          || typeof game.name !== 'string' || typeof game.short !== 'string' || typeof game.tag !== 'string'
          || typeof game.offline !== 'boolean' || typeof game.online_mode !== 'boolean' || typeof game.studio_credit !== 'boolean'
          || !['direct','invitation','account'].includes(game.access) || game.offline && game.access!=='direct'
          || typeof game.path !== 'string' || !game.path.startsWith('/') || game.path.startsWith('//')
          || /[\\\u0000-\u001f]/.test(game.path)) throw new Error('Invalid catalogue record');
      const expectedPath = game.slug.startsWith('party-') ? '/salles?jeu=party&party_game='+game.slug.slice(6) : '/start/'+game.slug;
      if(game.path!==expectedPath)throw new Error('Unreviewed game route');
      const target = new URL(game.path, ONLINE_ORIGIN);
      if (target.origin !== ONLINE_ORIGIN || target.hash) throw new Error('Invalid game destination');
      const entry = {...game, online_url: target.href, href: game.offline ? `games/${game.slug}.html` : target.href,
                     search: normalize(`${game.name} ${game.tag} ${game.slug} ${game.short}`)};
      all.push(entry); bySlug.set(entry.slug, entry);
    }
  }
  if (all.length !== expected) throw new Error('Incomplete catalogue');
  return {all, bySlug};
}

export function filterCatalogue(index, query, filter, favorites) {
  const tokens = normalize(query).trim().split(/\s+/).filter(Boolean);
  const fav = new Set(favorites);
  return index.all.filter(game => (filter === 'all' || filter === 'offline' && game.offline
    || filter === 'online' && game.online_mode || filter === 'favorite' && fav.has(game.slug))
    && tokens.every(token => game.search.includes(token)));
}
export function pageCatalogue(items, requested, size) {
  const pages = Math.max(1, Math.ceil(items.length / size));
  const page = Math.max(1, Math.min(pages, requested));
  const start = (page - 1) * size;
  return {page, pages, start, items: items.slice(start, start + size)};
}

// The offline gate may return a slug, never an arbitrary redirect target.
export function localEntry(index, search) {
  const query=new URLSearchParams(search);
  if(query.getAll('pseudo').length!==1||query.get('pseudo')!=='1'||query.getAll('game').length!==1)return null;
  const slug=query.get('game');
  if(!SLUG.test(slug))return null;
  const game=index?.bySlug.get(slug);
  return game?.offline&&game.href===`games/${slug}.html`?game:null;
}
