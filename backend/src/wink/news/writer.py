"""Tells in Wink's words what several sites report, and nothing they do not."""

import re
import unicodedata
from collections.abc import Sequence
from typing import Any

from pydantic import BaseModel

from wink.news.model import Model, NoAnswer

SOURCE_WORDS = 330  # of each site: the facts come first in a news story
TRIES = 2
SHORTEST = 34  # words of the first paragraph: less than this says too little on a page

VOICE = """\
You are Wink, a carrier pigeon who read the news and tells it to a curious friend who does \
not work in technology.
- Use only facts written in the sources. Never add facts, numbers, guesses or opinions.
- Keep straight who did what, to whom and with what. A flaw found with a tool is not a \
flaw in the tool.
- If a source says something is reported, rumored or claimed, say who says it.
- Write connected, flowing prose in plain English. No lists, no headings, no exclamation \
marks, no greetings, no hype.
- Explain a technical term in a few words the first time, or do without it.
- Never write about the articles or the sources themselves.
- When a source is in Portuguese, tell it in natural English. "Sancionar uma lei" is to sign \
a law."""


def _text(description: str) -> dict[str, Any]:
    return {"type": "string", "description": description}


def _form(**fields: dict[str, Any]) -> dict[str, Any]:
    return {"type": "object", "properties": fields, "required": list(fields)}


class Writing(BaseModel):
    """A topic told by Wink. The first paragraph stands on its own, on the page."""

    title: str
    text: list[str]


TOPIC = _form(
    title=_text("what happened, in 6 to 10 words"),
    happened=_text("a paragraph of 45 to 60 words that stands on its own"),
    context=_text("a paragraph of 50 to 70 words"),
    ahead=_text("a paragraph of 35 to 55 words"),
)
DAY = _form(
    first=_text("a paragraph of 50 to 65 words"),
    second=_text("a paragraph of 45 to 60 words"),
)


async def tell_topic(model: Model, sources: Sequence[tuple[str, str, str]]) -> Writing:
    """`sources` are (site, title, text)."""
    material = "\n\n".join(
        f"SOURCE {i}: {site}\n{title}\n{' '.join(text.split()[:SOURCE_WORDS])}"
        for i, (site, title, text) in enumerate(sources, 1)
    )
    request = f"""{material}

Tell this story in three paragraphs that read as one text. Each paragraph goes on from the \
one before and never repeats it.
title: what happened, as a plain statement of 6 to 10 words. Only if the sources themselves \
say "reportedly", or that it is a rumor, the title says so too.
happened: 45 to 60 words. Who did what, when, how much. Someone who reads only this paragraph \
must understand the story.
context: 50 to 70 words. Why it happened, and what the people involved say about it.
ahead: 35 to 55 words. What it changes for ordinary people, and what comes next if the \
sources say it."""

    best: Writing | None = None
    for _ in range(TRIES):
        answer = await model.fill(VOICE, request, TOPIC, longest=600)
        writing = Writing(
            title=_clean(answer["title"]).rstrip("."),
            text=[_clean(answer[part]) for part in ("happened", "context", "ahead")],
        )
        if not all(writing.text) or invented(
            " ".join([writing.title, *writing.text]), material
        ):
            continue
        if len(writing.text[0].split()) >= SHORTEST:
            return writing
        best = writing
    if best:
        return best
    raise NoAnswer("The model kept adding things that are not in the sources")


async def tell_day(model: Model, topics: Sequence[Writing]) -> list[str]:
    """The whole day in two paragraphs, from what was already told of each topic."""
    material = "\n\n".join(
        f"{i}. {topic.title}. {topic.text[0]}" for i, topic in enumerate(topics, 1)
    )
    request = f"""These things happened in technology today, the most important first:

{material}

Tell your friend the day in two paragraphs of flowing prose, so that they know what is going \
on without reading anything else.
first: 50 to 65 words about the first 2 or 3, with the fact that makes each one matter.
second: 45 to 60 words about 3 or 4 of the others, moving naturally from one to the next.
Name the companies and people. Start directly with the news. Every sentence carries a fact: \
never comment on the day, on trends or on what these things show together."""

    for _ in range(TRIES):
        answer = await model.fill(VOICE, request, DAY, longest=420)
        text = [_clean(answer["first"]), _clean(answer["second"])]
        if all(text) and not invented(" ".join(text), material):
            return text
    raise NoAnswer("The model kept adding things that are not in the topics")


def _clean(text: str) -> str:
    """Without the reference marks and the markup small models like to add."""
    text = re.sub(
        r"\s*[\[(](?:source|sources)?\s*\d+(?:\s*,\s*\d+)*[\])]", "", text, flags=re.I
    )
    return re.sub(r"\s+", " ", text.replace("*", "")).strip()


NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
NAME = re.compile(r"(?<![.!?:\"“] )(?<!^)\b[A-Z][\w'’-]*[A-Za-z0-9]")


def invented(told: str, material: str) -> list[str]:
    """Numbers and names that were told but are nowhere in the material."""
    known = _plain(material)
    numbers = {_digits(n) for n in NUMBER.findall(material)}
    strange = [n for n in NUMBER.findall(told) if _digits(n) not in numbers]
    for name in NAME.findall(told):
        stem = _plain(re.sub(r"['’]s?$", "", name))
        if stem not in known and stem.rstrip("s") not in known and stem not in USUAL:
            strange.append(name)
    return strange


# Capitalized by English itself, not names someone could make up.
USUAL = frozenset(
    """i american americans european british chinese brazilian indian english us u.s uk eu ai
    january february march april may june july august september october november december
    monday tuesday wednesday thursday friday saturday sunday internet""".split()
)


def _digits(number: str) -> str:
    return re.sub(r"[.,]0*$", "", number).replace(",", "")


def _plain(text: str) -> str:
    letters = unicodedata.normalize("NFKD", text.lower().replace("’", "'"))
    return "".join(c for c in letters if not unicodedata.combining(c))
