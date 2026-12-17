"""Tells in Wink's words what several sites report, and nothing they do not."""

import re
import unicodedata
from collections.abc import Sequence
from contextlib import suppress
from typing import Any, NamedTuple

from pydantic import BaseModel

from wink.news.common_words import WITHOUT_SPACES
from wink.news.known_names import in_english
from wink.news.model import Model, NoAnswer
from wink.news.sentences import END

SOURCE_WORDS = 330  # of each site: the facts come first in a news story
DAY_SOURCES = 2  # of each topic, for the summary of the day
DAY_WORDS = 170  # with fewer, small models mix up who did what
TRIES = 2
UNCONFIRMED = " (not confirmed: say that it is reported, and by whom)"
CHECK_AT_ONCE = 8  # sentences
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
- Sources come in many languages. Tell them all in natural English, and keep the names of \
people, companies and products. When a name is written in another alphabet, use the one it is \
known by in English. "Sancionar uma lei" is to sign a law.
- Say in which country it happened when it is not obvious."""


CHECK = """\
You check sentences against news sources. A sentence is supported when everything it says is \
stated in the sources or follows directly from them. It is not supported when it changes who \
did what, to whom or with what, adds a fact, states as certain what the sources only report, \
or gives a wrong number, date, place or cause. Different wording is fine."""


class Account(NamedTuple):
    """What one site says about a topic."""

    site: str
    title: str
    text: str
    language: str = "en"
    country: str = ""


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


async def tell_topic(
    model: Model, sources: Sequence[Account], ordinary: frozenset[str] = frozenset()
) -> Writing:
    """`ordinary` are plain English words, which may translate a name in another language."""
    material = _material(sources)
    ordinary = ordinary if _translated(sources) else frozenset()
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
    fewest = 0
    for _ in range(TRIES):
        answer = await model.fill(VOICE, request, TOPIC, longest=600)
        text = [_whole(_clean(answer[part])) for part in ("happened", "context", "ahead")]
        title = _names(_clean(answer["title"]).rstrip("."), sources, material)
        writing = Writing(title=_with_amount(title, " ".join(text)), text=text)
        if not all(writing.text) or invented(
            ". ".join([writing.title, *writing.text]), material, ordinary
        ):
            continue
        found = [f"{writing.title}.", *END.split(" ".join(writing.text))]
        wrong = (
            await unsupported(model, material, found) if model.sees_its_mistakes else set[int]()
        )
        if not wrong and len(writing.text[0].split()) >= SHORTEST:
            return writing
        if best is None or len(wrong) < fewest:
            best, fewest = _without({found[i] for i in wrong}, writing), len(wrong)
    if best and best.title and best.text[0]:
        return best
    raise NoAnswer("The model kept adding things that are not in the sources")


def _without(wrong: set[str], writing: Writing) -> Writing:
    """What is left when the sentences nobody can vouch for are taken out."""
    title = "" if f"{writing.title}." in wrong else writing.title
    kept = [
        " ".join(sentence for sentence in END.split(part) if sentence not in wrong)
        for part in writing.text
    ]
    return Writing(title=title, text=[part for part in kept if part] or [""])


async def tell_each(
    model: Model,
    topics: Sequence[Sequence[Account]],
    ordinary: frozenset[str] = frozenset(),
) -> dict[int, str]:
    """Everything important, to be taken in at a glance: the stories that came out right.

    `topics` are the sources of each topic, and the answer is by their place. Each story
    starts with a short sentence between double asterisks: the news itself. The rest goes on
    from there.
    """
    told: dict[int, str] = {}
    for _ in range(TRIES):  # the second time, only what went wrong
        missing = [i for i in range(len(topics)) if i not in told]
        if missing:
            stories = await _tell_stories(model, [topics[i] for i in missing], ordinary)
            told |= {i: story for i, story in zip(missing, stories, strict=True) if story}
    return told


def paragraphs(stories: Sequence[str]) -> list[str]:
    """The stories one after the other, as running text."""
    return [" ".join(stories[i : i + 2]) for i in range(0, len(stories), 2)]


async def _tell_stories(
    model: Model, topics: Sequence[Sequence[Account]], ordinary: frozenset[str]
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
    stories: list[list[str]] = []  # each one as its sentences
    for name, sources in zip(form["properties"], topics, strict=True):
        news, more = (_sentence(_clean(answer[name][part])) for part in ("news", "more"))
        unfair = _unconfirmed(sources) and not SAYS_WHO.search(news)
        usual = ordinary if _translated(sources) else frozenset[str]()
        refused = unfair or not news or invented(f"{news} {more}", material, usual)
        stories.append([] if refused else [news, *END.split(more)])
    told: list[str] = []
    for sentences, sources in zip(stories, topics, strict=True):
        wrong: set[int] = set()
        if sentences and model.sees_its_mistakes:  # each with its own sources, or it gets lost
            wrong = await unsupported(model, _material(sources), sentences)
        kept = [sentence for i, sentence in enumerate(sentences) if i not in wrong]
        news = bool(kept) and 0 not in wrong
        told.append(f"**{kept[0]}** {' '.join(kept[1:])}".strip() if news else "")
    return told


def _material(sources: Sequence[Account]) -> str:
    return "\n\n".join(
        f"SOURCE {i}: {_site(source)}\n{source.title}\n" + _beginning(source, SOURCE_WORDS)
        for i, source in enumerate(sources, 1)
    )


async def unsupported(model: Model, material: str, sentences: Sequence[str]) -> set[int]:
    """The places of the sentences that the sources do not support, read once more.

    Small models write a swapped role now and then, and see it when asked about it alone.
    """
    wrong: set[int] = set()
    for start in range(0, len(sentences), CHECK_AT_ONCE):
        part = sentences[start : start + CHECK_AT_ONCE]
        names = [f"sentence_{i}" for i in range(1, len(part) + 1)]
        listed = "\n".join(f"SENTENCE {i}: {text}" for i, text in enumerate(part, 1))
        request = f"{material}\n\n{listed}\n\nFor each sentence, say whether it is supported."
        form = _form(**{name: {"type": "boolean"} for name in names})
        with suppress(NoAnswer):  # then there is only the check of names and numbers
            answer = await model.fill(CHECK, request, form, longest=20 * len(part) + 20)
            wrong |= {start + i for i, name in enumerate(names) if answer.get(name) is False}
    return wrong


def _whole(text: str) -> str:
    """Without the sentence a model left in the middle, which a quote can make it do."""
    if text.endswith((".", "!", "?", '"', "”")):
        return text
    return " ".join(END.split(text)[:-1])


def _sentence(text: str) -> str:
    if not text:
        return ""
    first = text.split()[0]  # iOS stays iOS
    start = text[0] if any(c.isupper() for c in first[1:]) else text[0].upper()
    return f"{start}{text[1:].rstrip('.')}."


# What the sites themselves do not state as a fact, and how to own up to it.
HEARSAY = re.compile(
    r"\b(reportedly|allegedly|rumou?r(s|ed)?|leak(s|ed)?|sources say|suposta\w*|rumor(es)?)\b",
    re.I,
)
SAYS_WHO = re.compile(
    r"\b(report\w*|alleg\w*|rumou?r\w*|leak\w*|accord\w*|claim\w*|sources|sa(y|ys|id))\b", re.I
)


def _unconfirmed(sources: Sequence[Account]) -> bool:
    return any(HEARSAY.search(source.title) for source in sources)


def _translated(sources: Sequence[Account]) -> bool:
    return any(source.language != "en" for source in sources)


def _site(source: Account) -> str:
    """ "The government" of a Brazilian site is the one of Brazil, and the story must say so."""
    country = COUNTRIES.get(source.country) if source.language != "en" else None
    return f"{source.site}, from {country}" if country else source.site


def _beginning(source: Account, words: int) -> str:
    if source.language in WITHOUT_SPACES:  # two characters say about as much as a word
        return source.text[: 2 * words]
    return " ".join(source.text.split()[:words])


def _opening(source: Account) -> str:
    return f"{_site(source)}: {source.title}. {_beginning(source, DAY_WORDS)}"


def _clean(text: str) -> str:
    """Without the reference marks and the markup small models like to add."""
    text = re.sub(
        r"\s*[\[(](?:source|sources)?\s*\d+(?:\s*,\s*\d+)*[\])]", "", text, flags=re.I
    )
    return re.sub(r"\s+", " ", text.replace("*", "")).strip()


def _names(title: str, sources: Sequence[Account], material: str) -> str:
    """CEO, iOS and Apple as the sources write them. Small models lose the capitals."""
    written = set(re.findall(r"\w+", material))
    names = {place: place.capitalize() for place in PLACES - ALSO_WORDS}
    # Not from their titles, where Every Word May Have a Capital.
    prose = "\n".join(_beginning(source, SOURCE_WORDS) for source in sources)
    names |= {name.lower(): name for name in NAME.findall(prose)}
    names |= {word.lower(): word for word in written if any(c.isupper() for c in word[1:])}

    def restore(word: re.Match[str]) -> str:
        if word[0].lower() in INITIALS:
            return word[0].upper()
        lost = word[0].islower() and word[0] not in written
        return names.get(word[0], word[0]) if lost else word[0]

    title = re.sub(r"\w+", restore, title)
    title = re.sub(r"\b(european) union\b", r"European Union", title, flags=re.I)
    return (
        title
        if any(c.isupper() for c in title.split(" ")[0])
        else title[:1].upper() + title[1:]
    )


NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
NAME = re.compile(r"(?<![.!?:\"“] )(?<!^)\b[A-Z][\w'’-]*[A-Za-z0-9]")


def invented(told: str, material: str, ordinary: frozenset[str] = frozenset()) -> list[str]:
    """Numbers and names that were told but are nowhere in the material."""
    known = _plain(in_english(material))
    told = told.replace("*", "")
    numbers = {way for n in NUMBER.findall(material) for way in _ways_to_read(n)}
    numbers |= {_digits(re.sub(r"\D", "", n)) for n in SPACED.findall(material)}
    numbers |= _counted_in_myriads(material)
    strange = [n for n in NUMBER.findall(told) if _digits(n) not in numbers]
    for name in NAME.findall(told):
        stem = _plain(re.sub(r"['’]s?$", "", name))
        usual = not {stem, stem.rstrip("s")}.isdisjoint(KNOWN_TO_ALL | ordinary)
        if not usual and stem not in known and stem.rstrip("s") not in known:
            strange.append(name)
    strange += [
        f"{before} {size}"
        for before, size in AMOUNT.findall(told)
        if not (NUMBER.search(before) or before.lower() in AMOUNTS)
    ]
    return strange


def _with_amount(title: str, text: str) -> str:
    """ "Pays billion" gets its number back when the text has only one it could be."""

    def restore(found: re.Match[str]) -> str:
        before, size = found.groups()
        if NUMBER.search(before) or before.lower() in AMOUNTS:
            return found[0]
        amounts = set(re.findall(rf"[$€£]?\d[\d.,]* {size}", text))
        return f"{before} {amounts.pop()}" if len(amounts) == 1 else found[0]

    return AMOUNT.sub(restore, title)


# "Pays billion" lost its number on the way, which small models do now and then.
AMOUNT = re.compile(r"(\S+) ((?:m|b|tr)illion)\b")
AMOUNTS = frozenset(
    """a one two three four five six seven eight nine ten twenty thirty forty fifty sixty
    seventy eighty ninety hundred half several many few per point the""".split()
)
# Capitalized by English itself, not names someone could make up.
USUAL = frozenset(
    """a an and at by for from he his her i if in it its of on or she that the their these they
    this to when while with english gdpr us u.s uk eu ai january february march april may
    june july august september october november december monday tuesday wednesday
    thursday friday saturday sunday internet""".split()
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


# Where the sites in other languages are from.
COUNTRIES = {
    "AR": "Argentina",
    "AT": "Austria",
    "BR": "Brazil",
    "CA": "Canada",
    "CH": "Switzerland",
    "CN": "China",
    "CO": "Colombia",
    "DE": "Germany",
    "ES": "Spain",
    "FR": "France",
    "IT": "Italy",
    "JP": "Japan",
    "KR": "South Korea",
    "MX": "Mexico",
    "PT": "Portugal",
    "TW": "Taiwan",
}
# Countries are called something else in each language: Alemania, Deutschland, 德国.
PLACES = frozenset(
    """africa african america american argentina argentine asia asian australia australian
    austria austrian belgium belgian brazil brazilian britain british canada canadian chile
    chilean china chinese colombia colombian denmark danish egypt egyptian england europe
    european finland finnish france french germany german greece greek india indian indonesia
    indonesian iran iranian ireland irish israel israeli italy italian japan japanese kenya
    kenyan korea korean latin malaysia malaysian mexico mexican netherlands dutch nigeria
    nigerian north norway norwegian philippines filipino poland polish portugal portuguese
    russia russian saudi arabia singapore south spain spanish states sweden swedish
    switzerland swiss taiwan taiwanese thailand thai turkey turkish ukraine ukrainian united
    kingdom vietnam vietnamese beijing brussels lisbon london moscow munich paris rome seoul
    shanghai tokyo""".split()
)
INITIALS = ("ai", "eu", "uk")  # "us" is also a word
ALSO_WORDS = frozenset("kingdom latin north polish south states turkey united".split())
KNOWN_TO_ALL = USUAL | TRANSLATED | PLACES


def _ways_to_read(number: str) -> set[str]:
    """8,5 in most of the world is 8.5 in English, and 1.200 is 1,200."""
    return {_digits(number), _digits(number.translate(str.maketrans(",.", ".,")))}


SPACED = re.compile(r"\b\d{1,3}(?:[\s'’]\d{3})+\b")  # 18 000 in France, 18'000 in Switzerland
MYRIADS = {"万": 10**4, "萬": 10**4, "만": 10**4, "億": 10**8, "亿": 10**8, "억": 10**8}
IN_MYRIADS = re.compile(rf"(\d[\d,.]*)\s?([{''.join(MYRIADS)}])(?:(\d[\d,]*))?")


def _counted_in_myriads(material: str) -> set[str]:
    """East Asia counts in ten thousands: 85億 is 8.5 billion, and 679万3067 is 6,793,067."""
    ways: set[str] = set()
    for amount, unit, rest in IN_MYRIADS.findall(material):
        whole = float(_digits(amount.rstrip(".,"))) * MYRIADS[unit]
        for value in (whole, whole + int(rest.replace(",", "") or 0)):
            ways |= {f"{value / size:.10g}" for size in (1, 10**3, 10**6, 10**9)}
    return ways


def _digits(number: str) -> str:
    thousands = re.fullmatch(r"\d{1,3}(,\d{3})+(\.\d+)?", number)
    return re.sub(r"\.0*$", "", number.replace(",", "" if thousands else "."))


def _plain(text: str) -> str:
    letters = unicodedata.normalize("NFKD", text.lower().replace("’", "'"))
    return "".join(c for c in letters if not unicodedata.combining(c))
