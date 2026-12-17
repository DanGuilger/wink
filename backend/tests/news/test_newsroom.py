import asyncio
import sqlite3
from datetime import UTC, datetime, timedelta
from email.utils import format_datetime
from pathlib import Path
from typing import Any, ClassVar

import httpx2
import pytest
from fastapi.testclient import TestClient

from wink.app import create_app
from wink.news import articles, feeds, newsroom
from wink.news.model import Model
from wink.news.newsroom import Newsroom, ordinary_words, technology
from wink.news.reader import Reader
from wink.news.store import KEEP, SILENT_AFTER, Store
from wink.news.story import Source, Story
from wink.news.writer import COUNTRIES

SOURCES = [
    Source("one", "One", "en", "https://one.example/feed", "US"),
    Source("two", "Two", "en", "https://two.example/feed", "GB"),
    Source("three", "Três", "pt", "https://three.example/feed", "BR"),
]
READER = Reader(("en", "pt"))


def feed(*titles: str, hours: float = 1) -> str:
    when = format_datetime(datetime.now(UTC) - timedelta(hours=hours))
    items = "".join(
        f"<item><title>{title}</title><link>https://news.example/{i}-{title[:9]}</link>"
        f"<description>&lt;p&gt;About {title}.&lt;/p&gt;</description>"
        f"<pubDate>{when}</pubDate></item>"
        for i, title in enumerate(titles)
    )
    return f'<?xml version="1.0"?><rss version="2.0"><channel>{items}</channel></rss>'


async def no_model() -> list[Model]:
    return []


class Web:
    """The internet of these tests: what each address answers, and who asked."""

    def __init__(self) -> None:
        self.pages: dict[str, httpx2.Response | Exception] = {}
        self.asked: list[httpx2.Request] = []

    def answer(self, request: httpx2.Request) -> httpx2.Response:
        self.asked.append(request)
        page = self.pages.get(request.url.host, httpx2.Response(404))
        if isinstance(page, Exception):
            raise page
        return page


@pytest.fixture
def web(monkeypatch: pytest.MonkeyPatch) -> Web:
    internet = Web()
    internet.pages = {
        "one.example": httpx2.Response(200, text=feed("Adobe adds a switch to Photoshop")),
        "two.example": httpx2.Response(200, text=feed("Adobe Photoshop gets an AI switch")),
        "three.example": httpx2.Response(200, text=feed("Banco Central muda o Pix")),
    }

    def through_the_fake_web(*arguments: object, **_: object):
        return read_all(*arguments, transport=httpx2.MockTransport(internet.answer))  # pyright: ignore

    read_all = feeds.read_all

    async def read_in_the_fake_web(stories: list[Story]) -> dict[str, str]:
        return await words_of(stories, httpx2.MockTransport(internet.answer))

    words_of = articles.words_of
    monkeypatch.setattr(newsroom, "read_all", through_the_fake_web)
    monkeypatch.setattr(newsroom, "words_of", read_in_the_fake_web)
    return internet


@pytest.fixture
def room(web: Web, tmp_path: Path):
    store = Store(tmp_path / "wink.db")
    yield Newsroom(store, SOURCES, READER, no_model)
    store.close()


def test_a_flight_brings_the_topics(room: Newsroom):
    asyncio.run(room.fly())

    today = room.today()
    assert today.wink == "back"
    assert (today.visited, today.sites, today.read) == (3, 3, 3)
    assert {topic.title for topic in today.topics} >= {"Banco Central muda o Pix"}


def test_one_site_down_does_not_stop_the_others(room: Newsroom, web: Web):
    web.pages["one.example"] = httpx2.ConnectTimeout("too slow")
    web.pages["two.example"] = httpx2.Response(500)

    asyncio.run(room.fly())

    assert room.today().visited == 3
    assert [topic.title for topic in room.today().topics] == ["Banco Central muda o Pix"]


def test_asks_only_for_what_changed(room: Newsroom, web: Web):
    page = httpx2.Response(200, text=feed("Adobe adds a switch"), headers={"ETag": '"v1"'})
    web.pages["one.example"] = page
    asyncio.run(room.fly())
    web.pages["one.example"] = httpx2.Response(304)
    web.asked.clear()

    asyncio.run(room.fly())

    (again,) = [request for request in web.asked if request.url.host == "one.example"]
    assert again.headers["If-None-Match"] == '"v1"'
    assert "Adobe adds a switch" in {topic.title for topic in room.today().topics}


