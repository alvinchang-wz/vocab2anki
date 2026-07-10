"""Download, cache, and query the CC-CEDICT dictionary (used for offline definitions)."""

from __future__ import annotations

import gzip
import re
import sys
from pathlib import Path

import requests

CEDICT_URL = "https://www.mdbg.net/chinese/export/cedict/cedict_1_0_ts_utf-8_mdbg.txt.gz"
CACHE = Path.home() / ".cache" / "vocab2anki" / "cedict_ts.u8"

_LINE = re.compile(r"^(\S+) (\S+) \[([^\]]+)\] /(.+)/$")
_SKIP_DEF = re.compile(r"^(variant of|old variant of|surname |used in |see [\u4e00-\u9fff])", re.IGNORECASE)

_TONE_MARKS = {
    "a": "āáǎà",
    "e": "ēéěè",
    "i": "īíǐì",
    "o": "ōóǒò",
    "u": "ūúǔù",
    "ü": "ǖǘǚǜ",
}


def pinyin_marks(numbered):
    """Convert CC-CEDICT numbered pinyin ("lei3 ji1") to tone marks ("lěi jī")."""
    return " ".join(_syllable(s) for s in numbered.split())


def _syllable(syl):
    syl = syl.replace("u:", "ü").replace("U:", "Ü")
    if not syl or not syl[-1].isdigit():
        return syl
    tone = int(syl[-1])
    body = syl[:-1]
    if tone in (0, 5):
        return body
    lower = body.lower()
    # Standard placement: a/e take the mark, then the o of ou, otherwise the last vowel.
    if "a" in lower:
        idx = lower.index("a")
    elif "e" in lower:
        idx = lower.index("e")
    elif "ou" in lower:
        idx = lower.index("o")
    else:
        idx = -1
        for i in range(len(lower) - 1, -1, -1):
            if lower[i] in "aeiouü":
                idx = i
                break
        if idx == -1:
            return body
    char = body[idx]
    marked = _TONE_MARKS[char.lower()][tone - 1]
    if char.isupper():
        marked = marked.upper()
    return body[:idx] + marked + body[idx + 1 :]


class Cedict:
    def __init__(self):
        self._by_trad = {}
        self._by_simp = {}
        self._loaded = False

    def _ensure_file(self):
        if CACHE.exists():
            return
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        print("Downloading the CC-CEDICT dictionary (one-time, ~4 MB)...", file=sys.stderr)
        resp = requests.get(CEDICT_URL, timeout=120)
        resp.raise_for_status()
        CACHE.write_bytes(gzip.decompress(resp.content))

    def _load(self):
        if self._loaded:
            return
        self._ensure_file()
        for raw in CACHE.read_text("utf-8").splitlines():
            if raw.startswith("#"):
                continue
            match = _LINE.match(raw)
            if not match:
                continue
            entry = (match.group(1), match.group(2), match.group(3), match.group(4).split("/"))
            self._by_trad.setdefault(entry[0], []).append(entry)
            self._by_simp.setdefault(entry[1], []).append(entry)
        self._loaded = True

    def lookup(self, word):
        """Return (traditional, simplified, pinyin_with_marks, definition) or None."""
        if not word:
            return None
        self._load()
        entries = self._by_trad.get(word) or self._by_simp.get(word)
        if not entries:
            return None
        trad, simp, numbered, _ = entries[0]
        senses = []
        for _, _, _, defs in entries:
            for d in defs:
                if _SKIP_DEF.match(d) or d.startswith("CL:"):
                    continue
                if d not in senses:
                    senses.append(d)
        if not senses:
            senses = [d for entry in entries for d in entry[3]]
        return trad, simp, pinyin_marks(numbered), "; ".join(senses[:3])
