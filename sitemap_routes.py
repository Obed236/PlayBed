"""Canonical public index, built from the same registries as the page routes."""
from xml.etree import ElementTree as ET

from flask import Response, render_template, url_for
from identity_policy import PUBLIC_ENDPOINTS
from platform_routes import GAME_CONTENT, GUIDES

ORIGIN = "https://playbed.fr"
NAMESPACE = "http://www.sitemaps.org/schemas/sitemap/0.9"

# Explicit public information routes. Do not infer indexability from Flask's
# URL map: account, room, game, admin and API routes may also accept GET.
PUBLIC_PAGES = (
    "home", "about_page", "creator_page", "how_to_play_page", "faq_page",
    "site_map_page", "leaderboard", "platform_guides", "platform_news",
    "platform_contact", "platform_legal", "privacy_page", "terms_page",
    "games_catalog", "studio_public",
)


def game_detail_indexable(slug):
    # The existing adult-game indexing policy deliberately excludes this
    # entire path prefix (app.isolate_adult_game_from_indexing).
    return not slug.startswith("action-verite")


def approved_game_details(games):
    # The register_platform_routes closure uses this same registry plus
    # GAME_CONTENT. Missing editorial content is not a public detail page.
    # Do not use .keys(): PlatformGames overrides it for the daily challenge.
    return sorted(slug for slug, meta in games.items()
                  if slug in GAME_CONTENT and game_detail_indexable(slug))


def canonical_urls(games):
    # Always canonical production host, never a request Host/X-Forwarded-Host.
    paths = [url_for(endpoint) for endpoint in PUBLIC_PAGES
             if endpoint in PUBLIC_ENDPOINTS]
    if "platform_guide_detail" in PUBLIC_ENDPOINTS:
        paths.extend(url_for("platform_guide_detail", slug=slug) for slug in sorted(GUIDES))
    if "platform_game_detail" in PUBLIC_ENDPOINTS:
        paths.extend(url_for("platform_game_detail", game=slug) for slug in approved_game_details(games))
    return [ORIGIN + path for path in dict.fromkeys(paths)]


def register_sitemap_route(app, games, current_pseudo):
    @app.get("/sitemap.xml")
    def sitemap_xml():
        # No DB reads or speculative lastmod timestamps. XML escaping is
        # handled by ElementTree; only public canonical pages are listed.
        root = ET.Element("urlset", xmlns=NAMESPACE)
        for url in canonical_urls(games):
            ET.SubElement(ET.SubElement(root, "url"), "loc").text = url
        return Response(ET.tostring(root, encoding="utf-8", xml_declaration=True),
                        content_type="application/xml; charset=utf-8")

    @app.get("/plan-du-site")
    def site_map_page():
        return render_template(
            "site_map.html",
            games={slug: games[slug] for slug in approved_game_details(games)},
            pseudo=current_pseudo(),
        )
