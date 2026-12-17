"""Finds the same story told twice, which happens when two languages never met.

The stories of a topic are in the languages of their sites, and some only share a word or
two. Once Wink has told them all in English, the repeated ones are easy to see.
"""

import math
from collections import Counter
from collections.abc import Sequence

from wink.news.common_words import COMMON
from wink.news.topics import NAME_WEIGHT, TITLE_WEIGHT, WORD, Vector, closeness, plain, unit

# How alike two texts are when they tell the same (docs/evaluation.md).
PAGES = 0.35
BRIEFS = 0.22  # in the summary each story is short, and little else is shared
ENOUGH_TO_TELL = 6  # pages: with fewer, every word looks rare


def first_told(pages: Sequence[tuple[str, str]], alike: float = PAGES) -> list[int | None]:
    """For each (title, text), the place of the earlier page that already told it."""
    if len(pages) < ENOUGH_TO_TELL:
        return [None] * len(pages)
    words = [_words(title, text) for title, text in pages]
    seen_in = Counter(word for found in words for word in found)
    vectors = [
        unit({w: weight * math.log(1 + len(pages) / seen_in[w]) for w, weight in found.items()})
        for found in words
    ]
    first: list[int | None] = []
    for i, vector in enumerate(vectors):
        told = [j for j in range(i) if first[j] is None]
        best = max(told, key=lambda j: closeness(vector, vectors[j]), default=None)
        repeated = best is not None and closeness(vector, vectors[best]) >= alike
        first.append(best if repeated else None)
    return first


def _words(title: str, text: str) -> Vector:
    words: Vector = {}
    for part, weight in ((title, TITLE_WEIGHT), (text, 1.0)):
        for found in WORD.findall(part):
            word = plain(found)
            if len(word) < 2 or word in COMMON["en"]:
                continue
            name = found[0].isupper() or found[0].isdigit()
            words[word] = max(words.get(word, 0), weight * (NAME_WEIGHT if name else 1))
    return words
