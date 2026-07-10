"""Command-line entry point: paste words in, get Anki cards out."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from . import cards as spec
from .anki import AnkiConnect, build_apkg
from .enrich import enrich
from .images import attach_images
from .parse import parse_input


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="vocab2anki",
        description=(
            "Turn Chinese words into Anki flashcards. Copy Gemini's JSON export "
            "(or a plain word list) and run this command; by default it reads your clipboard."
        ),
    )
    parser.add_argument(
        "source",
        nargs="?",
        help="a file path, '-' for stdin, or omit to read the clipboard",
    )
    parser.add_argument("--deck", default=spec.DEFAULT_DECK, help="Anki deck name (default: %(default)s)")
    parser.add_argument("--dry-run", action="store_true", help="show the cards without adding them")
    parser.add_argument("--apkg", action="store_true", help="always write a .apkg file instead of using AnkiConnect")
    parser.add_argument("--no-open", action="store_true", help="do not auto-open a generated .apkg in Anki")
    parser.add_argument("--no-images", action="store_true", help="skip fetching a stock image for each card")
    args = parser.parse_args(argv)

    text = _read_source(args.source)
    parsed = parse_input(text)
    if not parsed:
        print("No Chinese words found in the input.", file=sys.stderr)
        print("Tip: copy Gemini's exported JSON block (or a word list), then run: vocab2anki", file=sys.stderr)
        return 1

    cards = enrich(parsed)
    if not cards:
        print("Nothing usable after enrichment.", file=sys.stderr)
        return 1
    if not args.no_images:
        attach_images(cards)

    if args.dry_run:
        _print_cards(cards)
        print("Dry run: {} card(s) parsed, nothing added.".format(len(cards)))
        return 0

    if not args.apkg:
        client = AnkiConnect()
        if client.is_available():
            client.ensure_setup(args.deck)
            added, skipped = client.add_cards(cards, args.deck)
            message = "Added {} card(s) to Anki deck '{}'.".format(added, args.deck)
            if skipped:
                message += " Skipped {} duplicate(s).".format(skipped)
            print(message)
            return 0
        print("Anki with AnkiConnect is not reachable; writing a .apkg file instead.", file=sys.stderr)

    path = build_apkg(cards, args.deck, _exports_dir())
    print("Wrote {} card(s) to {}".format(len(cards), path))
    if sys.platform == "darwin" and not args.no_open:
        subprocess.run(["open", str(path)], check=False)
        print("Opened it in Anki. Click 'Import' in the dialog to finish.")
    else:
        print("Double-click the file (or use File > Import in Anki) to add the cards.")
    if not args.apkg:
        print(
            "For fully automatic adding, install the AnkiConnect add-on (code 2055492159) "
            "and keep Anki open.",
            file=sys.stderr,
        )
    return 0


def _read_source(source):
    if source in (None, ""):
        if sys.platform != "darwin":
            print("Clipboard mode is only wired up for macOS; pass a file or '-'.", file=sys.stderr)
            sys.exit(1)
        result = subprocess.run(["pbpaste"], capture_output=True, text=True)
        return result.stdout
    if source == "-":
        return sys.stdin.read()
    path = Path(source).expanduser()
    if not path.exists():
        print("File not found: {}".format(path), file=sys.stderr)
        sys.exit(1)
    return path.read_text("utf-8")


def _exports_dir():
    package_root = Path(__file__).resolve().parents[2]
    if (package_root / "pyproject.toml").exists():
        return package_root / "exports"
    return Path.home() / ".cache" / "vocab2anki" / "exports"


def _print_cards(cards):
    for card in cards:
        print("-" * 56)
        print("{}  |  {}  |  {}".format(card["traditional"], card["simplified"], card["pinyin"]))
        if card["english"]:
            print("  meaning:  {}".format(card["english"]))
        if card["phrase"]:
            print("  phrase:   {}".format(card["phrase"]))
        if card["sentence"]:
            print("  sentence: {}".format(card["sentence"]))
        if card["sentence_pinyin"]:
            print("            {}".format(card["sentence_pinyin"]))
        if card["sentence_english"]:
            print("            {}".format(card["sentence_english"]))
        if card.get("image_file"):
            print("  image:    {}".format(card["image_file"]))
    print("-" * 56)


if __name__ == "__main__":
    sys.exit(main())
