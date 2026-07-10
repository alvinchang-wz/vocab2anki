"""Turn whatever the user pastes (Gemini JSON export or a bare word list) into card dicts."""

from __future__ import annotations

import json
import re

CJK_RUN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]+")
FENCE = re.compile(r"```[a-zA-Z0-9_-]*\s*\n(.*?)```", re.DOTALL)
MARKER = re.compile(r"^\s*[-*•]?\s*(?:vocab|v)\s*[::]\s*", re.IGNORECASE)

KEY_ALIASES = {
    "traditional": "traditional",
    "trad": "traditional",
    "繁體": "traditional",
    "繁体": "traditional",
    "simplified": "simplified",
    "simp": "simplified",
    "簡體": "simplified",
    "简体": "simplified",
    "pinyin": "pinyin",
    "english": "english",
    "definition": "english",
    "meaning": "english",
    "def": "english",
    "phrase": "phrase",
    "collocation": "phrase",
    "sentence": "sentence",
    "example": "sentence",
    "example_sentence": "sentence",
    "sentence_pinyin": "sentence_pinyin",
    "sentencepinyin": "sentence_pinyin",
    "example_pinyin": "sentence_pinyin",
    "sentence_english": "sentence_english",
    "sentenceenglish": "sentence_english",
    "sentence_translation": "sentence_english",
    "example_english": "sentence_english",
    "translation": "sentence_english",
    "image_query": "image_query",
    "imagequery": "image_query",
    "image": "image_query",
    "word": "word",
    "target_word": "word",
}


def parse_input(text):
    """Return a list of card dicts with normalized keys.

    Tries, in order: JSON inside markdown fences, the whole text as JSON,
    then a plain word list (one word per line or comma-separated).
    """
    text = text.strip()
    if not text:
        return []
    for candidate in _json_candidates(text):
        cards = _from_json(candidate)
        if cards:
            return cards
    return _from_word_list(text)


def _json_candidates(text):
    for match in FENCE.finditer(text):
        yield match.group(1)
    yield text


def _from_json(blob):
    try:
        data = json.loads(blob)
    except ValueError:
        return None
    if isinstance(data, dict):
        data = data.get("cards", [data])
    if not isinstance(data, list):
        return None
    cards = []
    for item in data:
        if isinstance(item, str):
            item = {"word": item}
        if not isinstance(item, dict):
            continue
        card = _normalize(item)
        if card.get("traditional") or card.get("simplified") or card.get("word"):
            cards.append(card)
    return cards or None


def _normalize(item):
    card = {}
    for key, value in item.items():
        if isinstance(value, dict):  # tolerate one level of nesting, e.g. {"fields": {...}}
            card.update(_normalize(value))
            continue
        norm = KEY_ALIASES.get(str(key).strip().lower().replace(" ", "_"))
        if norm and isinstance(value, str):
            card[norm] = value.strip()
    return card


def _from_word_list(text):
    words = []
    seen = set()
    for line in text.splitlines():
        line = MARKER.sub("", line)
        for token in re.split(r"[，,、;；/|]", line):
            match = CJK_RUN.search(token)
            if match and match.group(0) not in seen:
                seen.add(match.group(0))
                words.append({"word": match.group(0)})
    return words
