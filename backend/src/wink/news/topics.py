"""Puts together the stories that tell the same thing.

Two stories match when they share the rare words of the day. Names and numbers count
the most, because they survive translation: "Google", "Skydive" and "8.5" read the
same in English, in Portuguese and in the middle of a Japanese title.
"""

import math
import re
import unicodedata
from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime

from wink.news.common_words import COMMON, WITHOUT_SPACES
from wink.news.known_names import in_english
from wink.news.story import Story

ALIKE = 0.24  # how alike a story and a topic must be to belong together
ALIKE_TOPICS = 0.26  # and how alike two topics must be to become one
TOO_BIG = 16  # stories. More than that is often several things about one company
ALIKE_INSIDE = 0.14  # enough inside such a topic, where the name they share says nothing
STRAY = 0.20  # a story less alike than this was dragged in by chance
NAME_WEIGHT = 2.2
TITLE_WEIGHT = 2.0
PAIR_WEIGHT = 0.5  # of two characters, where words are written without spaces
# Chinese, Japanese and Korean. They put names like "Google" right next to their own letters.
HAN = "\u3005\u3400-\u4dbf\u4e00-\u9fff"
KATAKANA = "\u30a1-\u30fa\u30fc"
HANGUL = "\uac00-\ud7a3"
HIRAGANA = "\u3041-\u309f"  # mostly grammar, so it only separates
WORD = re.compile(
    rf"[{HAN}]+|[{KATAKANA}]+|[{HANGUL}]+"
    rf"|[^\W_{HAN}{KATAKANA}{HANGUL}{HIRAGANA}]+(?:[.,]\d+)*"
)
UNSPACED = re.compile(rf"[{HAN}{HANGUL}]{{3,}}")


@dataclass(frozen=True)
class Topic:
    """Something that happened, with every story that tells it, best first."""

    stories: tuple[Story, ...]

    @property
    def sources(self) -> int:
        return len({story.source for story in self.stories})

    @property
    def latest(self) -> datetime:
        return max(story.published for story in self.stories)


Vector = dict[str, float]


def group(stories: Sequence[Story]) -> list[Topic]:
    """Every story in exactly one topic."""
    topics: list[Topic] = []
    for topic in _gather(stories, ALIKE, ALIKE_TOPICS):
        if len(topic.stories) < TOO_BIG:
            topics.append(topic)
        else:
            topics += _gather(topic.stories, ALIKE_INSIDE, ALIKE_INSIDE)
    return topics


def _gather(stories: Sequence[Story], alike: float, alike_topics: float) -> list[Topic]:
    words = [_words(story) for story in stories]
    seen_in = Counter(word for found in words for word in found)
    total = len(stories)
    vectors = [
        _unit(
            {
                word: weight * math.log(1 + total / seen_in[word])
                for word, weight in found.items()
            }
        )
        for found in words
    ]

    order = sorted(range(total), key=lambda i: stories[i].published)
    members: list[list[int]] = []
    centers: list[Vector] = []
    topics_with: defaultdict[str, set[int]] = defaultdict(set)
    for i in order:
        close = {topic for word in _rarest(vectors[i]) for topic in topics_with[word]}
        best, likeness = -1, alike
        for topic in close:
            found = _likeness(vectors[i], centers[topic])
            if found >= likeness:
                best, likeness = topic, found
        if best < 0:
            best = len(members)
            members.append([])
            centers.append({})
        members[best].append(i)
        centers[best] = _unit(_sum(vectors[j] for j in members[best]))
        for word in _rarest(vectors[i]):
            topics_with[word].add(best)
    members = _join(members, centers, vectors, alike_topics)
    members = [part for group_ in members for part in _free_strays(group_, vectors)]
    centers = [_unit(_sum(vectors[j] for j in group_)) for group_ in members]
    return [
        _topic([stories[i] for i in group_], [vectors[i] for i in group_], center)
        for group_, center in zip(members, centers, strict=True)
    ]


def _join(
    members: list[list[int]], centers: list[Vector], vectors: list[Vector], alike: float
) -> list[list[int]]:
    """Bring together topics that grew apart, often one in each language."""
    topics = {i: list(group_) for i, group_ in enumerate(members)}
    center = dict(enumerate(centers))
    topics_with: defaultdict[str, set[int]] = defaultdict(set)
    for i in sorted(topics, key=lambda i: -len(topics[i])):
        near = {j for word in _rarest(center[i]) for j in topics_with[word]}
        best = max(near, key=lambda j: _likeness(center[i], center[j]), default=None)
        if best is not None and _likeness(center[i], center[best]) >= alike:
            topics[best] += topics.pop(i)
            center[best] = _unit(_sum(vectors[j] for j in topics[best]))
            i = best
        for word in _rarest(center[i]):
            topics_with[word].add(i)
    return list(topics.values())


def _free_strays(members: list[int], vectors: list[Vector]) -> list[list[int]]:
    if len(members) < 3:
        return [members]
    center = _unit(_sum(vectors[j] for j in members))
    kept = [j for j in members if _likeness(vectors[j], center) >= STRAY]
    return [kept] * bool(kept) + [[j] for j in members if j not in kept]


def _topic(stories: list[Story], vectors: list[Vector], center: Vector) -> Topic:
    """The most typical story comes first: it says what the others agree on."""
    typical = sorted(
        zip(stories, vectors, strict=True),
        key=lambda pair: -_likeness(pair[1], center),
    )
    return Topic(tuple(story for story, _ in typical))


def _words(story: Story) -> Vector:
    words: Vector = {}
    common = COMMON.get(story.language, frozenset[str]())
    for text, weight in (
        (in_english(story.title), TITLE_WEIGHT),
        (in_english(story.summary[:300]), 1.0),
    ):
        shouting = story.language not in WITHOUT_SPACES and _is_shouting(text)
        for match in WORD.finditer(text):
            found = match.group()
            if UNSPACED.match(found):  # no telling where a word ends: every pair counts
                for i in range(len(found) - 1):
                    words.setdefault(found[i : i + 2], weight * PAIR_WEIGHT)
                continue
            word = _plain(found)
            if len(word) < 2 or word in common:
                continue
            name = any(c.isdigit() for c in found) or (
                found[0].isupper() and (not shouting or not found.istitle())
            )
            value = weight * (NAME_WEIGHT if name and match.start() > 0 else 1.0)
            words[word] = max(words.get(word, 0), value)
    return words


def _is_shouting(text: str) -> bool:
    """A Headline Like This One, where a capital does not mean a name."""
    words = text.split()
    return text.isupper() or sum(word[0].isupper() for word in words) > 0.6 * len(words)


def _plain(word: str) -> str:
    """Without accents, capitals or plural."""
    letters = unicodedata.normalize("NFKD", word.lower())
    plain = "".join(c for c in letters if not unicodedata.combining(c))
    return plain[:-1] if len(plain) > 4 and plain.endswith("s") else plain


def _rarest(vector: Vector, count: int = 8) -> list[str]:
    return sorted(vector, key=lambda word: -vector[word])[:count]


def _unit(vector: Vector) -> Vector:
    length = math.sqrt(sum(value * value for value in vector.values())) or 1.0
    return {word: value / length for word, value in vector.items()}


def _sum(vectors: Iterable[Vector]) -> Vector:
    total: defaultdict[str, float] = defaultdict(float)
    for vector in vectors:
        for word, value in vector.items():
            total[word] += value
    return dict(total)


def _likeness(a: Vector, b: Vector) -> float:
    if len(a) > len(b):
        a, b = b, a
    return sum(value * b[word] for word, value in a.items() if word in b)
