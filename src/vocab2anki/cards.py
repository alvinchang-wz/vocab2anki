"""Anki note type definition shared by the AnkiConnect and .apkg paths."""

MODEL_NAME = "Chinese Vocab (vocab2anki)"
MODEL_ID = 1720100401  # bumped when the Image field was added (schema change)
DECK_ID = 1720100302
DEFAULT_DECK = "Chinese Vocab"
TAG = "vocab2anki"

FIELDS = [
    "Traditional",
    "Simplified",
    "Pinyin",
    "English",
    "Phrase",
    "Sentence",
    "SentencePinyin",
    "SentenceEnglish",
    "Image",
]

# Hides the small Simplified line when it is identical to the Traditional form.
_HIDE_DUPLICATE_SIMPLIFIED = """
<script>
(function () {
  var t = document.querySelector(".js-trad");
  var s = document.querySelector(".js-simp");
  if (t && s && t.textContent.trim() === s.textContent.trim()) {
    s.style.display = "none";
  }
})();
</script>
"""

_WORD_BLOCK = (
    '<div class="hanzi js-trad">{{Traditional}}</div>\n'
    '{{#Simplified}}<div class="hanzi-alt js-simp">{{Simplified}}</div>{{/Simplified}}\n'
    + _HIDE_DUPLICATE_SIMPLIFIED
)

_DETAILS_BLOCK = """
{{#Image}}<div class="image">{{Image}}</div>{{/Image}}
{{#Phrase}}
<div class="section">
  <div class="label">phrase</div>
  <div class="phrase">{{Phrase}}</div>
</div>
{{/Phrase}}
{{#Sentence}}
<div class="section">
  <div class="label">example</div>
  <div class="sentence">{{Sentence}}</div>
  <div class="sentence-pinyin">{{SentencePinyin}}</div>
  <div class="sentence-english">{{SentenceEnglish}}</div>
</div>
{{/Sentence}}
"""

RECOGNITION_FRONT = _WORD_BLOCK

RECOGNITION_BACK = (
    '{{FrontSide}}\n<hr id="answer">\n'
    '<div class="pinyin">{{Pinyin}}</div>\n'
    '<div class="english">{{English}}</div>\n' + _DETAILS_BLOCK
)

PRODUCTION_FRONT = (
    '<div class="label">say it in chinese</div>\n'
    '<div class="prompt">{{English}}</div>'
)

PRODUCTION_BACK = (
    '{{FrontSide}}\n<hr id="answer">\n'
    + _WORD_BLOCK
    + '\n<div class="pinyin">{{Pinyin}}</div>\n'
    + _DETAILS_BLOCK
)

TEMPLATES = [
    ("Recognition", RECOGNITION_FRONT, RECOGNITION_BACK),
    ("Production", PRODUCTION_FRONT, PRODUCTION_BACK),
]

CSS = """
.card {
  font-family: "PingFang TC", "PingFang SC", "Noto Sans TC", "Microsoft JhengHei", sans-serif;
  font-size: 22px;
  text-align: center;
  padding: 24px 16px;
}
.hanzi { font-size: 62px; line-height: 1.25; }
.hanzi-alt { font-size: 26px; opacity: 0.55; margin-top: 4px; }
.pinyin { font-size: 26px; color: #d4593b; margin: 12px 0 2px; }
.english { font-size: 22px; margin: 6px 0 4px; }
.prompt { font-size: 30px; margin-top: 6px; }
.section { margin-top: 18px; }
.image { margin-top: 16px; }
.image img { max-height: 170px; max-width: 90%; border-radius: 10px; }
.label { font-size: 11px; letter-spacing: 2px; text-transform: uppercase; opacity: 0.5; }
.phrase { font-size: 22px; margin-top: 2px; }
.sentence { font-size: 24px; line-height: 1.5; margin-top: 2px; }
.sentence-pinyin { font-size: 16px; color: #c46a50; margin-top: 2px; }
.sentence-english { font-size: 15px; opacity: 0.65; margin-top: 2px; }
#answer { border: none; border-top: 1px solid rgba(128, 128, 128, 0.4); margin: 18px 0 14px; }
"""
