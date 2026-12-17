"""What the reader likes, learned from their answers. It never leaves this computer.

Every answer teaches something about the traits of a topic: what it is about, its kind of
news and the names in it. The weights are few and simple, so Wink can always say why it
brought something, and the reader can correct it.
"""

import math
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime, timedelta
from typing import NamedTuple

from wink.news.kinds import Sorted
from wink.news.topics import WORD, Topic, is_shouting, plain

SUBJECT, KIND, NAME = "subject", "kind", "name"
COUNTS = {SUBJECT: 1.0, KIND: 0.6, NAME: 0.8}  # how much each sort of trait says
DOUBT = 2.0  # answers it takes to believe one half
FADES = timedelta(days=90)  # for an answer to count half: people change
CORRECTED = 0.8  # as sure as eight answers, but the reader said it
STRONGEST = 1.5
STEP = 2.5  # times more, or less, for each unit of taste
CLEAR = 0.25  # taste for a trait worth telling the reader about
NAMES = 3  # of each topic
SHARED = 0.4  # of the titles that have a name, for the topic to be about it
SURE_OF_A_NAME = 2  # answers: with one, any word of a title would look like a liking
SHORT_NAMES = frozenset("amd bmw byd ea hp ibm lg xai".split())
# Capitals that say nothing about what a person likes.
PARTS_OF_NAMES = frozenset(
    """april august black december february friday january july june mini monday march november
    october plus prime september street sunday thursday tuesday ultra vision watch wednesday
    york""".split()
)


class Lesson(NamedTuple):
    """An answer, and what the topic was like."""

    interested: bool
    said: datetime
    traits: tuple[str, ...]


class Taste:
    def __init__(
        self,
        lessons: Iterable[Lesson] = (),
        corrections: Mapping[str, int] | None = None,
        now: datetime | None = None,
    ) -> None:
        self.corrections = dict(corrections or {})
        self.answers: defaultdict[str, Counter[bool]] = defaultdict(Counter)
        weights: defaultdict[str, list[float]] = defaultdict(lambda: [0.0, 0.0])
        for lesson in lessons:
            age = (now - lesson.said) / FADES if now else 0.0
            for trait in lesson.traits:
                self.answers[trait][lesson.interested] += 1
                weights[trait][lesson.interested] += 0.5 ** max(0.0, age)
        self._learned = {
            trait: (liked - not_liked) / (liked + not_liked + DOUBT)
            for trait, (not_liked, liked) in weights.items()
        }

    def of(self, trait: str) -> float:
        """From -1, never again, to 1. What the reader corrected wins over what was learned."""
        if trait in self.corrections:
            return CORRECTED * self.corrections[trait]
        if sort_of(trait) == NAME and self.answers[trait].total() < SURE_OF_A_NAME:
            return 0.0
        return self._learned.get(trait, 0.0)

    def factor(self, traits: Sequence[str]) -> float:
        """How many times more a topic like this matters to the reader."""
        total = sum(self._parts(traits).values())
        return STEP ** max(-STRONGEST, min(STRONGEST, total))

    def reasons(self, traits: Sequence[str], most: int = 2) -> list[str]:
        """The traits the reader likes, the ones that weigh the most first."""
        parts = self._parts(traits)
        liked = [trait for trait in parts if self.of(trait) >= CLEAR]
        return sorted(liked, key=lambda trait: -parts[trait])[:most]

    def learned(self) -> list[str]:
        """The traits there is something to say about, the clearest first."""
        known = [t for t in {*self.answers, *self.corrections} if abs(self.of(t)) >= CLEAR]
        known += [trait for trait in self.corrections if trait not in known]
        return sorted(known, key=lambda trait: (-abs(self.of(trait)), trait))

    def _parts(self, traits: Sequence[str]) -> dict[str, float]:
        parts = {trait: COUNTS[sort_of(trait)] * self.of(trait) for trait in traits}
        # A topic with three names does not count three times.
        names = [trait for trait in parts if sort_of(trait) == NAME]
        if names:
            strongest = max(names, key=lambda trait: abs(parts[trait]))
            for trait in names:
                if trait != strongest:
                    del parts[trait]
        return parts


def sort_of(trait: str) -> str:
    return trait.partition(":")[0]


def traits_of(topic: Topic, what: Sorted | None, ordinary: frozenset[str]) -> tuple[str, ...]:
    """`ordinary` are today's words that are nobody's name."""
    sorted_: list[str] = []
    if what:
        sorted_.append(f"{SUBJECT}:{what.subject}")
        if what.kind != "mixed":  # it says how the topic came out, and not what it is
            sorted_.append(f"{KIND}:{what.kind}")
    return (*sorted_, *(f"{NAME}:{name}" for name in names_in(topic, ordinary)))


def names_in(topic: Topic, ordinary: frozenset[str]) -> list[str]:
    """The names most of its titles have, as they are most often written."""
    written: defaultdict[str, Counter[str]] = defaultdict(Counter)
    titles = [s.title for s in topic.stories if s.language != "de"]  # there, every noun
    for title in titles:
        seen = {
            found[0]
            for found in WORD.finditer(title)
            if found[0][0].isupper()
            and len(found[0]) > 1
            and not found[0].isdigit()
            # The first word always has a capital, so alone it proves nothing.
            and (found.start() > 0 or not is_shouting(title))
        }
        for name in seen:
            if not {plain(name), name.lower()} & ordinary and _says_something(name):
                written[plain(name)][name] += 1
    enough = max(2, math.ceil(SHARED * len(titles)))
    common = [(sum(ways.values()), ways) for ways in written.values()]
    shared = sorted((c for c in common if c[0] >= enough), key=lambda c: -c[0])
    return [ways.most_common(1)[0][0] for _, ways in shared[:NAMES]]


def _says_something(name: str) -> bool:
    word = name.lower()
    return word in SHORT_NAMES or (len(word) > 3 and word not in PARTS_OF_NAMES)
