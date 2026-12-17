"""Turns the stories of the last hours into the day: a few topics, the biggest first."""

import hashlib
import math
import re
from collections.abc import Mapping, Sequence
from datetime import datetime, timedelta

from pydantic import BaseModel

from wink.news.promotions import is_promotion
from wink.news.sentences import ENOUGH_WORDS, glance
from wink.news.story import Source, Story
from wink.news.topics import Topic, group

WINDOW = timedelta(hours=48)  # stories that can belong to a topic
TODAY = timedelta(hours=26)  # a topic nobody told in this long is over
HALF_LIFE = 16.0  # hours for a topic to matter half as much
TOPICS = 40
TEASER = re.compile(
    r"""
      ^(how|why|what|when|where|who|this|these|here|watch|meet|trying|i|my|we|should|best|\d+)\b
    | ^(como|por\ que|o\ que|quando|onde|quem|veja|conheça|entenda|saiba|confira|vídeo)\b
    | \?$ | \b(hands[- ]on|review|opinion|podcast|opinião|análise)\b
    """,
    re.IGNORECASE | re.VERBOSE,
)


class Telling(BaseModel):
    """How one site tells a topic."""

    source: str
    title: str
    glance: str
    link: str
    language: str
    published: datetime


class TopicOfTheDay(BaseModel):
    id: str
    title: str
    glance: str
    text: list[str]  # how it goes on after the glance, told by Wink. Empty without a model
    pending: bool = False  # whether Wink is about to tell it
    language: str
    sources: int
    latest: datetime
    interested: bool | None
    tellings: list[Telling]


def tell(
    stories: Sequence[Story],
    sources: Mapping[str, Source],
    languages: Sequence[str],
    interests: Mapping[str, bool],
    now: datetime,
) -> list[TopicOfTheDay]:
    news = [s for s in stories if s.source in sources and not is_promotion(s.title)]
    topics = [topic for topic in group(news) if now - topic.latest < TODAY]
    topics.sort(key=lambda topic: -importance(topic, now))
    return [_tell(topic, sources, languages, interests) for topic in topics[:TOPICS]]


def importance(topic: Topic, now: datetime) -> float:
    """More sites telling it, and more recently, makes a topic matter more."""
    age = max(0.0, (now - topic.latest).total_seconds() / 3600)
    return math.log2(1 + topic.sources) * 0.5 ** (age / HALF_LIFE)


def _tell(
    topic: Topic,
    sources: Mapping[str, Source],
    languages: Sequence[str],
    interests: Mapping[str, bool],
) -> TopicOfTheDay:
    # The reader's first language comes first. Inside it, whoever says what happened comes
    # before whoever teases it, and then the most typical story.
    stories = sorted(
        topic.stories,
        key=lambda story: (languages.index(story.language), bool(TEASER.search(story.title))),
    )
    tellings: list[Telling] = []
    for story in stories:
        if all(sources[story.source].name != known.source for known in tellings):
            tellings.append(
                Telling(
                    source=sources[story.source].name,
                    title=story.title,
                    glance=glance(story.summary, story.title),
                    link=story.link,
                    language=story.language,
                    published=story.published,
                )
            )
    first = tellings[0]
    said = [interests[story.link] for story in topic.stories if story.link in interests]
    return TopicOfTheDay(
        id=topic_id(topic),
        title=first.title,
        glance=_best_glance(first.title, [t for t in tellings if t.language == first.language]),
        text=[],
        language=first.language,
        sources=topic.sources,
        latest=topic.latest,
        interested=said[-1] if said else None,
        tellings=tellings,
    )


def _best_glance(title: str, tellings: Sequence[Telling]) -> str:
    """The one that says enough and is most about the title, or the longest there is."""
    about = {word.casefold() for word in title.split() if len(word) > 3}

    def fit(text: str) -> int:
        return len(about.intersection(text.casefold().split()))

    news = [t.glance for t in tellings if not is_promotion(t.glance)]
    whole = [text for text in news if not text.endswith("…")]
    enough = [text for text in whole if len(text.split()) >= ENOUGH_WORDS]
    if enough:
        return max(enough, key=fit)
    return max(news, key=lambda text: len(text.split()), default="")


def topic_id(topic: Topic) -> str:
    """Stays the same while more sites join: it comes from who told it first."""
    first = min(topic.stories, key=lambda story: (story.published, story.link))
    return hashlib.sha256(first.link.encode()).hexdigest()[:12]
