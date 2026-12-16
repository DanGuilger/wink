from datetime import UTC, datetime, timedelta

import pytest

from wink.news.day import tell
from wink.news.promotions import is_promotion
from wink.news.sentences import GLANCE_WORDS, glance
from wink.news.story import Source, Story

NOW = datetime(2026, 12, 16, 18, tzinfo=UTC)
SOURCES = {
    id_: Source(id_, id_.title(), lang, "")
    for id_, lang in zip("abcde", ("en", "en", "en", "pt", "pt"), strict=True)
}


def story(source: str, title: str, summary: str = "", hours: float = 1) -> Story:
    language = "pt" if source in "de" else "en"
    link = f"https://{source}/{title}"
    return Story(link, source, language, title, summary, NOW - timedelta(hours=hours))


def day(*stories: Story, interests: dict[str, bool] | None = None):
    return tell(stories, SOURCES, ["en", "pt"], interests or {}, NOW)


SKYDIVE = [
    story("a", "OpenAI launches Skydive to control a Mac by voice"),
    story("b", "OpenAI Skydive lets ChatGPT control a Mac by voice"),
    story("d", "OpenAI lança Skydive para controlar o Mac por voz"),
]


def test_what_more_sites_tell_comes_first():
    topics = day(story("c", "Netflix raises prices in Europe"), *SKYDIVE)

    assert [topic.sources for topic in topics] == [3, 1]


def test_what_is_recent_comes_before_what_is_old():
    topics = day(
        story("a", "Netflix raises prices in Europe", hours=20),
        story("b", "Samsung shows a folding tablet in Seoul", hours=1),
    )

    assert [topic.tellings[0].source for topic in topics] == ["B", "A"]


def test_yesterday_is_over():
    assert day(story("a", "Netflix raises prices in Europe", hours=30)) == []


def test_promotions_stay_out():
    assert day(story("a", "Galaxy Buds drop to a record-low price on Amazon")) == []


def test_speaks_the_readers_first_language_when_it_can():
    (topic,) = day(*reversed(SKYDIVE))

    assert topic.language == "en"
    assert {telling.language for telling in topic.tellings} == {"en", "pt"}


def test_prefers_whoever_says_what_happened_over_a_teaser():
    topics = day(
        story("a", "This Skydive trick lets ChatGPT control a Mac by voice"),
        story("b", "OpenAI Skydive lets ChatGPT control a Mac by voice"),
        story("c", "Netflix raises prices in Europe"),
    )

    assert topics[0].title.startswith("OpenAI")


def test_remembers_what_the_reader_said():
    (topic,) = day(*SKYDIVE, interests={SKYDIVE[1].link: False})

    assert topic.interested is False


def test_a_topic_keeps_its_name_when_another_site_joins():
    (before,) = day(SKYDIVE[0])
    late = story("b", "OpenAI launches Skydive to control a Mac by voice", hours=0.5)
    (after,) = day(SKYDIVE[0], late)

    assert before.id == after.id


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("Deals: AirPods Pro $100 off, chargers, more", True),
        ("How to watch Man City vs Bradford", True),
        ("NYT Strands hints and answers for Wednesday", True),
        ("Galaxy A57 em oferta no Mercado Livre", True),
        ("Micron's big Apple memory deal is the latest in a string of wins", False),
        ("Google agrees to $1 billion settlement", False),
        ("Apple fecha acordo bilionário com a Micron", False),
    ],
)
def test_tells_news_from_shopping(title: str, expected: bool):
    assert is_promotion(title) is expected


def test_a_glance_is_whole_sentences_that_fit():
    text = "One two three. " + "Word " * 12 + "end. " + "Long " * 40 + "end."

    shown = glance(text)

    assert shown.endswith("end.")
    assert len(shown.split()) <= GLANCE_WORDS


def test_a_glance_cuts_only_a_sentence_that_never_ends():
    shown = glance("word " * 90)

    assert len(shown.split()) == GLANCE_WORDS
    assert shown.endswith("…")


def test_a_glance_does_not_repeat_the_title():
    assert glance("HBO Max raises prices", "HBO Max raises prices") == ""
    assert glance("HBO Max raises prices. It starts in May.", "HBO Max raises prices") == (
        "It starts in May."
    )
