"""Sends Wink out for the news, has it told, and keeps the day ready."""

import asyncio
import json
import re
import time
from collections import Counter
from collections.abc import Awaitable, Callable
from contextlib import suppress
from datetime import UTC, datetime, timedelta
from functools import partial
from importlib.resources import files
from typing import Literal

from pydantic import BaseModel

from wink.news import day, kinds, model, repeats, writer
from wink.news.articles import words_of
from wink.news.feeds import Reading, read_all
from wink.news.model import Model, NoAnswer
from wink.news.reader import INTERFACE_LANGUAGE, Reader, of_this_computer
from wink.news.store import Store
from wink.news.story import Source, Story
from wink.news.topics import Topic
from wink.news.writer import Account, Writing

EVERY = timedelta(minutes=30)
OFFLINE = timedelta(minutes=1)  # the network often wakes up after the computer
LOOK = 15.0  # seconds between one look at the clock and the next
WELCOME = timedelta(seconds=4)  # time to greet whoever opened Wink before going out

FIRST_PAGE = 8  # topics in the summary of the day, each with its page
SORTED = 40  # topics to sort by kind, the ones most sites tell
ALL_PAGES = 20  # topics to tell in all, where the computer is quick
QUICK = 8.0  # seconds to tell a topic
WAIT_FOR_SUMMARY = 75.0  # seconds. After that, Wink comes back and goes on writing here
READ_SITES = 3  # of each topic
TOO_SLOW = 20.0  # seconds for an answer, when a lighter model could give it
SILENT = timedelta(days=2)  # without an answer, before Wink says so
GREW = 1.5  # how much a topic grows before it is told again
WHOLE_DAY = "day"
WORD = re.compile(r"\b[A-Za-z][a-z]{2,}\b")

FindModels = Callable[[], Awaitable[list[Model]]]


class Day(BaseModel):
    """What the first screen shows."""

    wink: Literal["waking", "out", "back"]
    sites: int
    countries: int  # where those sites are
    visited: int  # sites already seen in this flight
    to_tell: int  # topics to put in Wink's words
    told: int
    read: int  # stories of the last day
    updated: datetime | None
    online: bool  # whether any site answered in the last flight
    silent: list[str]  # sites that stopped answering days ago
    summary: list[str]  # the day in a few paragraphs, with **marks**. Empty without a model
    topics: list[day.TopicOfTheDay]


class Summary(BaseModel):
    """The day told as a whole, and the topics it was told from."""

    topics: list[str] = []
    text: list[str] = []


def technology() -> list[Source]:
    text = files("wink.news").joinpath("technology.json").read_text(encoding="utf-8")
    return sources_in(text)


def sources_in(text: str) -> list[Source]:
    return [Source(**entry) for entry in json.loads(text)]


