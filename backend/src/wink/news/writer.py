"""Tells in Wink's words what several sites report, and nothing they do not."""

import re
import unicodedata
from collections.abc import Sequence
from typing import Any

from pydantic import BaseModel

from wink.news.model import Model, NoAnswer

SOURCE_WORDS = 330  # of each site: the facts come first in a news story
DAY_SOURCES = 2  # of each topic, for the summary of the day
DAY_WORDS = 170  # with fewer, small models mix up who did what
ENOUGH_OF_THE_DAY = 0.75  # of the topics. One that went wrong is left to its page
TRIES = 2
UNCONFIRMED = " (not confirmed: say that it is reported, and by whom)"
SHORTEST = 34  # words of the first paragraph: less than this says too little on a page

VOICE = """\
You are Wink, a carrier pigeon who read the news and tells it to a curious friend who does \
not work in technology.
- Use only facts written in the sources. Never add facts, numbers, guesses or opinions.
- Keep straight who did what, to whom and with what.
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


STORY = _form(
    news=_text("one short sentence of 6 to 12 words"),
    more=_text("2 sentences, 22 to 32 words in all"),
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
title: what happened, as a plain statement of 6 to 10 words, in sentence case. Only if the \
sources themselves say "reportedly", or that it is a rumor, the title says so too.
happened: 45 to 60 words. Who did what, when, how much. Someone who reads only this \
paragraph must understand the story.
context: 50 to 70 words. Why it happened, and what the people involved say about it.
ahead: 35 to 55 words. What it changes for ordinary people, and what comes next if the \
sources say it."""

    best: Writing | None = None
    for _ in range(TRIES):
        answer = await model.fill(VOICE, request, TOPIC, longest=600)
        writing = Writing(
            title=_initials(_clean(answer["title"]).rstrip("."), material),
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


async def tell_day(model: Model, topics: Sequence[Sequence[tuple[str, str, str]]]) -> list[str]:
    """Everything important in running text, to be taken in at a glance.

    `topics` are the sources of each topic, the biggest first. Each one starts with a short
    sentence between double asterisks: the news itself. The rest goes on from there.
    """
    told: dict[int, str] = {}
    for _ in range(TRIES):  # the second time, only what went wrong
        missing = [i for i in range(len(topics)) if i not in told]
        if missing:
            stories = await _tell_stories(model, [topics[i] for i in missing])
            told |= {i: story for i, story in zip(missing, stories, strict=True) if story}
    if len(told) < len(topics) * ENOUGH_OF_THE_DAY:
        raise NoAnswer("The model kept adding things that are not in the stories")
    stories = [told[i] for i in sorted(told)]
    return [" ".join(stories[i : i + 2]) for i in range(0, len(stories), 2)]


async def _tell_stories(
    model: Model, topics: Sequence[Sequence[tuple[str, str, str]]]
) -> list[str]:
    """Each topic in a few sentences. Empty when what came back cannot be trusted."""
    material = "\n\n".join(
        f"STORY {i}{UNCONFIRMED if _unconfirmed(sources) else ''}\n"
        + "\n".join(_opening(source) for source in sources[:DAY_SOURCES])
        for i, sources in enumerate(topics, 1)
    )
    form = _form(**{f"story_{i}": STORY for i in range(1, len(topics) + 1)})
    request = f"""{material}

These are the most important stories in technology today. Tell your friend all of them, so \
that a glance is enough to know what happened. For each story:
news: the title of the story in your own words, one complete sentence of 6 to 12 words. It \
keeps the exact meaning of the title: who did what, to whom, with what.
more: 2 sentences, 22 to 32 words in all, that go on from there with what matters most: \
where, when, how much, why, or what changes for people. They never repeat the first one.
They will be read one after the other as running text. Every sentence carries a fact. Never \
comment on the day or on trends."""

    answer = await model.fill(VOICE, request, form, longest=130 * len(topics))
    stories: list[str] = []
    for name, sources in zip(form["properties"], topics, strict=True):
        news, more = (_sentence(_clean(answer[name][part])) for part in ("news", "more"))
        unfair = _unconfirmed(sources) and not SAYS_WHO.search(news)
        wrong = unfair or not news or invented(f"{news} {more}", material)
        stories.append("" if wrong else f"**{news}** {more}".strip())
    return stories


def _sentence(text: str) -> str:
    return f"{text[:1].upper()}{text[1:].rstrip('.')}." if text else ""


# What the sites themselves do not state as a fact, and how to own up to it.
HEARSAY = re.compile(
    r"\b(reportedly|allegedly|rumou?r(s|ed)?|leak(s|ed)?|sources say|suposta\w*|rumor(es)?)\b",
    re.I,
)
SAYS_WHO = re.compile(
    r"\b(report\w*|alleg\w*|rumou?r\w*|leak\w*|accord\w*|claim\w*|sources|sa(y|ys|id))\b", re.I
)


def _unconfirmed(sources: Sequence[tuple[str, str, str]]) -> bool:
    return any(HEARSAY.search(title) for _, title, _ in sources)


def _opening(source: tuple[str, str, str]) -> str:
    site, title, text = source
    return f"{site}: {title}. {' '.join(text.split()[:DAY_WORDS])}"


def _clean(text: str) -> str:
    """Without the reference marks and the markup small models like to add."""
    text = re.sub(
        r"\s*[\[(](?:source|sources)?\s*\d+(?:\s*,\s*\d+)*[\])]", "", text, flags=re.I
    )
    return re.sub(r"\s+", " ", text.replace("*", "")).strip()


def _initials(title: str, material: str) -> str:
    """CEO and AI as the sources write them: in sentence case, small models lose them."""
    written = set(re.findall(r"\w+", material))

    def restore(word: re.Match[str]) -> str:
        lost = word[0] not in written and word[0].upper() in written
        return word[0].upper() if lost else word[0]

    return re.sub(r"\b\w{2,5}\b", restore, title)


NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
NAME = re.compile(r"(?<![.!?:\"“] )(?<!^)\b[A-Z][\w'’-]*[A-Za-z0-9]")


def invented(told: str, material: str) -> list[str]:
    """Numbers and names that were told but are nowhere in the material."""
    known = _plain(material)
    told = told.replace("*", "")
    numbers = {_digits(n) for n in NUMBER.findall(material)}
    strange = [n for n in NUMBER.findall(told) if _digits(n) not in numbers]
    for name in NAME.findall(told):
        stem = _plain(re.sub(r"['’]s?$", "", name))
        usual = stem in USUAL or stem in TRANSLATED or stem.rstrip("s") in TRANSLATED
        if not usual and stem not in known and stem.rstrip("s") not in known:
            strange.append(name)
    return strange


# Capitalized by English itself, not names someone could make up.
USUAL = frozenset(
    """a an and at by for from he his her i if in it its of on or she that the their these they
    this to when while with american americans european british chinese brazil brazilian
    indian english us u.s uk eu ai january february march april may june july august
    september october november december monday tuesday wednesday thursday friday saturday
    sunday internet""".split()
)
# The names of institutions and laws, which translate. A Portuguese source says "Câmara dos
# Deputados", and the Chamber of Deputies is nobody's invention.
TRANSLATED = frozenset(
    """act administrative agency article attorney authority bank bill cabinet central chamber
    civil code commerce commission committee constitution contribution council court data
    decree defense department deputies deputy digital domain economic economy education
    electoral energy federal finance fund general government health house industry institute
    intervention justice law legal minister ministry national office police president profit
    program prosecutor protection public regulatory republic revenue secretary security
    senate senator service social state superior supreme tax telecommunications trade
    treasury tribunal union workers""".split()
)


def _digits(number: str) -> str:
    return re.sub(r"[.,]0*$", "", number).replace(",", "")


def _plain(text: str) -> str:
    letters = unicodedata.normalize("NFKD", text.lower().replace("’", "'"))
    return "".join(c for c in letters if not unicodedata.combining(c))
