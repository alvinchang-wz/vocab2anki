"""Fill in missing card fields: scripts, pinyin, definitions, and (optionally) examples."""

from __future__ import annotations

import json
import os
import re
import sys

import requests
from opencc import OpenCC
from pypinyin import Style, pinyin

from .cedict import Cedict

_s2t = OpenCC("s2t")
_t2s = OpenCC("t2s")

FIELD_KEYS = [
    "traditional",
    "simplified",
    "pinyin",
    "english",
    "phrase",
    "sentence",
    "sentence_pinyin",
    "sentence_english",
]

GEMINI_KEYS = ("english", "phrase", "sentence", "sentence_english")


def word_pinyin(text):
    return " ".join(item[0] for item in pinyin(text, style=Style.TONE))


def sentence_pinyin(text):
    parts = [item[0] for item in pinyin(text, style=Style.TONE, errors="default")]
    joined = " ".join(p.strip() for p in parts if p.strip())
    joined = re.sub(r"\s+([，。！？、；：）」』,.!?;:%)])", r"\1", joined)
    joined = re.sub(r"([（「『(])\s+", r"\1", joined)
    return joined


def enrich(cards):
    """Complete every card in place. Returns the list for convenience."""
    dictionary = Cedict()
    for card in cards:
        for key in FIELD_KEYS:
            card.setdefault(key, "")
        _resolve_scripts(card, dictionary)
        if not card["pinyin"]:
            card["pinyin"] = word_pinyin(card["traditional"])
        if not card["english"]:
            hit = dictionary.lookup(card["traditional"]) or dictionary.lookup(card["simplified"])
            if hit:
                card["english"] = hit[3]
    _maybe_gemini_fill(cards)
    for card in cards:
        if card["sentence"] and not card["sentence_pinyin"]:
            card["sentence_pinyin"] = sentence_pinyin(card["sentence"])
    return [c for c in cards if c["traditional"]]


def _resolve_scripts(card, dictionary):
    word = card.get("word") or card.get("traditional") or card.get("simplified")
    if not card["traditional"] or not card["simplified"]:
        hit = dictionary.lookup(word)
        if hit:
            card["traditional"] = card["traditional"] or hit[0]
            card["simplified"] = card["simplified"] or hit[1]
            card["pinyin"] = card["pinyin"] or hit[2]
    if not card["traditional"]:
        converted = _s2t.convert(word)
        card["traditional"] = converted if converted != word else word
    if not card["simplified"]:
        card["simplified"] = _t2s.convert(card["traditional"])
    card.pop("word", None)


def _maybe_gemini_fill(cards):
    incomplete = [c for c in cards if any(not c[k] for k in GEMINI_KEYS)]
    if not incomplete:
        return
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print(
            "Note: {} card(s) have no phrase/example sentence. Set GEMINI_API_KEY to "
            "auto-generate them, or ask Gemini to 'export my cards' with full fields.".format(
                len(incomplete)
            ),
            file=sys.stderr,
        )
        return
    try:
        generated = _gemini_generate([c["traditional"] for c in incomplete], api_key)
    except Exception as exc:  # network/API problems should never lose the words
        print("Warning: Gemini enrichment failed ({}). Continuing without it.".format(exc), file=sys.stderr)
        return
    for card in incomplete:
        extra = generated.get(card["traditional"], {})
        for key in GEMINI_KEYS + ("pinyin", "sentence_pinyin"):
            if not card[key] and extra.get(key):
                card[key] = str(extra[key]).strip()


_GEMINI_PROMPT = """For each Chinese word in this JSON list, produce a flashcard object.
Words: {words}

Return ONLY a JSON array. Each object must have exactly these keys:
- "traditional": the word in Taiwan-standard Traditional characters
- "pinyin": hanyu pinyin with tone marks for the word
- "english": short, clear definition
- "phrase": a common collocation containing the word, formatted "短語 (pīnyīn) — english gloss". If the word is already a phrase, use "" or a natural collocation around it.
- "sentence": one natural, everyday example sentence in Traditional characters (Taiwan usage)
- "sentence_pinyin": full tone-marked pinyin for that sentence
- "sentence_english": English translation of the sentence"""


def _gemini_generate(words, api_key):
    model = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
    url = "https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent".format(model)
    body = {
        "contents": [{"parts": [{"text": _GEMINI_PROMPT.format(words=json.dumps(words, ensure_ascii=False))}]}],
        "generationConfig": {"responseMimeType": "application/json"},
    }
    resp = requests.post(url, json=body, headers={"x-goog-api-key": api_key}, timeout=90)
    resp.raise_for_status()
    text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
    items = json.loads(text)
    return {item.get("traditional", ""): item for item in items if isinstance(item, dict)}
