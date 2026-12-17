from datetime import UTC, datetime, timedelta

from wink.news.kinds import Sorted
from wink.news.story import Story
from wink.news.taste import Lesson, Taste, names_in, traits_of
from wink.news.topics import Topic

NOW = datetime(2026, 12, 17, tzinfo=UTC)
LAW_ON_AI = ("subject:ai", "kind:law_or_government", "name:Lumen")
PHONE = ("subject:phones", "kind:rumor", "name:Tessel")


def lesson(interested: bool, *traits: str, days: float = 0) -> Lesson:
    return Lesson(interested, NOW - timedelta(days=days), traits)


def test_without_answers_nothing_changes():
    assert Taste().factor(LAW_ON_AI) == 1
    assert Taste().reasons(LAW_ON_AI) == []


def test_each_answer_moves_what_is_alike_and_nothing_else():
    once = Taste([lesson(True, *LAW_ON_AI)], now=NOW)
    often = Taste([lesson(True, *LAW_ON_AI)] * 3, now=NOW)

    assert 1 < once.factor(LAW_ON_AI) < often.factor(LAW_ON_AI)
    assert once.factor(PHONE) == 1
    assert Taste([lesson(False, *PHONE)], now=NOW).factor(PHONE) < 1


def test_never_hides_a_subject_for_good():
    tired = Taste([lesson(False, *PHONE)] * 50, now=NOW)

    assert tired.factor(PHONE) > 0.2


def test_says_why_with_what_weighs_the_most():
    taste = Taste([lesson(True, *LAW_ON_AI)] * 2, now=NOW)

    assert taste.reasons(LAW_ON_AI) == ["subject:ai", "name:Lumen"]
    assert taste.reasons(PHONE) == []


def test_one_answer_is_not_enough_to_like_a_name():
    assert Taste([lesson(True, *LAW_ON_AI)], now=NOW).of("name:Lumen") == 0


def test_what_the_reader_corrects_wins():
    lessons = [lesson(True, *LAW_ON_AI)] * 9

    assert Taste(lessons, {"subject:ai": -1}, NOW).of("subject:ai") < 0
    assert Taste(lessons, {"subject:ai": 0}, NOW).of("subject:ai") == 0


def test_old_answers_fade():
    old, new = lesson(True, *PHONE, days=360), lesson(False, *PHONE)

    assert Taste([old, new], now=NOW).of("subject:phones") < 0


def topic(*titles: str) -> Topic:
    return Topic(tuple(Story(t, t, "en", t, "", NOW) for t in titles))


def test_finds_who_a_topic_is_about():
    titles = (
        "Lumen promises seven years of updates",
        "Seven years of updates for Lumen phones",
        "EU praises Lumen for its long updates",
    )

    assert names_in(topic(*titles), frozenset({"years", "updates"})) == ["Lumen"]


def test_the_traits_of_a_topic():
    story = topic("Norvia sues the maker Lumen", "Norvia takes Lumen to court again")

    traits = traits_of(story, Sorted("law_or_government", "phones"), frozenset())

    assert traits[:2] == ("subject:phones", "kind:law_or_government")
    assert set(traits[2:]) == {"name:Norvia", "name:Lumen"}
    assert traits_of(topic("a phone"), None, frozenset()) == ()
