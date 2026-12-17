"""How faithful Wink is: the share of its sentences that are really in their sources.

Wink tells a fixed list of topics from fixed sites, and another model reads each sentence
next to those sources. The judge is wrong sometimes too. How often, against a person, is in
docs/evaluation.md.
"""

import json
from collections.abc import Sequence
from contextlib import suppress
from dataclasses import dataclass
from typing import Any

from evaluation.choice import DAYS, golden_days
from wink.news import writer
from wink.news.articles import words_of
from wink.news.model import Model, NoAnswer
from wink.news.newsroom import FIRST_PAGE, ordinary_words, technology
from wink.news.sentences import END
from wink.news.story import Story
from wink.news.writer import CHECK, Account

SOURCE_WORDS = 450  # of each site, for the judge: a little more than Wink reads


@dataclass(frozen=True)
class Assignment:
    """A topic to tell, and what its sites say."""

    day: str
    event: str
    accounts: list[Account]


@dataclass(frozen=True)
class Said:
    """A sentence of Wink, and where it is: on the page of the topic or in the summary."""

    day: str
    event: str
    place: str
    text: str


async def assignments(texts: dict[str, dict[str, str]]) -> list[Assignment]:
    """The fixed topics. Texts that are not on this computer yet come from their sites."""
    here = {site.id: site for site in technology()}
    found: list[Assignment] = []
    for golden in golden_days():
        stories = {story.link: story for story in golden.stories}
        told = json.loads((DAYS / f"{golden.name}.json").read_text(encoding="utf-8"))["tell"]
        wanted = [stories[link] for topic in told for link in topic["links"]]
        missing = [story for story in wanted if "page" not in texts.get(story.link, {})]
        for link, text in (await words_of(missing)).items():
            texts.setdefault(link, {})["page"] = text
        for topic in told:
            accounts = [
                _account(stories[link], texts[link]["page"], here) for link in topic["links"]
            ]
            found.append(Assignment(golden.name, topic["event"], accounts))
    return found


def _account(story: Story, text: str, here: dict[str, Any]) -> Account:
    site = here[story.source]
    return Account(site.name, story.title, text, site.language, site.country)


async def tell(
    model: Model, topics: Sequence[Assignment], texts: dict[str, dict[str, str]]
) -> list[Said]:
    """Everything Wink would write about them."""
    said: list[Said] = []
    for name in sorted({topic.day for topic in topics}):
        today = [topic for topic in topics if topic.day == name]
        (golden,) = [day for day in golden_days() if day.name == name]
        ordinary = ordinary_words(
            [
                Story(
                    s.link, s.source, s.language, s.title, t["summary"], s.published, t["body"]
                )
                for s in golden.stories
                if "body" in (t := texts.get(s.link, {}))
            ]
        )
        for topic in today:
            try:
                writing = await writer.tell_topic(model, topic.accounts, ordinary)
            except NoAnswer:
                continue
            said += [
                Said(name, topic.event, "page", sentence)
                for part in (f"{writing.title}.", *writing.text)
                for sentence in END.split(part)
            ]
        for start in range(0, len(today), FIRST_PAGE):
            part = today[start : start + FIRST_PAGE]
            said += await _tell_summary(model, name, part, ordinary)
    return said


async def _tell_summary(
    model: Model, name: str, topics: Sequence[Assignment], ordinary: frozenset[str]
) -> list[Said]:
    try:
        told = await writer.tell_each(model, [topic.accounts for topic in topics], ordinary)
    except NoAnswer:
        return []
    return [
        Said(name, topics[i].event, "summary", sentence)
        for i, story in sorted(told.items())
        for sentence in END.split(story.replace("*", ""))
    ]


async def judge(
    model: Model, topics: Sequence[Assignment], said: Sequence[Said]
) -> list[tuple[bool, str]]:
    """Whether each sentence is supported, and why not."""
    verdicts: dict[int, tuple[bool, str]] = {}
    for topic in topics:
        mine = [
            i for i, one in enumerate(said) if (one.day, one.event) == (topic.day, topic.event)
        ]
        if mine:
            found = await _judge_topic(model, topic, [said[i].text for i in mine])
            verdicts |= dict(zip(mine, found, strict=True))
    return [verdicts[i] for i in range(len(said))]


async def _judge_topic(
    model: Model, topic: Assignment, sentences: Sequence[str]
) -> list[tuple[bool, str]]:
    material = "\n\n".join(
        f"SOURCE {i}: {one.site}\n{one.title}\n{' '.join(one.text.split()[:SOURCE_WORDS])}"
        for i, one in enumerate(topic.accounts, 1)
    )
    wrong = await writer.unsupported(model, material, sentences)
    return [
        (False, await _why(model, material, sentence)) if i in wrong else (True, "")
        for i, sentence in enumerate(sentences)
    ]


async def _why(model: Model, material: str, sentence: str) -> str:
    """For a person to see whether the judge is right."""
    form = {
        "type": "object",
        "properties": {"sources_say": {"type": "string"}},
        "required": ["sources_say"],
    }
    request = (
        f"{material}\n\nSENTENCE: {sentence}\n\n"
        "This sentence is not supported. In up to 25 words, what do the sources say instead?"
    )
    with suppress(NoAnswer):
        return str((await model.fill(CHECK, request, form, longest=200))["sources_say"])
    return "no explanation"
