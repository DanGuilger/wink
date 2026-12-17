"""Tells what kind of news a topic is, and what it is about.

How many sites tell it is not enough to know whether it matters, or to whom.

A beta of a phone's system is on more sites than a law. The model only sorts the topics, and
how much each kind matters is decided here, the same way every day. What each person likes
is in taste.py.
"""

from collections.abc import Sequence
from typing import NamedTuple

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
SUBJECTS = {  # of technology
    "ai": "artificial intelligence: models, assistants, agents",
    "phones": "phones and their systems, iPhone, Android",
    "computers": "computers, chips, graphics cards, memory, Windows, Mac",
    "apps": "apps, websites and online services",
    "social": "social networks and messaging",
    "security": "attacks, data leaks, flaws, protection",
    "developers": "programming, open source, Linux, tools for who builds software",
    "cars": "cars, robots, drones, self-driving",
    "space": "rockets, satellites, astronomy",
    "home": "televisions, sound, cameras, devices for the home",
    "wearables": "watches, rings, glasses, headsets",
    "games": "video games and consoles",
    "culture": "films, series, music, books",
    "science": "science, health, energy, climate",
    "telecom": "phone companies, internet access, 5G",
    "business": "companies, investment, jobs, the market",
}
TASK = "You sort the news of the day. Read the titles and choose what is closest."
AT_ONCE = 10  # topics in each question: small models lose count with more
TITLES = 3  # of each topic
TITLE_LENGTH = 110
EASY_TO_READ = ("en", "pt", "es")


class Sorted(NamedTuple):
    kind: str
    subject: str


def matters(kind: str | None) -> float:
    """How much more or less than its number of sites. A kind nobody told changes nothing."""
    return KINDS[kind][1] if kind in KINDS else 1.0


async def sort(model: Model, topics: Sequence[Topic]) -> list[Sorted | None]:
    """What each topic is, or None where the model did not answer."""
    found: list[Sorted | None] = []
    for start in range(0, len(topics), AT_ONCE):
        part = topics[start : start + AT_ONCE]
        try:
            found += await _sort_some(model, part)
        except (NoAnswer, KeyError):
            found += [None] * len(part)
    return found


async def _sort_some(model: Model, topics: Sequence[Topic]) -> list[Sorted | None]:
    names = [f"topic_{i}" for i in range(1, len(topics) + 1)]
    listed = "\n".join(
        f"TOPIC {i}: {' / '.join(_titles(topic))}" for i, topic in enumerate(topics, 1)
    )
    kinds = "\n".join(f"{kind}: {meaning}" for kind, (meaning, _) in KINDS.items())
    subjects = "\n".join(f"{subject}: {meaning}" for subject, meaning in SUBJECTS.items())
    request = (
        f"{listed}\n\nFor each topic choose its kind of news:\n{kinds}\n\n"
        f"And what it is about the most:\n{subjects}"
    )
    choices = {
        "kind": {"type": "string", "enum": list(KINDS)},
        "about": {"type": "string", "enum": list(SUBJECTS)},
    }
    one = {"type": "object", "properties": choices, "required": list(choices)}
    form = {"type": "object", "properties": dict.fromkeys(names, one), "required": names}
    answer = await model.fill(TASK, request, form, longest=60 * len(topics))
    return [_checked(answer[name]["kind"], answer[name]["about"]) for name in names]


def _checked(kind: str, subject: str) -> Sorted | None:
    return Sorted(kind, subject) if kind in KINDS and subject in SUBJECTS else None


def _titles(topic: Topic) -> list[str]:
    easy = [story for story in topic.stories if story.language in EASY_TO_READ]
    return [story.title[:TITLE_LENGTH] for story in (easy or topic.stories)[:TITLES]]