def test_sites_learn_nothing_about_the_reader(room: Newsroom, web: Web):
    asyncio.run(room.fly())

    for request in web.asked:
        assert request.headers["User-Agent"].startswith("Wink/")
        assert "Cookie" not in request.headers
        assert "Referer" not in request.headers


def test_the_day_is_there_when_wink_opens_again(web: Web, tmp_path: Path):
    for expected in ("out", "kept"):
        store = Store(tmp_path / "wink.db")
        room = Newsroom(store, SOURCES, READER, no_model)
        if expected == "out":
            asyncio.run(room.fly())
        else:
            room.prepare()
            assert room.today().topics
        store.close()


def test_old_stories_are_forgotten(room: Newsroom, web: Web):
    web.pages["one.example"] = httpx2.Response(
        200, text=feed("Old news", hours=KEEP.total_seconds() / 3600 + 1)
    )

    asyncio.run(room.fly())

    assert "Old news" not in {topic.title for topic in room.today().topics}


def test_interest_is_kept_after_the_next_flight(room: Newsroom):
    asyncio.run(room.fly())
    topic = room.today().topics[0]

    assert room.say(topic.id, True)
    asyncio.run(room.fly())

    assert {t.id: t.interested for t in room.today().topics}[topic.id] is True
    assert room.say(topic.id, None)
    assert not room.say("nothing", True)


def test_the_interface_can_read_the_day_and_answer(room: Newsroom, tmp_path: Path):
    asyncio.run(room.fly())
    api = TestClient(create_app(tmp_path / "none", room), base_url="http://localhost")

    topic = api.get("/api/day").json()["topics"][0]
    said = api.put(f"/api/topics/{topic['id']}/interest", json={"interested": True})
    missing = api.put("/api/topics/nothing/interest", json={"interested": True})

    assert said.status_code == 204
    assert missing.status_code == 404
    assert api.get("/api/day").json()["topics"][0]["interested"] is True
    assert api.post("/api/flights").status_code == 202


def test_the_list_of_sites_is_sound():
    sites = technology()

    assert len({site.id for site in sites}) == len(sites) > 50
    assert {site.language for site in sites} >= {"en", "pt", "es", "fr", "de", "ja", "zh"}
    assert all(len(site.country) == 2 for site in sites)
    assert {site.country for site in sites if site.language != "en"} <= set(COUNTRIES)
    assert all(site.feed.startswith("https://") for site in sites)


class FakeModel(Model):
    """Answers at once, in the shape that was asked."""

    asked: ClassVar[list[str]] = []
    says: ClassVar[str] = "Adobe added a switch to Photoshop and told everyone about it."

    async def fill(
        self, system: str, request: str, form: dict[str, Any], longest: int
    ) -> dict[str, Any]:
        self.asked.append(request)
        return self.filled(form)

    def filled(self, form: dict[str, Any]) -> dict[str, Any]:
        return {
            name: self.filled(field)
            if field["type"] == "object"
            else field.get("enum", [self.says])[0]
            for name, field in form["properties"].items()
        }

    async def wake(self) -> None:
        """Always awake."""


@pytest.fixture
def writing_room(web: Web, tmp_path: Path):
    FakeModel.asked.clear()

    async def a_model() -> list[Model]:
        return [FakeModel("fake")]

    store = Store(tmp_path / "wink.db")
    yield Newsroom(store, SOURCES[:2], READER, a_model)
    store.close()


async def fly_and_write(room: Newsroom) -> None:
    await room.fly()
    await room.writing_is_done()


def test_tells_every_topic(writing_room: Newsroom):
    asyncio.run(fly_and_write(writing_room))

    today = writing_room.today()
    assert not any(topic.pending for topic in today.topics)
    assert today.told == today.to_tell == len(today.topics)
    assert all(topic.text == [FakeModel.says] * 2 for topic in today.topics)
    assert all(topic.tellings for topic in today.topics)


def test_tells_a_topic_only_once(writing_room: Newsroom):
    asyncio.run(fly_and_write(writing_room))
    told = len(FakeModel.asked)

    asyncio.run(fly_and_write(writing_room))

    assert writing_room.today().topics[0].text
    assert FakeModel.asked[told:] == []


def test_without_a_model_the_sites_speak_for_themselves(room: Newsroom):
    asyncio.run(room.fly())

    today = room.today()
    assert today.summary == []
    assert all(topic.title and topic.text == [] for topic in today.topics)


