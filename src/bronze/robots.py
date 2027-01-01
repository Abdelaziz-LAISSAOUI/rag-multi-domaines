"""
Respect de robots.txt pour tous les domaines.

Règles suivies (RFC 9309) : une réponse 4xx signifie « pas de restriction »,
une erreur serveur ou réseau signifie « ne rien collecter ». Un fichier est
lu une seule fois par site et par exécution.
"""

import logging
from urllib.parse import urlparse

import requests
from protego import Protego

from src.core.config_loader import CONFIG

# The scraper identifies itself instead of posing as a regular browser, so
# that site owners can recognise it and address it in robots.txt.
USER_AGENT = CONFIG.get(
    "scraper", "user_agent", fallback="Mozilla/5.0 (compatible; RAG-EduBot/1.0)"
)
ROBOTS_TOKEN = CONFIG.get("scraper", "robots_token", fallback="RAG-EduBot")

_ALLOW_ALL = Protego.parse("")
_DENY_ALL = Protego.parse("User-agent: *\nDisallow: /")
_CACHE: dict[str, Protego] = {}


def _rules_for(url: str) -> Protego:
    parsed = urlparse(url)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    if origin not in _CACHE:
        try:
            response = requests.get(
                f"{origin}/robots.txt", headers={"User-Agent": USER_AGENT}, timeout=10
            )
            if response.status_code >= 500:
                _CACHE[origin] = _DENY_ALL
            elif response.status_code >= 400:
                _CACHE[origin] = _ALLOW_ALL
            else:
                _CACHE[origin] = Protego.parse(response.text)
        except requests.RequestException as e:
            logging.warning(f"⚠️ robots.txt unreachable for {origin}, site skipped: {e}")
            _CACHE[origin] = _DENY_ALL
    return _CACHE[origin]


def is_allowed(url: str) -> bool:
    """True if robots.txt lets this scraper fetch the URL."""
    if urlparse(url).scheme not in ("http", "https"):
        return True
    return _rules_for(url).can_fetch(url, ROBOTS_TOKEN)


def crawl_delay(url: str) -> float:
    """Seconds the site asks to wait between two requests (0 if unspecified)."""
    return float(_rules_for(url).crawl_delay(ROBOTS_TOKEN) or 0)
