"""Attach a simple, free stock image to each card (Openverse, then Wikimedia Commons).

No AI generation and no API keys: these are CC-licensed photo thumbnails, cached locally
so each word is only ever downloaded once.
"""

from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

import requests

CACHE_DIR = Path.home() / ".cache" / "vocab2anki" / "images"
HEADERS = {"User-Agent": "vocab2anki/0.1 (personal flashcard tool)"}
MAX_BYTES = 2_000_000

_EXT = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "image/gif": ".gif"}


def attach_images(cards):
    """Find and cache an image for each card, storing its path in card['image_file']."""
    todo = [c for c in cards if not c.get("image_file")]
    if not todo:
        return
    print("Looking for images ({} word(s))...".format(len(todo)), file=sys.stderr)
    for card in todo:
        term = image_term(card)
        if not term:
            continue
        cached = _cached_file(card["traditional"])
        if cached:
            card["image_file"] = cached
            continue
        result = _fetch(term)
        if not result:
            continue
        data, ext = result
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        path = CACHE_DIR / (_stem(card["traditional"]) + ext)
        path.write_bytes(data)
        card["image_file"] = path


def image_term(card):
    """A concrete English search phrase: Gemini's image_query, or the definition's head."""
    if card.get("image_query"):
        return card["image_query"]
    english = card.get("english", "")
    head = re.sub(r"\([^)]*\)", "", english).split(";")[0].strip()
    head = re.sub(r"^to\s+", "", head)
    return head or None


def _stem(traditional):
    digest = hashlib.md5(traditional.encode("utf-8")).hexdigest()[:10]
    return "vocab2anki-" + digest


def _cached_file(traditional):
    stem = _stem(traditional)
    for ext in _EXT.values():
        path = CACHE_DIR / (stem + ext)
        if path.exists():
            return path
    return None


def _fetch(term):
    for url in _openverse_candidates(term) + _commons_candidates(term):
        image = _download(url)
        if image:
            return image
    return None


def _openverse_candidates(term):
    try:
        resp = requests.get(
            "https://api.openverse.org/v1/images/",
            params={"q": term, "page_size": 4, "mature": "false"},
            headers=HEADERS,
            timeout=10,
        )
        resp.raise_for_status()
        results = resp.json().get("results", [])
        return [r.get("thumbnail") or r.get("url") for r in results if r.get("thumbnail") or r.get("url")]
    except Exception:
        return []


def _commons_candidates(term):
    try:
        resp = requests.get(
            "https://commons.wikimedia.org/w/api.php",
            params={
                "action": "query",
                "generator": "search",
                "gsrsearch": "filetype:bitmap " + term,
                "gsrlimit": 4,
                "gsrnamespace": 6,
                "prop": "imageinfo",
                "iiprop": "url",
                "iiurlwidth": 480,
                "format": "json",
            },
            headers=HEADERS,
            timeout=10,
        )
        resp.raise_for_status()
        pages = resp.json().get("query", {}).get("pages", {})
        ordered = sorted(pages.values(), key=lambda p: p.get("index", 99))
        return [
            p["imageinfo"][0]["thumburl"]
            for p in ordered
            if p.get("imageinfo") and p["imageinfo"][0].get("thumburl")
        ]
    except Exception:
        return []


def _download(url):
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        ctype = resp.headers.get("Content-Type", "").split(";")[0].strip().lower()
        if ctype not in _EXT or len(resp.content) > MAX_BYTES or not resp.content:
            return None
        return resp.content, _EXT[ctype]
    except Exception:
        return None