def test_what_the_model_makes_up_is_not_shown(
    writing_room: Newsroom, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(FakeModel, "says", "Adobe paid 900 million for the Moonbase company.")

    asyncio.run(fly_and_write(writing_room))

    assert all(topic.text == [] for topic in writing_room.today().topics)


class StuckModel(FakeModel):
    """Another program took the graphics card."""

    async def fill(
        self, system: str, request: str, form: dict[str, Any], longest: int
    ) -> dict[str, Any]:
        await asyncio.sleep(60)
        raise AssertionError("nobody should wait this long")


def test_a_model_that_gets_stuck_gives_way_to_a_lighter_one(
    web: Web, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    async def both() -> list[Model]:
        return [StuckModel("large"), FakeModel("small")]

    monkeypatch.setattr(newsroom, "TOO_SLOW", 0.05)
    store = Store(tmp_path / "wink.db")
    room = Newsroom(store, SOURCES[:2], READER, both)

    asyncio.run(fly_and_write(room))

    assert room.today().topics[0].text
    store.close()


def test_comes_back_with_the_day_before_every_page_is_told(
    web: Web, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    titles = ("Adobe adds a switch", "Samsung folds a tablet", "Netflix raises prices")
    web.pages["one.example"] = httpx2.Response(200, text=feed(*titles))
    web.pages["two.example"] = httpx2.Response(404)
    monkeypatch.setattr(FakeModel, "says", "It happened.")

    class SlowWithPages(FakeModel):
        async def fill(self, *request: Any, **options: Any) -> dict[str, Any]:
            if "title" in request[2]["properties"]:
                await may_write.wait()
            return await super().fill(*request, **options)

    async def a_model() -> list[Model]:
        return [SlowWithPages("fake")]

    async def both() -> None:
        await room.fly()
        today = room.today()
        assert len(today.summary) == 2
        assert today.summary[1] == "**It happened.** It happened."
        assert [topic.pending for topic in today.topics] == [True] * 3
        may_write.set()
        await room.writing_is_done()
        assert [topic.pending for topic in room.today().topics] == [False] * 3

    store = Store(tmp_path / "wink.db")
    room = Newsroom(store, SOURCES[:2], READER, a_model)
    may_write = asyncio.Event()
    asyncio.run(both())
    store.close()


def test_is_waking_until_it_knows_what_it_has(room: Newsroom):
    assert room.today().wink == "waking"
    asyncio.run(room.fly())
    assert room.today().wink == "back"


def test_tells_the_day_again_when_other_topics_matter(
    web: Web, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    titles = ("Adobe adds a switch", "Samsung folds a tablet", "Netflix raises prices")
    web.pages["one.example"] = httpx2.Response(200, text=feed(*titles))
    web.pages["two.example"] = httpx2.Response(404)
    monkeypatch.setattr(FakeModel, "says", "It happened.")
    FakeModel.asked.clear()

    async def a_model() -> list[Model]:
        return [FakeModel("fake")]

    store = Store(tmp_path / "wink.db")
    room = Newsroom(store, SOURCES[:2], READER, a_model)
    asyncio.run(fly_and_write(room))
    told = len(FakeModel.asked)
    asyncio.run(fly_and_write(room))
    assert len(FakeModel.asked) == told  # nothing changed

    room.say(room.today().topics[0].id, interested=False)
    asyncio.run(fly_and_write(room))
    assert len(FakeModel.asked) == told + 1
    store.close()


JAPANESE = Source("four", "四", "ja", "https://four.example/feed", "JP")


def test_what_nobody_tells_in_a_known_language_waits_for_wink(web: Web, tmp_path: Path):
    web.pages["four.example"] = httpx2.Response(200, text=feed("海賊版サイトが閉鎖"))

    async def a_model() -> list[Model]:
        return [FakeModel("fake")]

    store = Store(tmp_path / "wink.db")
    silent = Newsroom(store, [*SOURCES, JAPANESE], READER, no_model)
    asyncio.run(fly_and_write(silent))
    assert len(silent.today().topics) == 2
    assert silent.today().countries == 4

    told = Newsroom(store, [*SOURCES, JAPANESE], READER, a_model)
    FakeModel.says, before = "It closed for good, and nobody was told about it.", FakeModel.says
    asyncio.run(fly_and_write(told))
    FakeModel.says = before
    assert len(told.today().topics) == 3
    assert {topic.language for topic in told.today().topics} == {"en"}
    store.close()


def test_says_which_site_stopped_answering(
    room: Newsroom, web: Web, monkeypatch: pytest.MonkeyPatch
):
    asyncio.run(room.fly())
    web.pages["one.example"] = httpx2.Response(500)
    monkeypatch.setattr(newsroom, "SILENT", timedelta())

    for _ in range(SILENT_AFTER - 1):
        asyncio.run(room.fly())
    assert room.today().silent == []
    asyncio.run(room.fly())
    assert room.today().silent == ["One"]

    web.pages["one.example"] = httpx2.Response(200, text=feed("Adobe is back"))
    asyncio.run(room.fly())
    assert room.today().silent == []


def test_being_offline_is_not_the_fault_of_the_sites(
    room: Newsroom, web: Web, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(newsroom, "SILENT", timedelta())
    web.pages.clear()
    for host in ("one", "two", "three"):
        web.pages[f"{host}.example"] = httpx2.ConnectError("no network")

    for _ in range(SILENT_AFTER + 1):
        asyncio.run(room.fly())

    assert not room.today().online
    assert room.today().silent == []


def test_ordinary_words_are_never_names():
    said = "The income of Google grew, and income matters. Google pays a tax on income. Google!"
    words = ordinary_words([Story("x", "a", "en", "", said, datetime.now(UTC))])

    assert "income" in words
    assert "google" not in words


def test_code_inside_a_story_is_never_read_as_words():
    text = feeds.plain("<p>Lumen</p><script>alert('no')</script><style>p {}</style> won.")

    assert text == "Lumen won."


async def work_a_little(room: Newsroom) -> None:
    work = asyncio.create_task(room.work())
    await asyncio.sleep(0.3)
    work.cancel()


def test_waits_for_a_good_moment_to_go_out(web: Web, tmp_path: Path):
    store = Store(tmp_path / "wink.db")
    busy = Newsroom(store, SOURCES, READER, no_model, is_a_bad_moment=lambda: True)
    asyncio.run(work_a_little(busy))
    assert web.asked == []

    free = Newsroom(store, SOURCES, READER, no_model)
    asyncio.run(work_a_little(free))
    assert len(web.asked) == len(SOURCES)
    store.close()


def test_a_failed_trip_keeps_the_day_it_had(room: Newsroom, web: Web):
    asyncio.run(room.fly())
    before = room.today()
    for host in ("one", "two", "three"):
        web.pages[f"{host}.example"] = httpx2.ConnectError("no network")

    asyncio.run(room.fly())

    assert not room.today().online
    assert room.today().updated == before.updated
    assert room.today().topics == before.topics


def test_remembers_what_the_reader_decided(tmp_path: Path):
    store = Store(tmp_path / "wink.db")
    assert store.choice("start") is None
    store.choose("start", "no")
    store.close()

    again = Store(tmp_path / "wink.db")
    assert again.choice("start") == "no"
    again.close()


STORIES = {
    "Norvia bans phones in schools": "Norvia voted to ban phones from all its schools.",
    "Norvia proíbe celulares nas escolas": "Norvia voted to ban phones from its schools.",
    "Lumen promises updates": "Lumen will update the software of its devices for longer.",
    "Tessel shows a battery": "The battery of Tessel charges in four minutes.",
    "Harbor cranes learn": "A controller keeps the Harbor cranes at work in the wind.",
    "Towns share a computer": "Eleven towns run their services on one machine.",
    "Pocketwave radio returns": "The yellow Pocketwave is back after thirty years.",
    "Oakbridge lends robots": "Readers of Oakbridge can borrow a robot for a week.",
    "Ocean map reaches halfway": "Volunteers mapped the floor of one more ocean.",
    "Birds learn new songs": "Researchers heard sparrows copy a tune from a train.",
}


class Teller(FakeModel):
    """Tells each story of STORIES in its own words, always in English."""

    async def fill(
        self, system: str, request: str, form: dict[str, Any], longest: int
    ) -> dict[str, Any]:
        said = [text for title, text in STORIES.items() if title in request]
        answers = dict[str, Any]()
        for name, field in form["properties"].items():
            if "kind" in field.get("properties", {}):
                answers[name] = self.filled(field)
            elif field["type"] == "object":
                part = request.split(f"STORY {name.split('_')[1]}\n")[1].split("\n\n")[0]
                (told,) = [text for title, text in STORIES.items() if title in part]
                answers[name] = {"news": told, "more": told}
            else:
                answers[name] = field.get("enum", [said[0]])[0]
        return answers


def test_the_summary_tells_each_thing_once_and_fills_the_gap(
    web: Web, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    web.pages = {"one.example": httpx2.Response(200, text=feed(*STORIES))}
    monkeypatch.setattr(newsroom, "FIRST_PAGE", 8)

    async def a_model() -> list[Model]:
        return [Teller("fake")]

    store = Store(tmp_path / "wink.db")
    room = Newsroom(store, SOURCES[:1], READER, a_model)
    asyncio.run(fly_and_write(room))

    summary = " ".join(room.today().summary)
    assert summary.count("**Norvia") == 1
    assert summary.count("**") == 2 * 8
    assert len(room.today().topics) == len(STORIES) - 1

    again = Newsroom(store, SOURCES[:1], READER, a_model)
    again.prepare()
    assert len(again.today().topics) == len(STORIES) - 1  # it is remembered
    assert again.today().summary == room.today().summary
    store.close()


class Subjects(FakeModel):
    """Knows what each title is about, and tells the rest as the others do."""

    async def fill(
        self, system: str, request: str, form: dict[str, Any], longest: int
    ) -> dict[str, Any]:
        answers = await super().fill(system, request, form, longest)
        for line in request.splitlines():
            if line.startswith("TOPIC "):
                number, title = line.removeprefix("TOPIC ").split(": ", 1)
                about = "cars" if "car" in title else "games" if "game" in title else "apps"
                answers[f"topic_{number}"] = {"kind": "business", "about": about}
        return answers


def test_the_answers_of_one_day_change_the_next(web: Web, tmp_path: Path):
    async def a_model() -> list[Model]:
        return [Subjects("fake")]

    def opens_with(room: Newsroom) -> str:
        asyncio.run(fly_and_write(room))
        return room.today().topics[0].tellings[0].title

    today = ("Tessel electric car", "Pocketwave yellow game", "Lumen cooking app")
    tomorrow = ("Garden puzzle game", "Harbor small car", "Violin teacher app")
    web.pages = {"one.example": httpx2.Response(200, text=feed(*today))}
    store = Store(tmp_path / "wink.db")
    room = Newsroom(store, SOURCES[:1], READER, a_model)
    opens_with(room)
    for topic in list(room.today().topics):
        title = topic.tellings[0].title
        if "app" not in title:
            room.say(topic.id, "car" in title)

    web.pages = {"one.example": httpx2.Response(200, text=feed(*tomorrow, hours=0.5))}
    assert opens_with(Newsroom(store, SOURCES[:1], READER, a_model)) == "Harbor small car"
    stranger = Newsroom(Store(":memory:"), SOURCES[:1], READER, a_model)
    assert opens_with(stranger) == "Garden puzzle game"

    later = Newsroom(store, SOURCES[:1], READER, a_model)
    later.prepare()
    why = {topic.tellings[0].title: topic.why for topic in later.today().topics}
    assert why["Harbor small car"] == ["subject:cars"]
    assert why["Garden puzzle game"] == why["Violin teacher app"] == []
    store.close()


def test_taking_an_answer_back_unlearns_it(writing_room: Newsroom, tmp_path: Path):
    asyncio.run(fly_and_write(writing_room))
    topic = writing_room.today().topics[0]

    writing_room.say(topic.id, True)
    assert writing_room.taste().of("subject:ai") > 0
    writing_room.say(topic.id, None)
    assert writing_room.taste().of("subject:ai") == 0


def test_a_new_version_tells_again_but_remembers_the_reader(tmp_path: Path):
    old = Store(tmp_path / "wink.db")
    old.keep_writing("a", 3, "{}")
    old.learn("a", True, ["subject:ai"])
    old.correct("subject:phones", -1)
    old.choose("start", "no")
    with sqlite3.connect(tmp_path / "wink.db") as base:
        base.execute("PRAGMA user_version = 1")
    old.close()

    new = Store(tmp_path / "wink.db")
    assert new.writings() == {}
    assert [lesson.traits for lesson in new.lessons()] == [("subject:ai",)]
    assert new.corrections() == {"subject:phones": -1}
    assert new.choice("start") == "no"
    new.close()
