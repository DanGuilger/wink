"""Turns the stories of the last hours into the day: a few topics, the biggest first."""

import hashlib
import math
import re
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime, timedelta

from pydantic import BaseModel

from wink.news.kinds import Sorted, matters
from wink.news.promotions import is_promotion
from wink.news.reader import Reader
from wink.news.sentences import ENOUGH_WORDS, glance
from wink.news.story import Source, Story
from wink.news.topics import Topic, group

WINDOW = timedelta(hours=48)  # stories that can belong to a topic
TODAY = timedelta(hours=26)  # a topic nobody told in this long is over
HALF_LIFE = 16.0  # hours for a topic to matter half as much
TOPICS = 40
FIRST_PAGE = 8  # topics in the summary of the day, each with its page
FOR_EVERYONE = 3  # the biggest ones are on the first page whatever the reader likes
UNSORTED: Mapping[str, Sorted] = {}
# A story that all the sites of the reader's country tell weighs as if this many more told it.
# The last number keeps a country with only a site or two from shouting.
HOME = 100.0
FEW_SITES = 10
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
    countries: int  # where those sites are
    latest: datetime
    interested: bool | None
    why: list[str] = []  # the traits the reader likes in it. Empty when it is not for that
    tellings: list[Telling]


def gather(
    stories: Sequence[Story], sources: Mapping[str, Source], now: datetime
) -> list[Topic]:
    """What happened in the last day, in no order."""
    news = [s for s in stories if s.source in sources and not is_promotion(s.title)]
    return [topic for topic in group(news) if now - topic.latest < TODAY]


def biggest(
    topics: Sequence[Topic],
    sources: Mapping[str, Source],
    reader: Reader,
    now: datetime,
    sortings: Mapping[str, Sorted] = UNSORTED,
    taste: Callable[[Topic], float] = lambda _: 1.0,
) -> list[Topic]:
    """What matters most first, with a little more ear for where the reader lives.

    `sortings` are the ones already known, by the id of the topic, and `taste` is how many
    times more each topic matters to the reader. What is big for everyone stays on the first
    page, so nobody misses it for not having asked.
    """
    home = frozenset(
        s.id for s in sources.values() if s.country and s.country == reader.country
    )

    def weight(topic: Topic) -> float:
        known = sortings.get(topic_id(topic))
        return importance(topic, now, home) * matters(known.kind if known else None)

    weights = {id(topic): weight(topic) for topic in topics}
    for_everyone = sorted(topics, key=lambda topic: -weights[id(topic)])
    for_reader = sorted(topics, key=lambda topic: -weights[id(topic)] * taste(topic))
    first = for_reader[:FIRST_PAGE]
    missing = [t for t in for_everyone[:FOR_EVERYONE] if all(t is not one for one in first)]
    if missing:
        first = first[: FIRST_PAGE - len(missing)] + missing
    chosen = {id(topic) for topic in first}
    return first + [topic for topic in for_reader if id(topic) not in chosen]


def tell(
    topics: Sequence[Topic],
    sources: Mapping[str, Source],
    reader: Reader,
    interests: Mapping[str, bool],
) -> list[TopicOfTheDay]:
    """The first topics, as the interface shows them."""
    return [_tell(topic, sources, reader, interests) for topic in topics[:TOPICS]]


def importance(topic: Topic, now: datetime, home: frozenset[str] = frozenset()) -> float:
    """More sites telling it, and more recently, makes a topic matter more.

    `home` are the sites of the reader's country.
    """
    near = len(home.intersection(story.source for story in topic.stories))
    voices = topic.sources + HOME * near / (len(home) + FEW_SITES)
    age = max(0.0, (now - topic.latest).total_seconds() / 3600)
    return math.log2(1 + voices) * 0.5 ** (age / HALF_LIFE)


def _tell(
    topic: Topic,
    sources: Mapping[str, Source],
    reader: Reader,
    interests: Mapping[str, bool],
) -> TopicOfTheDay:
    # The languages of the reader come first. Inside each one, whoever says what happened comes
    # before whoever teases it, and then the most typical story.
    stories = sorted(
        topic.stories,
        key=lambda story: (_rank(story.language, reader), bool(TEASER.search(story.title))),
    )
    tellings: list[Telling] = []
    for story in stories:
        if all(sources[story.source].name != known.source for known in tellings):
            tellings.append(
                Telling(
                    source=sources[story.source].name,
                    title=story.title,
                    # One in another language is only good as a link to the original.
                    glance=glance(story.summary, story.title)
                    if story.language in reader.languages
                    else "",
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
        countries=len({sources[story.source].country for story in topic.stories}),
        latest=topic.latest,
        interested=said[-1] if said else None,
        tellings=tellings,
    )


def join(first: TopicOfTheDay, again: TopicOfTheDay) -> None:
    """Both tell the same: the first one keeps its words and gets the other's sources."""
    known = {telling.source for telling in first.tellings}
    new = [telling for telling in again.tellings if telling.source not in known]
    first.tellings += new
    first.sources += len(new)
    first.countries = max(first.countries, again.countries)
    first.latest = max(first.latest, again.latest)


def _rank(language: str, reader: Reader) -> int:
    known = reader.languages
    return known.index(language) if language in known else len(known)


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
