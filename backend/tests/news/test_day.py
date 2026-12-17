from datetime import UTC, datetime, timedelta

import pytest

from wink.news.day import FIRST_PAGE, biggest, gather, tell
from wink.news.kinds import Sorted
from wink.news.promotions import is_promotion
from wink.news.reader import Reader
from wink.news.sentences import GLANCE_WORDS, glance
from wink.news.story import Source, Story
from wink.news.topics import Topic

NOW = datetime(2026, 12, 16, 18, tzinfo=UTC)
SITES = {"a": "en US", "b": "en US", "c": "en GB", "d": "pt BR", "e": "pt BR", "f": "ja JP"}
SOURCES = {
    id_: Source(id_, id_.title(), place[:2], "", place[3:]) for id_, place in SITES.items()
}
READER = Reader(("en", "pt"))


def story(source: str, title: str, summary: str = "", hours: float = 1) -> Story:
    language = SITES[source][:2]
    link = f"https://{source}/{title}"
    return Story(link, source, language, title, summary, NOW - timedelta(hours=hours))


def day(
    *stories: Story,
    interests: dict[str, bool] | None = None,
    reader: Reader = READER,
    kinds: dict[str, Sorted] | None = None,
):
    topics = biggest(gather(stories, SOURCES, NOW), SOURCES, reader, NOW, kinds or {})
    return tell(topics, SOURCES, reader, interests or {})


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


def test_knows_in_how_many_countries_it_was_told():
    (topic,) = day(*SKYDIVE)

    assert (topic.sources, topic.countries) == (3, 2)


def test_what_happens_where_the_reader_lives_weighs_more():
    stories = [
        story("a", "Netflix raises prices in Europe"),
        story("b", "Netflix prices go up in Europe"),
        story("c", "Prices of Netflix rise in Europe"),
        story("d", "Governo sanciona lei que taxa big techs"),
        story("e", "Lei que taxa big techs: governo sanciona"),
    ]

    assert "Netflix" in day(*stories)[0].title
    brazilian = day(*stories, reader=Reader(("en", "pt"), "BR"))
    assert brazilian[0].title.startswith("Governo")
    assert len(brazilian) == 2


def test_a_law_comes_before_a_beta_that_more_sites_tell():
    stories = [
        story("a", "Phone system beta adds image search"),
        story("b", "Beta of the phone system brings image search"),
        story("c", "Norvia passes its law on robots"),
    ]
    plain = day(*stories)
    assert [topic.sources for topic in plain] == [2, 1]

    kinds = {
        plain[0].id: Sorted("small_update", "phones"),
        plain[1].id: Sorted("law_or_government", "cars"),
    }
    assert [topic.sources for topic in day(*stories, kinds=kinds)] == [1, 2]


def test_what_is_big_for_everyone_is_on_the_first_page_whatever_the_reader_likes():
    big = [
        story(site, title)
        for title in ("Norvia bans phones in schools", "Phones banned in Norvia schools")
        for site in "abc"
    ]
    small = [
        story("a", title)
        for title in (
            "Oakbridge library lends robots",
            "Harbor cranes work in wind",
            "Pocketwave radio returns",
            "Tessel battery charges faster",
            "Eleven towns share computers",
            "Ocean floor map reaches halfway",
            "Sparrows copy train noise",
            "Violin teacher goes online",
            "Garden sensors count bees",
            "Bicycle lights learn to blink",
        )
    ]
    gathered = gather([*big, *small], SOURCES, NOW)

    def only_small(topic: Topic) -> float:
        return 0.1 if len(topic.stories) > 1 else 5

    order = biggest(gathered, SOURCES, READER, NOW, {}, only_small)

    assert len(order) == len(gathered) == len(small) + 1
    place = [len(topic.stories) for topic in order].index(len(big))
    assert 0 < place < FIRST_PAGE


def test_a_language_the_reader_does_not_know_is_only_a_source():
    (topic,) = day(
        story("f", "OpenAI、音声でMacを操作する「Skydive」を発表", "音声でMacを操作できる。"),
        *SKYDIVE,
    )

    assert topic.language == "en"
    assert topic.tellings[-1].language == "ja"
    assert topic.tellings[-1].glance == ""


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
        ("Bons plans: le Magic Trackpad à 117 €", True),
        ("Anzeige: Dyson-Sauger nur noch heute", True),
        ("【本日みつけたお買い得品】10GbE対応のNASキット", True),
        ("Google zahlt eine Milliarde Dollar wegen KI in Schulen", False),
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
