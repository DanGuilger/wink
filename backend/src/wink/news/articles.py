"""Gets the words of a story, to understand it. They are read, never shown or kept long."""

import asyncio
import logging
from collections.abc import Sequence
from http import HTTPStatus

import httpx2
import trafilatura

from wink.news.feeds import HEADERS, plain
from wink.news.story import Story

ENOUGH = 120  # words: a feed that brings this many needs no visit to the page
AT_ONCE = 6
TIMEOUT = httpx2.Timeout(8, connect=5)  # one slow page must not keep the others waiting
LARGEST = 3_000_000  # bytes of a page

logging.getLogger("trafilatura").setLevel(logging.CRITICAL)


async def words_of(
    stories: Sequence[Story], transport: httpx2.AsyncBaseTransport | None = None
) -> dict[str, str]:
    """The text of each story by its link. A site that refuses is left with its summary."""
    gate = asyncio.Semaphore(AT_ONCE)
    headers = HEADERS | {"Accept": "text/html"}
    async with httpx2.AsyncClient(
        headers=headers, timeout=TIMEOUT, follow_redirects=True, transport=transport
    ) as web:

        async def one(story: Story) -> tuple[str, str]:
            known = story.body or story.summary
            if len(known.split()) >= ENOUGH:
                return story.link, known
            async with gate:
                page = await _visit(web, story.link)
            found = await asyncio.to_thread(_article, page) if page else ""
            return story.link, max(found, known, key=len)

        return dict(await asyncio.gather(*(one(story) for story in stories)))


async def _visit(web: httpx2.AsyncClient, link: str) -> str:
    try:
        answer = await web.get(link)
    except httpx2.HTTPError:
        return ""
    if answer.status_code != HTTPStatus.OK or len(answer.content) > LARGEST:
        return ""
    return answer.text


def _article(page: str) -> str:
    text = trafilatura.extract(page, include_comments=False, include_tables=False)
    return plain(text or "")