class Newsroom:
    def __init__(
        self,
        store: Store,
        sources: list[Source] | None = None,
        reader: Reader | None = None,
        find_models: FindModels = model.find,
        is_a_bad_moment: Callable[[], bool] = lambda: False,
    ) -> None:
        self.reader = reader or of_this_computer()
        self.sources = sources or technology()
        self._by_id = {source.id: source for source in self.sources}
        self._store = store
        self._find_models = find_models
        self._is_a_bad_moment = is_a_bad_moment
        self._next: datetime | None = None
        self._writing: asyncio.Task[None] | None = None
        self._tellers: list[Model] = []
        self._awake = False
        self._out = False
        self._visited = 0
        self._to_tell = 0
        self._told = 0
        self._updated: datetime | None = None
        self._topics: list[day.TopicOfTheDay] = []
        self._gathered: list[Topic] = []
        self._stories: dict[str, Story] = {}
        self._summary = Summary()
        self._read = 0
        self._ordinary: frozenset[str] = frozenset()
        self._online = True
        self._silent: list[str] = []

    def today(self) -> Day:
        return Day(
            wink="out" if self._out else "back" if self._awake else "waking",
            sites=len(self.sources),
            countries=len({source.country for source in self.sources}),
            visited=self._visited,
            to_tell=self._to_tell,
            told=self._told,
            read=self._read,
            updated=self._updated,
            online=self._online,
            silent=self._silent,
            summary=self._summary.text,
            topics=[topic for topic in self._topics if self._can_read(topic)],
        )

    def _can_read(self, topic: day.TopicOfTheDay) -> bool:
        """What only other languages tell waits until it is in Wink's words."""
        return topic.pending or topic.language in self.reader.languages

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
        self._awake = self._out = True
        self._visited, self._told, self._to_tell = 0, 0, 0
        answers = 0
        failed: list[Reading] = []
        try:
            if self._writing:
                self._writing.cancel()
            # The model takes as long to wake up as the sites take to answer.
            waking = asyncio.create_task(self._wake_a_teller())
            async for reading in read_all(self.sources, self._store.stamps()):
                if reading.problem:
                    failed.append(reading)
                else:
                    self._store.keep(reading)
                    answers += 1
                self._visited += 1
            if answers:  # otherwise it is this computer that is offline, not the sites
                for reading in failed:
                    self._store.keep(reading)
            self._store.forget_old()
            await asyncio.to_thread(self.prepare)
            self._online = answers > 0
            summary = asyncio.Event()
            self._writing = asyncio.create_task(self._write(waking, summary))
            # The pages come one by one after the summary. On a slow computer even the
            # summary is finished after Wink is back.
            with suppress(TimeoutError):
                await asyncio.wait_for(summary.wait(), WAIT_FOR_SUMMARY)
            if self._online:
                self._updated = datetime.now(UTC)
        finally:
            self._next = datetime.now(UTC) + (EVERY if self._online else OFFLINE)
            self._out = False

    async def _wake_a_teller(self) -> None:
        self._tellers = await self._find_models()
        if self._tellers:
            await self._tellers[0].wake()

    async def writing_is_done(self) -> None:
        if self._writing:
            await self._writing

    def prepare(self) -> None:
        """Work out the topics from what is already here, told as far as they were."""
        now = datetime.now(UTC)
        stories = self._store.stories(now - day.WINDOW)
        self._gathered = day.gather(stories, self._by_id, now)
        self._stories = {story.link: story for story in stories}
        self._ordinary = ordinary_words(stories)
        self._read = sum(now - story.published < timedelta(days=1) for story in stories)
        silent = self._store.silent(now - SILENT)
        self._silent = [self._by_id[id_].name for id_ in silent if id_ in self._by_id]
        self._put_in_order()

    def _put_in_order(self) -> None:
        now = datetime.now(UTC)
        biggest = day.biggest(
            self._gathered, self._by_id, self.reader, now, self._store.kinds()
        )
        topics = day.tell(biggest, self._by_id, self.reader, self._store.interests())
        known = self._store.writings()
        for topic in topics:
            if topic.id in known:
                _put(Writing.model_validate_json(known[topic.id][1]), topic)
        self._topics = topics
        self._fold_repeats()
        self._summary = Summary()
        if WHOLE_DAY in known:
            self._summary = Summary.model_validate_json(known[WHOLE_DAY][1])

    def _fold_repeats(self) -> None:
        """The same story told twice becomes one page, with the sources of both."""
        told = [topic for topic in self._topics if topic.text]
        first = repeats.first_told([(t.title, " ".join([t.glance, *t.text])) for t in told])
        for topic, place in zip(told, first, strict=True):
            if place is not None:
                day.join(told[place], topic)
                self._topics.remove(topic)

    async def _write(self, waking: asyncio.Task[None], summary: asyncio.Event) -> None:
        """Tell the day, then each topic, the biggest first."""
        try:
            await waking
            if self._tellers:
                await self._sort_by_kind()
        except BaseException:
            summary.set()
            raise
        wanted = [t for t in self._topics if t.interested is not False]
        first, later = wanted[:FIRST_PAGE], wanted[FIRST_PAGE:ALL_PAGES]
        known = {topic: sites for topic, (sites, _) in self._store.writings().items()}

        def is_new(topic: day.TopicOfTheDay) -> bool:
            return not topic.text or topic.sources >= GREW * known.get(topic.id, 0)

        try:
            if not self._tellers:
                return
            new = [topic for topic in first if is_new(topic)]
            for topic in new:
                topic.pending = not topic.text
            self._to_tell = len(new)
            words = await self._words_of(first)
            if new or {topic.id for topic in first} != set(self._summary.topics):
                await self._tell_day(words)  # otherwise it would change for no reason
            summary.set()
            pace = await self._tell(new, words)
            later = [topic for topic in later if is_new(topic)]
            if later and pace < QUICK:
                await self._tell(later, await self._words_of(later))
            self._fold_repeats()
        finally:
            summary.set()
            for topic in first:
                topic.pending = False

    async def _sort_by_kind(self) -> None:
        """Ask what kind of news the new topics are, and put the day in order again."""
        known = self._store.kinds()
        told_most = day.biggest(self._gathered, self._by_id, self.reader, datetime.now(UTC))
        new = [t for t in told_most[:SORTED] if day.topic_id(t) not in known]
        if not new:
            return
        found = await self._by_the_best(partial(kinds.sort, topics=new))
        pairs = zip(new, found, strict=True)
        self._store.keep_kinds({day.topic_id(topic): kind for topic, kind in pairs if kind})
        self._put_in_order()

    async def _words_of(self, topics: list[day.TopicOfTheDay]) -> dict[str, list[Account]]:
        """What the first sites of each topic say."""
        read = {t.id: [self._stories[x.link] for x in t.tellings[:READ_SITES]] for t in topics}
        words = await words_of([story for stories in read.values() for story in stories])
        return {
            topic: [self._account(s, words[s.link]) for s in stories]
            for topic, stories in read.items()
        }

    def _account(self, story: Story, text: str) -> Account:
        site = self._by_id[story.source]
        return Account(site.name, story.title, text, site.language, site.country)

    async def _tell(
        self, topics: list[day.TopicOfTheDay], words: dict[str, list[Account]]
    ) -> float:
        """Returns the seconds each topic took."""
        started = time.monotonic()
        for topic in topics:
            with suppress(NoAnswer):  # it stays in the words of the sites
                writing = await self._by_the_best(
                    partial(writer.tell_topic, sources=words[topic.id], ordinary=self._ordinary)
                )
                _put(writing, topic)
                self._store.keep_writing(topic.id, topic.sources, writing.model_dump_json())
            topic.pending = False
            self._told = min(self._told + 1, self._to_tell)
        return (time.monotonic() - started) / max(1, len(topics))

    async def _tell_day(self, words: dict[str, list[Account]]) -> None:
        if len(words) < 2:
            return
        try:
            text = await self._by_the_best(
                partial(writer.tell_day, topics=list(words.values()), ordinary=self._ordinary)
            )
        except NoAnswer:
            self._summary = (
                Summary()
            )  # an old one would be wrong, and the topics still say it all
            return
        self._summary = Summary(topics=list(words), text=text)
        self._store.keep_writing(WHOLE_DAY, len(words), self._summary.model_dump_json())

    async def _by_the_best[T](self, tell: Callable[[Model], Awaitable[T]]) -> T:
        """Tell it with the best model, unless the computer is too busy for it now."""
        while len(self._tellers) > 1:
            try:
                return await asyncio.wait_for(tell(self._tellers[0]), TOO_SLOW)
            except TimeoutError:
                self._tellers = self._tellers[1:]
        return await tell(self._tellers[0])

    async def work(self) -> None:
        """What was kept from before is ready at once; then out, again and again."""
        await asyncio.to_thread(self.prepare)
        self._awake = bool(self._topics)  # or there is nothing to show before the first trip
        last = self._store.last_answer()
        if last and self._topics:
            self._updated = last
            self._next = max(last + EVERY, datetime.now(UTC) + WELCOME)
        while True:
            # By the clock on the wall: the computer may have slept in between.
            if self._is_time() and not self._is_a_bad_moment():
                await self.fly()
            wait = LOOK
            if self._next:
                wait = min(LOOK, max(0.0, (self._next - datetime.now(UTC)).total_seconds()))
            await asyncio.sleep(max(1.0, wait))

    def _is_time(self) -> bool:
        return self._next is None or datetime.now(UTC) >= self._next


def ordinary_words(stories: list[Story]) -> frozenset[str]:
    """What today's English mostly writes without a capital, so it is nobody's name."""
    english = (f"{s.summary} {s.body}" for s in stories if s.language == "en")
    seen = Counter(word for text in english for word in WORD.findall(text))
    return frozenset(
        word for word, times in seen.items() if times > max(1, seen[word.capitalize()])
    )


def _put(writing: Writing, topic: day.TopicOfTheDay) -> None:
    topic.title, topic.glance = writing.title, writing.text[0]
    topic.text = writing.text[1:]
    topic.language = INTERFACE_LANGUAGE
