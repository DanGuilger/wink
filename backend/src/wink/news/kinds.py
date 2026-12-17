"""Tells what kind of news a topic is, because how many sites tell it is not enough.

A beta of a phone's system is on more sites than a law. The model only says which kind each
topic is, and how much each kind matters is decided here, the same way every day.
"""

from collections.abc import Sequence

from wink.news.model import Model, NoAnswer
from wink.news.topics import Topic

KINDS = {
    "law_or_government": ("a law, a court case, a fine, a government decision", 2.0),
    "attack_or_outage": ("a cyberattack, a data leak, a service that stopped working", 2.0),
    "business": ("a big deal between companies, layoffs, a product that is ending", 1.5),
    "big_launch": ("a company launches something new that many people can use", 1.2),
    "mixed": ("titles about different things", 0.6),
    "small_update": ("a new version, a beta, a feature, a specification", 0.5),
    "rumor": ("a leak, a teaser, something expected but not announced", 0.5),
    "person": ("the private life or the opinion of a person", 0.5),
    "entertainment": ("films, series, games, music to enjoy", 0.3),
    "guide": ("tips, a review, a comparison, a list", 0.3),
}
TASK = "You sort the news of the day by kind. Read the titles and choose the closest kind."
AT_ONCE = 10  # topics in each question: small models lose count with more
TITLES = 3  # of each topic
TITLE_LENGTH = 110
EASY_TO_READ = ("en", "pt", "es")


def matters(kind: str | None) -> float:
    """How much more or less than its number of sites. A kind nobody told changes nothing."""
    return KINDS[kind][1] if kind in KINDS else 1.0


async def sort(model: Model, topics: Sequence[Topic]) -> list[str | None]:
    """The kind of each topic, or None where the model did not answer."""
    kinds: list[str | None] = []
    for start in range(0, len(topics), AT_ONCE):
        part = topics[start : start + AT_ONCE]
        try:
            kinds += await _sort_some(model, part)
        except (NoAnswer, KeyError):
            kinds += [None] * len(part)
    return kinds


async def _sort_some(model: Model, topics: Sequence[Topic]) -> list[str | None]:
    names = [f"topic_{i}" for i in range(1, len(topics) + 1)]
    listed = "\n".join(
        f"TOPIC {i}: {' / '.join(_titles(topic))}" for i, topic in enumerate(topics, 1)
    )
    explained = "\n".join(f"{kind}: {meaning}" for kind, (meaning, _) in KINDS.items())
    request = f"{listed}\n\nSay what kind of news each topic is:\n{explained}"
    choice = {"type": "string", "enum": list(KINDS)}
    form = {"type": "object", "properties": dict.fromkeys(names, choice), "required": names}
    answer = await model.fill(TASK, request, form, longest=40 * len(topics))
    return [answer[name] if answer[name] in KINDS else None for name in names]


def _titles(topic: Topic) -> list[str]:
    easy = [story for story in topic.stories if story.language in EASY_TO_READ]
    return [story.title[:TITLE_LENGTH] for story in (easy or topic.stories)[:TITLES]]
