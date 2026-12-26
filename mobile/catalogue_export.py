"""Compact local catalogue export. Metadata, not executable game assets, is chunked."""
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

CHUNK_SIZE = 1000
PAGE_SIZE = 24
SLUG = re.compile(r"[a-z0-9][a-z0-9-]{0,127}\Z")


def ordered_slugs(library, preferred, archived):
    seen = set()
    result = []
    for slug in (*preferred, *library):
        if slug in library and slug not in archived and slug not in seen:
            if not SLUG.fullmatch(slug):
                raise ValueError(f"Invalid catalogue slug: {slug}")
            seen.add(slug)
            result.append(slug)
    return result


def online_path(path, slug):
    parsed = urlsplit(path)
    if (not path.startswith('/') or path.startswith('//') or parsed.netloc or parsed.scheme
            or parsed.fragment or '\\' in path or any(ord(char) < 32 for char in path)):
        raise ValueError("Invalid web catalogue destination")
    expected = '/salles?jeu=party&party_game=' + slug.removeprefix('party-') if slug.startswith('party-') else '/start/' + slug
    if path != expected:
        raise ValueError(f"Unreviewed web catalogue route: {slug}")
    return path


def write_cover(out, markup):
    # SVG is rendered exclusively from repository-owned templates, loaded as a
    # decorative image (not injected in the DOM). Identical files are shared.
    raw = markup.encode('utf-8')
    name = sha256(raw).hexdigest()[:24] + '.svg'
    destination = out / 'covers' / name
    if not destination.exists():
        destination.write_bytes(raw)
    return name


def write_chunks(out, games):
    """Deferred, same-origin scripts; no HTTP fetch from remote or file://.

    This works on a Capacitor local origin, including offline. Strings are JSON
    encoded data literals in an external script, never innerHTML or eval.
    """
    directory = out / 'catalogue'
    directory.mkdir(exist_ok=True)
    names = []
    for start in range(0, len(games), CHUNK_SIZE):
        name = f'catalogue/chunk-{start // CHUNK_SIZE:04d}.js'
        data = json.dumps(games[start:start + CHUNK_SIZE], ensure_ascii=True, separators=(',', ':'))
        (out / name).write_text('(globalThis.PlayBedCatalogueChunks ||= []).push(' + data + ');\n', encoding='utf-8')
        names.append(name)
    return names
