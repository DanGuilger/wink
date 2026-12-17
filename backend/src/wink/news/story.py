"""What every part of the news pipeline passes along."""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Source:
    """A site that tells the news, and the public feed where it does."""

    id: str
    name: str
    language: str
    feed: str
    country: str = ""  # where it is made, as an ISO code


@dataclass(frozen=True)
class Story:
    """One news item, as its site tells it."""

    link: str
    source: str  # the id of its source
    language: str
    title: str
    summary: str
    published: datetime
    body: str = ""  # the whole text, when the feed brings it
