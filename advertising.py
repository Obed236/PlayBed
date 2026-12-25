"""Public-only AdSense display placements, activated after the account is ready."""
import os
import re

PUBLISHER = "ca-pub-8115913863262508"
SLOTS = {
    "home": "PLAYBED_ADSENSE_HOME_SLOT",
    "games_catalog": "PLAYBED_ADSENSE_CATALOG_SLOT",
}


def advertising_context(endpoint, args, config):
    """No ad code by default, on unknown endpoints or filtered/partial pages."""
    slots = {
        endpoint: str(config.get(name) or "").strip()
        for endpoint, name in SLOTS.items()
    }
    slots = {key: value for key, value in slots.items() if re.fullmatch(r"[0-9]{10}", value)}
    ready = config.get("PLAYBED_ADSENSE_ENABLED") is True
    landing = next(iter(slots), None) if ready else None
    # No ads on search, pseudo entry, errors, or archive variants.
    slot = slots.get(endpoint) if ready and not args else None
    return {"ads_publisher": PUBLISHER, "ads_slot": slot, "ads_privacy_endpoint": landing}


def register_advertising(app):
    app.config.setdefault("PLAYBED_ADSENSE_ENABLED", os.getenv("PLAYBED_ADSENSE_ENABLED") == "1")
    for name in SLOTS.values():
        app.config.setdefault(name, os.getenv(name, ""))

    @app.context_processor
    def ads_context():
        from flask import request
        return advertising_context(request.endpoint, request.args, app.config)
