import asyncio
import re
from datetime import UTC, datetime
from typing import Any

from evaluation.choice import Event, GoldenDay, choose, golden_days, score
from evaluation.faithfulness import Assignment, Said, judge

from wink.news.model import Model
from wink.news.newsroom import technology
from wink.news.story import Story
from wink.news.topics import Topic
from wink.news.writer import Account

NOW = datetime(2026, 12, 16, 21, tzinfo=UTC)


def topic(*titles: str) -> Topic:
    return Topic(tuple(Story(title, title, "en", title, "", NOW) for title in titles))


def event(name: str, weight: int) -> Event:
    return Event(name, weight, name, re.compile(name, re.I))


def test_the_choice_counts_what_mattered_what_is_repeated_and_what_is_mixed():
    golden = GoldenDay("a day", NOW, [], [event("law", 3), event("phone", 1)])
    topics = [topic("the law", "a law", "a cat"), topic("phone"), topic("phone again")]

    choice = score(golden, topics)

    assert choice.covered == 1
    assert choice.repeated == 1
    assert round(choice.pure, 2) == round((2 / 3 + 1 + 1) / 3, 2)
    assert choice.missed == []
    assert score(golden, topics[1:]).missed == ["law"]


def test_the_golden_days_are_sound():
    sites = {site.id for site in technology()}
    for golden in golden_days():
        assert len(golden.stories) > 1000
        assert sum(event.weight == 3 for event in golden.events) >= 7
        assert {story.source for story in golden.stories} <= sites


def test_wink_does_not_choose_worse_than_before():
    """Without a model and from titles alone, so it never changes by itself."""
    for golden in golden_days():
        assert score(golden, asyncio.run(choose(golden))).covered >= 0.2


class Judge(Model):
    async def fill(
        self, system: str, request: str, form: dict[str, Any], longest: int
    ) -> dict[str, Any]:
        if "sources_say" in form["properties"]:
            return {"sources_say": "Lumen pays Ana."}
        sentences = re.findall(r"^SENTENCE (\d+): (.*)", request, re.M)
        return {f"sentence_{i}": "Ana pays" not in text for i, text in sentences}


def test_the_judge_reads_each_sentence_next_to_its_own_topic():
    lumen = Assignment("day", "lumen", [Account("Wire", "Lumen", "Lumen pays Ana.")])
    said = [Said("day", "lumen", "page", text) for text in ("Lumen pays Ana.", "Ana pays.")]

    verdicts = asyncio.run(judge(Judge("judge"), [lumen], said))

    assert verdicts == [(True, ""), (False, "Lumen pays Ana.")]
