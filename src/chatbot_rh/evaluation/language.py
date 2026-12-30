"""Tells French from English, to check that an answer uses the language of its question."""

import re

_COMMON_WORDS = {
    "fr": frozenset(
        [
            "le",
            "la",
            "les",
            "l",
            "d",
            "de",
            "des",
            "du",
            "un",
            "une",
            "est",
            "et",
            "que",
            "quel",
            "quelle",
            "je",
            "j",
            "en",
            "à",
            "au",
            "aux",
            "pour",
            "vous",
            "il",
            "ne",
            "pas",
            "sont",
            "dans",
            "par",
            "sur",
            "qu",
            "ce",
            "cette",
            "nous",
        ]
    ),
    "en": frozenset(
        [
            "the",
            "of",
            "to",
            "is",
            "are",
            "be",
            "for",
            "and",
            "at",
            "in",
            "how",
            "what",
            "my",
            "can",
            "do",
            "does",
            "must",
            "when",
            "you",
            "not",
            "with",
            "this",
            "have",
            "has",
            "within",
            "your",
            "from",
            "an",
        ]
    ),
}
_WORD = re.compile(r"[^\W\d_]+")


def detect_language(text: str) -> str:
    words = _WORD.findall(text.lower())
    return max(_COMMON_WORDS, key=lambda code: sum(word in _COMMON_WORDS[code] for word in words))
