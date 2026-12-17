"""How well Wink chooses: does the day have what mattered, once each, without mixing?

A golden day is every story of two days and the events marked in it by reading its titles,
with a weight: 3 for what changes something for many people or is a major legal, security or
industry event, 2 for what is worth knowing, 1 for what can wait and 0 for what does not
belong.
"""

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from wink.news import day
from wink.news.day import FIRST_PAGE
from wink.news.kinds import sort
from wink.news.model import Model
from wink.news.newsroom import SORTED, technology
from wink.news.reader import Reader
from wink.news.story import Story
from wink.news.topics import Topic

DAYS = Path(__file__).parent / "days"
ABOUT = 1 / 3  # of its stories, for a topic to be about an event
LOOK_AT = 20  # topics: as many as Wink tells
WORLD = Reader(("en",))  # nobody's country, so the news of no country comes forward


@dataclass(frozen=True)
class Event:
    id: str
    weight: int
    what: str
    titles: re.Pattern[str]


@dataclass(frozen=True)
class GoldenDay:
    name: str
    now: datetime
    stories: list[Story]
    events: list[Event]


@dataclass(frozen=True)
class Choice:
    """Shares of one, except for `repeated`."""

    covered: float  # of the weight that fits in the summary
    repeated: int  # topics that tell again what an earlier one told
    pure: float  # of the stories of a topic, the ones that are about its event
    missed: list[str]


def golden_days() -> list[GoldenDay]:
    return [_read(path) for path in sorted(DAYS.glob("*.json"))]


def _read(path: Path) -> GoldenDay:
    told = json.loads(path.read_text(encoding="utf-8"))
    stories = [
        Story(
            story["link"],
            story["source"],
            story["language"],
            story["title"],
            "",
            datetime.fromisoformat(story["published"]),
        )
        for story in told["stories"]
    ]
    events = [
        Event(e["id"], e["weight"], e["what"], re.compile(e["titles"], re.I))
        for e in told["events"]
    ]
    return GoldenDay(path.stem, datetime.fromisoformat(told["now"]), stories, events)


async def choose(
    golden: GoldenDay,
    texts: dict[str, tuple[str, str]] | None = None,
    model: Model | None = None,
) -> list[Topic]:
    """The topics Wink would tell that day, the biggest first.

    `texts` are the summary and the body of each story by its link. They belong to the
    sites, so they are not in the repository, and without them Wink only has the titles.
    """
    here = {site.id: site for site in technology()}
    stories = with_texts(golden, texts or {})
    topics = day.biggest(day.gather(stories, here, golden.now), here, WORLD, golden.now)
    if model:
        told_most = topics[:SORTED]
        found = zip(told_most, await sort(model, told_most), strict=True)
        known = {day.topic_id(topic): one for topic, one in found if one}
        topics = day.biggest(topics, here, WORLD, golden.now, known)
    return topics[:LOOK_AT]


def with_texts(golden: GoldenDay, texts: dict[str, tuple[str, str]]) -> list[Story]:
    return [_with_text(story, texts) for story in golden.stories]


def _with_text(story: Story, texts: dict[str, tuple[str, str]]) -> Story:
    summary, body = texts.get(story.link, ("", ""))
    return Story(
        story.link,
        story.source,
        story.language,
        story.title,
        summary,
        story.published,
        body,
    )


def event_of(topic: Topic, events: Sequence[Event]) -> tuple[Event | None, float]:
    """What a topic is about, and the share of its stories that agree."""
    share = {
        event.id: sum(bool(event.titles.search(s.title)) for s in topic.stories)
        / len(topic.stories)
        for event in events
    }
    best = max(events, key=lambda event: share[event.id])
    return (best, share[best.id]) if share[best.id] >= ABOUT else (None, 0.0)


def score(golden: GoldenDay, topics: Sequence[Topic]) -> Choice:
    found = [event_of(topic, golden.events) for topic in topics]
    summary = {event.id: event.weight for event, _ in found[:FIRST_PAGE] if event}
    weights = sorted((event.weight for event in golden.events), reverse=True)
    told = [event.id for event, _ in found if event]
    shares = [share for event, share in found if event]
    return Choice(
        covered=sum(summary.values()) / sum(weights[:FIRST_PAGE]),
        repeated=len(told) - len(set(told)),
        pure=sum(shares) / max(1, len(shares)),
        missed=[e.what for e in golden.events if e.weight == 3 and e.id not in summary],
    )
