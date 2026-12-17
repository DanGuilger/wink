import asyncio
from datetime import UTC, datetime
from typing import Any

from wink.news.kinds import AT_ONCE, KINDS, Sorted, matters, sort
from wink.news.model import Model, NoAnswer
from wink.news.story import Story
from wink.news.topics import Topic

LAW = Sorted("law_or_government", "cars")
NOW = datetime(2026, 12, 16, 18, tzinfo=UTC)


def topic(title: str, language: str = "en") -> Topic:
    return Topic((Story(title, "a", language, title, "", NOW),))


class Sorter(Model):
    """Sees a law wherever it reads the word, and gets lost with lighthouses."""

    async def fill(
        self, system: str, request: str, form: dict[str, Any], longest: int
    ) -> dict[str, Any]:
        if "lighthouse" in request:
            raise NoAnswer("lost")
        lines = request.split("\n\n")[0].splitlines()
        kinds = [
            {"kind": "law_or_government" if "law" in line else "nonsense", "about": "cars"}
            for line in lines
        ]
        return dict(zip(form["properties"], kinds, strict=True))


def test_each_topic_gets_a_kind_that_exists_or_none():
    found = asyncio.run(sort(Sorter("fake"), [topic("A law passes"), topic("A phone")]))

    assert found == [LAW, None]


def test_a_question_without_an_answer_does_not_lose_the_others():
    topics = [topic(f"law {i}") for i in range(AT_ONCE)] + [topic("lighthouse")]

    found = asyncio.run(sort(Sorter("fake"), topics))

    assert found == [LAW] * AT_ONCE + [None]


def test_a_law_matters_more_than_a_beta_and_an_unknown_kind_changes_nothing():
    assert matters("law_or_government") > matters(None) == 1 > matters("small_update")
    assert all(weight > 0 for _, weight in KINDS.values())
