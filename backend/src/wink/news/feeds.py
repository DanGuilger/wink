"""Reads the public feeds of the sites, straight from this computer."""

import asyncio
import calendar
import html
import re
from collections.abc import AsyncGenerator, Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from http import HTTPStatus

import feedparser  # pyright: ignore[reportMissingTypeStubs]
import httpx2

from wink import __version__
from wink.news.story import Source, Story

AT_ONCE = 24
LONGEST_BODY = 6000  # characters: nobody needs more to understand a story
TIMEOUT = httpx2.Timeout(10, connect=5)  # one slow site must not keep the day waiting
# Sites see a feed reader, and nothing about who is reading.
HEADERS = {
    "User-Agent": f"Wink/{__version__} (+https://github.com/DanGuilger/wink)",
    "Accept": "application/rss+xml, application/atom+xml, application/xml;q=0.9, */*;q=0.5",
}
TAG = re.compile(r"<(script|style)\b.*?</\1\s*>|<[^>]+>", re.DOTALL | re.IGNORECASE)
SPACE = re.compile(r"\s+")
LABEL = re.compile(r"^(\[\$\]|\(PR\))\s*")  # marks some sites put before a title


@dataclass(frozen=True)
class Reading:
    """What came back from a source. `stamp` lets the next reading skip what is the same."""

    source: Source
    stories: tuple[Story, ...] = ()
    stamp: tuple[str, str] = ("", "")  # ETag and Last-Modified
    problem: str = ""


async def read_all(
    sources: Iterable[Source],
    stamps: Mapping[str, tuple[str, str]],
    transport: httpx2.AsyncBaseTransport | None = None,
) -> AsyncGenerator[Reading]:
    """Every source, each one as soon as it answers."""
    gate = asyncio.Semaphore(AT_ONCE)
    async with httpx2.AsyncClient(
        headers=HEADERS, timeout=TIMEOUT, follow_redirects=True, transport=transport
    ) as web:

        async def one(source: Source) -> Reading:
            async with gate:
                return await read(web, source, stamps.get(source.id, ("", "")))

        for reading in asyncio.as_completed([one(source) for source in sources]):
            yield await reading


async def read(web: httpx2.AsyncClient, source: Source, stamp: tuple[str, str]) -> Reading:
    known = {"If-None-Match": stamp[0], "If-Modified-Since": stamp[1]}
    try:
        answer = await web.get(source.feed, headers={k: v for k, v in known.items() if v})
    except httpx2.HTTPError as error:
        return Reading(source, stamp=stamp, problem=type(error).__name__)
    if answer.status_code == HTTPStatus.NOT_MODIFIED:
        return Reading(source, stamp=stamp)
    if answer.status_code != HTTPStatus.OK:
        return Reading(source, stamp=stamp, problem=f"HTTP {answer.status_code}")
    # On a modest computer the longest feeds take a while, and the window needs answers.
    stories = await asyncio.to_thread(parse, answer.content, source, datetime.now(UTC))
    if not stories:
        return Reading(source, stamp=stamp, problem="no stories")
    stamp = (answer.headers.get("ETag", ""), answer.headers.get("Last-Modified", ""))
    return Reading(source, stories, stamp)


def parse(content: bytes, source: Source, now: datetime) -> tuple[Story, ...]:
    # Only plain words are taken from here, so cleaning its HTML would be half of the work
    # for nothing.
    found = feedparser.parse(content, sanitize_html=False, resolve_relative_uris=False)  # pyright: ignore
    stories: list[Story] = []
    for entry in found.entries:  # pyright: ignore
        link = str(entry.get("link") or "")  # pyright: ignore
        title = LABEL.sub("", plain(str(entry.get("title") or "")))  # pyright: ignore
        when = entry.get("published_parsed") or entry.get("updated_parsed")  # pyright: ignore
        if not (link.startswith(("https://", "http://")) and title and when):
            continue
        published = datetime.fromtimestamp(calendar.timegm(when), UTC)  # pyright: ignore
        # Some sites publish with the wrong clock. Nothing happens in the future.
        if published > now + timedelta(hours=12):
            continue
        summary = plain(str(entry.get("summary") or ""))  # pyright: ignore
        contents = entry.get("content") or [{}]  # pyright: ignore
        body = plain(str(contents[0].get("value") or ""))[:LONGEST_BODY]  # pyright: ignore
        stories.append(
            Story(link, source.id, source.language, title, summary, min(published, now), body)
        )
    return tuple(stories)


def plain(text: str) -> str:
    """Only the words, without markup."""
    words = SPACE.sub(" ", html.unescape(TAG.sub(" ", html.unescape(text))))
    return re.sub(r" ([,.;:!?])", r"\1", words).strip()
