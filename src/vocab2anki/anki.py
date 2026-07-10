"""Deliver cards to Anki: live via AnkiConnect, or as a .apkg file as fallback."""

from __future__ import annotations

import base64
import sys
import time
from pathlib import Path

import genanki
import requests

from . import cards as spec

ANKICONNECT_URL = "http://127.0.0.1:8765"


def _field_values(card):
    image_html = ""
    if card.get("image_file"):
        image_html = '<img src="{}">'.format(Path(card["image_file"]).name)
    return {
        "Traditional": card["traditional"],
        "Simplified": card["simplified"],
        "Pinyin": card["pinyin"],
        "English": card["english"],
        "Phrase": card["phrase"],
        "Sentence": card["sentence"],
        "SentencePinyin": card["sentence_pinyin"],
        "SentenceEnglish": card["sentence_english"],
        "Image": image_html,
    }


class AnkiConnect:
    def _request(self, action, **params):
        resp = requests.post(
            ANKICONNECT_URL,
            json={"action": action, "version": 6, "params": params},
            timeout=10,
        )
        resp.raise_for_status()
        payload = resp.json()
        if payload.get("error"):
            raise RuntimeError(payload["error"])
        return payload.get("result")

    def is_available(self):
        try:
            requests.post(ANKICONNECT_URL, json={"action": "version", "version": 6}, timeout=1.5)
            return True
        except requests.RequestException:
            return False

    def ensure_setup(self, deck):
        if spec.MODEL_NAME not in self._request("modelNames"):
            self._request(
                "createModel",
                modelName=spec.MODEL_NAME,
                inOrderFields=spec.FIELDS,
                css=spec.CSS,
                isCloze=False,
                cardTemplates=[
                    {"Name": name, "Front": front, "Back": back}
                    for name, front, back in spec.TEMPLATES
                ],
            )
        else:
            self._migrate_model()
        self._request("createDeck", deck=deck)

    def _migrate_model(self):
        """Add fields introduced after the user's note type was first created."""
        try:
            existing = self._request("modelFieldNames", modelName=spec.MODEL_NAME)
            changed = False
            for index, field in enumerate(spec.FIELDS):
                if field not in existing:
                    self._request(
                        "modelFieldAdd", modelName=spec.MODEL_NAME, fieldName=field, index=index
                    )
                    changed = True
            if changed:
                self._request(
                    "updateModelTemplates",
                    model={
                        "name": spec.MODEL_NAME,
                        "templates": {
                            name: {"Front": front, "Back": back}
                            for name, front, back in spec.TEMPLATES
                        },
                    },
                )
                self._request("updateModelStyling", model={"name": spec.MODEL_NAME, "css": spec.CSS})
        except RuntimeError as exc:
            print("Warning: could not update the note type ({}).".format(exc), file=sys.stderr)

    def _store_media(self, cards):
        available = set(self._request("modelFieldNames", modelName=spec.MODEL_NAME))
        for card in cards:
            if not card.get("image_file") or "Image" not in available:
                card.pop("image_file", None)
                continue
            path = Path(card["image_file"])
            self._request(
                "storeMediaFile",
                filename=path.name,
                data=base64.b64encode(path.read_bytes()).decode("ascii"),
            )

    def add_cards(self, cards, deck):
        self._store_media(cards)
        notes = [
            {
                "deckName": deck,
                "modelName": spec.MODEL_NAME,
                "fields": _field_values(card),
                "tags": [spec.TAG],
                "options": {"allowDuplicate": False, "duplicateScope": "deck"},
            }
            for card in cards
        ]
        result = self._request("addNotes", notes=notes)
        added = sum(1 for note_id in result if note_id)
        return added, len(cards) - added


def build_apkg(cards, deck, out_dir):
    model = genanki.Model(
        spec.MODEL_ID,
        spec.MODEL_NAME,
        fields=[{"name": name} for name in spec.FIELDS],
        templates=[
            {"name": name, "qfmt": front, "afmt": back}
            for name, front, back in spec.TEMPLATES
        ],
        css=spec.CSS,
    )
    anki_deck = genanki.Deck(spec.DECK_ID, deck)
    for card in cards:
        values = _field_values(card)
        anki_deck.add_note(
            genanki.Note(
                model=model,
                fields=[values[name] for name in spec.FIELDS],
                guid=genanki.guid_for(card["traditional"], spec.MODEL_NAME),
                tags=[spec.TAG],
            )
        )
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "vocab-{}.apkg".format(time.strftime("%Y%m%d-%H%M%S"))
    package = genanki.Package(anki_deck)
    package.media_files = [str(card["image_file"]) for card in cards if card.get("image_file")]
    package.write_to_file(str(path))
    return path
