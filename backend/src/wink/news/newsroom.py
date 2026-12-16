"""Sends Wink out for the news and keeps the day ready."""

import asyncio
import json
import locale
from datetime import UTC, datetime, timedelta
from importlib.resources import files
from typing import Literal

from pydantic import BaseModel

from wink.news import day
from wink.news.feeds import read_all
from wink.news.store import Store
from wink.news.story import Source

EVERY = timedelta(minutes=30)
WELCOME = timedelta(seconds=4)  # time to greet whoever opened Wink before going out
INTERFACE_LANGUAGE = "en"


class Day(BaseModel):
    """What the first screen shows."""

    wink: Literal["out", "back"]
    sites: int
    visited: int  # sites already seen in this flight
    read: int  # stories of the last day
    updated: datetime | None
    online: bool  # whether any site answered in the last flight
    topics: list[day.TopicOfTheDay]


def technology() -> list[Source]:
    text = files("wink.news").joinpath("technology.json").read_text(encoding="utf-8")
    return sources_in(text)


def sources_in(text: str) -> list[Source]:
    return [Source(**entry) for entry in json.loads(text)]


def spoken_languages() -> list[str]:
    """The interface's language, and the computer's when Wink has news in it."""
    name = (locale.getlocale()[0] or "").lower()
    portuguese = name.startswith(("pt", "portug"))
    return [INTERFACE_LANGUAGE, "pt"] if portuguese else [INTERFACE_LANGUAGE]


class Newsroom:
    def __init__(
        self,
        store: Store,
        sources: list[Source] | None = None,
        languages: list[str] | None = None,
    ) -> None:
        self.languages = languages or spoken_languages()
        self.sources = [s for s in sources or technology() if s.language in self.languages]
        self._by_id = {source.id: source for source in self.sources}
        self._store = store
        self._out = False
        self._visited = 0
        self._updated: datetime | None = None
        self._topics: list[day.TopicOfTheDay] = []
        self._read = 0
        self._online = True

    def today(self) -> Day:
        return Day(
            wink="out" if self._out else "back",
            sites=len(self.sources),
            visited=self._visited,
            read=self._read,
            updated=self._updated,
            online=self._online,
            topics=self._topics,
        )

    def say(self, topic: str, interested: bool | None) -> bool:
        """Remember what the reader said about a topic. False if it is not there."""
        for i, known in enumerate(self._topics):
            if known.id == topic:
                self._store.say({telling.link: interested for telling in known.tellings})
                self._topics[i] = known.model_copy(update={"interested": interested})
                return True
        return False

    async def fly(self) -> None:
        """One trip to every site. A second call while out does nothing."""
        if self._out:
            return
        self._out, self._visited = True, 0
        answers = 0
        try:
            async for reading in read_all(self.sources, self._store.stamps()):
                self._store.keep(reading)
                self._visited += 1
                answers += not reading.problem
            self._store.forget_old()
            await asyncio.to_thread(self.prepare)
            self._online = answers > 0
            self._updated = datetime.now(UTC)
        finally:
            self._out = False

    def prepare(self) -> None:
        """Work out the topics from what is already here."""
        now = datetime.now(UTC)
        stories = self._store.stories(now - day.WINDOW, self.languages)
        self._topics = day.tell(
            stories, self._by_id, self.languages, self._store.interests(), now
        )
        self._read = sum(now - story.published < timedelta(days=1) for story in stories)

    async def work(self) -> None:
        """What was kept from before is ready at once; then out, again and again."""
        await asyncio.to_thread(self.prepare)
        last = self._store.last_answer()
        if last and self._topics:
            self._updated = last
            rested = datetime.now(UTC) - last
            await asyncio.sleep(max(WELCOME, EVERY - rested).total_seconds())
        while True:
            await self.fly()
            await asyncio.sleep(EVERY.total_seconds())
