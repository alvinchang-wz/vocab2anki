# vocab2anki

Turn Chinese words you flag in AI chats (Gemini, or anywhere) into rich Anki flashcards
with one command. Every card gets: Traditional, Simplified, pinyin, an English definition,
a common phrase, and a complete example sentence with its own pinyin and translation.

## The workflow

```
Gemini chat ──"export my cards"──> JSON block ──copy──> vocab2anki ──> cards in Anki
```

1. Chat with Gemini. Flag unknown words with `*v: 詞` or by asking what they mean.
2. Say **"export my cards"** — Gemini replies with a JSON code block
   (set this up once by pasting `gemini-instructions.md` into Gemini's Saved info or a Gem).
3. Copy the block and run:

```bash
vocab2anki          # reads your clipboard
```

If Anki is open (with the AnkiConnect add-on), the cards appear instantly in the
**Chinese Vocab** deck. If not, a `.apkg` file is generated and opened in Anki for a
one-click import. Duplicates are skipped automatically, so re-exporting the same chat is safe.

You can also paste bare words — `vocab2anki` fills in Traditional/Simplified, pinyin, and
dictionary definitions offline (via CC-CEDICT, downloaded once):

```bash
echo "累積, 道地, 夥伴" | vocab2anki -
```

## Setup

```bash
./install.sh
```

Then, for instant syncing (recommended, one-time):

1. Open Anki > Tools > Add-ons > Get Add-ons...
2. Enter the code `2055492159` (AnkiConnect) and restart Anki.

Without AnkiConnect everything still works through the `.apkg` import dialog.

## Usage

```bash
vocab2anki                        # read clipboard (default)
vocab2anki export.json            # read a file
echo "詞彙" | vocab2anki -        # read stdin
vocab2anki --dry-run              # preview cards without adding them
vocab2anki --deck "My Deck"       # use a different deck
vocab2anki --apkg                 # force .apkg output
```

Try it now with the included sample (words from a real Gemini chat):

```bash
vocab2anki sample/starter-words.json
```

## Card design

One note type, `Chinese Vocab (vocab2anki)`, with two cards per word:

- **Recognition**: Traditional on the front (Simplified shown underneath when it differs) →
  pinyin, meaning, phrase, and example sentence on the back.
- **Production**: English on the front → recall and say the Chinese.

If a card arrives without sentence pinyin, it is generated automatically. Suspend the
Production cards in Anki if you only want recognition practice.

### Images

Each card gets a simple stock photo on the answer side — no AI generation. Images are
CC-licensed thumbnails from Openverse (with Wikimedia Commons as fallback), picked using
Gemini's `image_query` field when present (a concrete scene like "stack of coins growing"
for 累積), otherwise the English definition. Downloads are cached in
`~/.cache/vocab2anki/images/` so each word is fetched at most once. Words with no decent
match simply get no image. Use `--no-images` to skip the lookup entirely.

## Optional: AI enrichment for bare words

Bare word lists get phrases/sentences only if you set a Gemini API key
(free tier works, from [Google AI Studio](https://aistudio.google.com/apikey)):

```bash
export GEMINI_API_KEY="..."       # add to ~/.zshrc
export GEMINI_MODEL="gemini-2.5-flash"   # optional override
```

Without a key, bare words still get scripts, pinyin, and dictionary definitions — the
Gemini chat export path is unaffected either way.
