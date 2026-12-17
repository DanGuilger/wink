"""Whether Wink learns: readers who like one thing answer on one day, and see the next.

Each made-up reader says yes to what they like on the first page of the first golden day and
no to the rest of it. Then the second day is put in order for them.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import timedelta

from evaluation.choice import WORLD, GoldenDay, score, with_texts
from wink.news import day
from wink.news.day import FIRST_PAGE
from wink.news.kinds import Sorted, sort
from wink.news.model import Model
from wink.news.newsroom import SORTED, ordinary_words, technology
from wink.news.taste import Lesson, Taste, traits_of
from wink.news.topics import Topic

READERS = {
    "security": ("security",),
    "chips and computers": ("computers",),
    "artificial intelligence": ("ai",),
    "phones and watches": ("phones", "wearables"),
}


@dataclass(frozen=True)
class Learned:
    reader: str
    before: int  # topics they like on the first page of the next day
    after: int
    there: int  # that there were to choose from
    covered: float  # of what mattered to everyone that is still there


@dataclass(frozen=True)
class Morning:
    """A golden day, sorted."""

    golden: GoldenDay
    topics: list[Topic]
    sortings: dict[str, Sorted]
    traits: dict[str, tuple[str, ...]]


async def learn(
    days: Sequence[GoldenDay], texts: dict[str, tuple[str, str]], model: Model
) -> list[Learned]:
    first, second = [await _morning(golden, texts, model) for golden in days[:2]]
    return [_follow(name, likes, first, second) for name, likes in READERS.items()]


async def _morning(
    golden: GoldenDay, texts: dict[str, tuple[str, str]], model: Model
) -> Morning:
    here = {site.id: site for site in technology()}
    stories = with_texts(golden, texts)
    topics = day.gather(stories, here, golden.now)
    told_most = day.biggest(topics, here, WORLD, golden.now)[:SORTED]
    found = zip(told_most, await sort(model, told_most), strict=True)
    sortings = {day.topic_id(topic): one for topic, one in found if one}
    ordinary = ordinary_words(stories)
    traits = {
        day.topic_id(t): traits_of(t, sortings.get(day.topic_id(t)), ordinary) for t in topics
    }
    return Morning(golden, topics, sortings, traits)


def _follow(name: str, likes: tuple[str, ...], first: Morning, second: Morning) -> Learned:
    now = second.golden.now
    said = now - timedelta(days=1)
    lessons = [
        Lesson(first.sortings[id_].subject in likes, said, first.traits[id_])
        for id_ in map(day.topic_id, _order(first, Taste())[:FIRST_PAGE])
        if id_ in first.sortings
    ]
    before, after = (_order(second, taste) for taste in (Taste(), Taste(lessons, now=now)))

    def liked(topics: Sequence[Topic]) -> int:
        kinds = [second.sortings.get(day.topic_id(topic)) for topic in topics]
        return sum(kind is not None and kind.subject in likes for kind in kinds)

    return Learned(
        reader=name,
        before=liked(before[:FIRST_PAGE]),
        after=liked(after[:FIRST_PAGE]),
        there=liked(before),
        covered=score(second.golden, after[:FIRST_PAGE]).covered,
    )


def _order(morning: Morning, taste: Taste) -> list[Topic]:
    return day.biggest(
        morning.topics,
        {site.id: site for site in technology()},
        WORLD,
        morning.golden.now,
        morning.sortings,
        lambda topic: taste.factor(morning.traits[day.topic_id(topic)]),
    )
