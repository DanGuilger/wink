"""Sends Wink out for the news, has it told, and keeps the day ready."""

import asyncio
import json
import locale
import time
from collections.abc import Awaitable, Callable
from contextlib import suppress
from datetime import UTC, datetime, timedelta
from functools import partial
from importlib.resources import files
from typing import Literal

from pydantic import BaseModel

from wink.news import day, model, writer
from wink.news.articles import words_of
from wink.news.feeds import read_all
from wink.news.model import Model, NoAnswer
from wink.news.store import Store
from wink.news.story import Source, Story
from wink.news.writer import Writing

EVERY = timedelta(minutes=30)
WELCOME = timedelta(seconds=4)  # time to greet whoever opened Wink before going out
INTERFACE_LANGUAGE = "en"

FIRST_PAGE = 8  # topics to tell before coming back
ALL_PAGES = 20  # and to tell afterwards, where the computer is quick
QUICK = 8.0  # seconds to tell a topic
WAIT_FOR_WRITING = 45.0  # seconds. After that, Wink comes back and goes on writing here
READ_SITES = 3  # of each topic
TOO_SLOW = 15.0  # seconds for a topic, when a lighter model could tell it
GREW = 1.5  # how much a topic grows before it is told again
WHOLE_DAY = "day"

FindModels = Callable[[], Awaitable[list[Model]]]


class Day(BaseModel):
    """What the first screen shows."""

    wink: Literal["out", "back"]
    sites: int
    visited: int  # sites already seen in this flight
    to_tell: int  # topics to put in Wink's words
    told: int
    read: int  # stories of the last day
    updated: datetime | None
    online: bool  # whether any site answered in the last flight
    summary: list[str]  # the day in a few paragraphs. Empty without a model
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
        find_models: FindModels = model.find,
    ) -> None:
        self.languages = languages or spoken_languages()
        self.sources = [s for s in sources or technology() if s.language in self.languages]
        self._by_id = {source.id: source for source in self.sources}
        self._store = store
        self._find_models = find_models
        self._writing: asyncio.Task[None] | None = None
        self._tellers: list[Model] = []
        self._out = False
        self._visited = 0
        self._to_tell = 0
        self._told = 0
        self._updated: datetime | None = None
        self._topics: list[day.TopicOfTheDay] = []
        self._stories: dict[str, Story] = {}
        self._summary: list[str] = []
        self._read = 0
        self._online = True

    def today(self) -> Day:
        return Day(
            wink="out" if self._out else "back",
            sites=len(self.sources),
            visited=self._visited,
            to_tell=self._to_tell,
            told=self._told,
            read=self._read,
            updated=self._updated,
            online=self._online,
            summary=self._summary,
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
        """One trip to every site, and the first topics told before coming back.

        A second call while out does nothing.
        """
        if self._out:
            return
        self._out, self._visited, self._told, self._to_tell = True, 0, 0, 0
        answers = 0
        try:
            if self._writing:
                self._writing.cancel()
            async for reading in read_all(self.sources, self._store.stamps()):
                self._store.keep(reading)
                self._visited += 1
                answers += not reading.problem
            self._store.forget_old()
            await asyncio.to_thread(self.prepare)
            self._online = answers > 0
            first_page = asyncio.Event()
            self._writing = asyncio.create_task(self.write(first_page))
            # On a slow computer even the first page is finished after Wink is back.
            with suppress(TimeoutError):
                await asyncio.wait_for(first_page.wait(), WAIT_FOR_WRITING)
            self._updated = datetime.now(UTC)
        finally:
            self._out = False

    def prepare(self) -> None:
        """Work out the topics from what is already here, told as far as they were."""
        now = datetime.now(UTC)
        stories = self._store.stories(now - day.WINDOW, self.languages)
        topics = day.tell(stories, self._by_id, self.languages, self._store.interests(), now)
        known = self._store.writings()
        for topic in topics:
            if topic.id in known:
                _put(Writing.model_validate_json(known[topic.id][1]), topic)
        self._stories = {story.link: story for story in stories}
        self._topics = topics
        self._summary = json.loads(known[WHOLE_DAY][1]) if WHOLE_DAY in known else []
        self._read = sum(now - story.published < timedelta(days=1) for story in stories)

    async def write(self, first_page: asyncio.Event) -> None:
        """Tell the topics in Wink's words, the first page first."""
        wanted = [t for t in self._topics if t.interested is not False]
        first, later = wanted[:FIRST_PAGE], wanted[FIRST_PAGE:ALL_PAGES]
        try:
            self._tellers = await self._find_models()
            if not self._tellers:
                return
            pace = await self._tell(first)
            if self._told or not self._summary:  # or it would change for no reason
                await self._tell_day(first)
        finally:
            first_page.set()
        if later and pace < QUICK:
            await self._tell(later)

    async def _tell(self, topics: list[day.TopicOfTheDay]) -> float:
        """Tell the ones that are new or grew. Returns the seconds each one took."""
        known = {topic: sites for topic, (sites, _) in self._store.writings().items()}
        new = [t for t in topics if t.sources >= GREW * known.get(t.id, 0) or not t.text]
        self._to_tell, self._told = len(new), 0
        read = {t.id: [self._stories[x.link] for x in t.tellings[:READ_SITES]] for t in new}
        words = await words_of([story for stories in read.values() for story in stories])
        started = time.monotonic()
        for topic in new:
            material = [
                (self._by_id[story.source].name, story.title, words[story.link])
                for story in read[topic.id]
            ]
            try:
                writing = await self._by_the_best(partial(writer.tell_topic, sources=material))
            except NoAnswer:
                continue  # it stays in the words of the sites
            finally:
                self._told += 1
            _put(writing, topic)
            self._store.keep_writing(topic.id, topic.sources, writing.model_dump_json())
        return (time.monotonic() - started) / max(1, len(new))

    async def _by_the_best[T](self, tell: Callable[[Model], Awaitable[T]]) -> T:
        """Tell it with the best model, unless the computer is too busy for it now."""
        while len(self._tellers) > 1:
            try:
                return await asyncio.wait_for(tell(self._tellers[0]), TOO_SLOW)
            except TimeoutError:
                self._tellers = self._tellers[1:]
        return await tell(self._tellers[0])

    async def _tell_day(self, topics: list[day.TopicOfTheDay]) -> None:
        told = [Writing(title=t.title, text=[t.glance, *t.text]) for t in topics if t.text]
        if len(told) < 2:
            return
        try:
            self._summary = await self._by_the_best(partial(writer.tell_day, topics=told))
        except NoAnswer:
            return  # yesterday's would be wrong, and the topics still say it all
        self._store.keep_writing(WHOLE_DAY, len(told), json.dumps(self._summary))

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


def _put(writing: Writing, topic: day.TopicOfTheDay) -> None:
    topic.title, topic.glance = writing.title, writing.text[0]
    topic.text = writing.text[1:]
    topic.language = INTERFACE_LANGUAGE
