from datetime import UTC, datetime, timedelta

from wink.news.story import Story
from wink.news.topics import group

NOW = datetime(2026, 12, 16, 18, tzinfo=UTC)


def story(source: str, title: str, summary: str = "", language: str = "en") -> Story:
    return Story(f"https://{source}/{title}", source, language, title, summary, NOW)


# Words only count when they are rare, so every test has a day around it.
REST_OF_THE_DAY = [
    story(f"site-{i}", title)
    for i, title in enumerate(
        (
            "Linux 7.4 brings faster memory to old laptops",
            "Samsung shows a folding tablet in Seoul",
            "Netflix raises prices in Europe",
            "Researchers teach a robot to fold towels",
            "Firefox adds vertical tabs on Android",
            "Banco Central muda regras do Pix",
            "Nubank lança conta para empresas",
            "A new telescope finds water on a distant planet",
        )
    )
]


def together(*stories: Story) -> list[set[str]]:
    topics = group([*stories, *REST_OF_THE_DAY])
    ours = {s.link for s in stories}
    found = [{s.source for s in t.stories if s.link in ours} for t in topics]
    return [sources for sources in found if sources]


def test_the_same_story_from_three_sites_is_one_topic():
    found = together(
        story("a", "Adobe will let Photoshop users turn off generative AI"),
        story("b", "Photoshop now has a switch that turns off generative AI, Adobe says"),
        story("c", "Adobe adds an AI kill switch to Photoshop and Lightroom"),
    )

    assert found == [{"a", "b", "c"}]


def test_names_bring_languages_together():
    found = together(
        story("a", "OpenAI launches Skydive to control a Mac by voice"),
        story("b", "OpenAI lança Skydive para controlar o Mac por voz", language="pt"),
    )

    assert found == [{"a", "b"}]


def test_two_stories_about_one_company_stay_apart():
    found = together(
        story("a", "Google agrees to pay $1 billion over children's privacy in schools"),
        story("b", "Google Maps now shows parking prices in Tokyo"),
    )

    assert len(found) == 2


def test_every_story_is_in_exactly_one_topic():
    topics = group(REST_OF_THE_DAY)

    assert sum(len(topic.stories) for topic in topics) == len(REST_OF_THE_DAY)


def test_a_site_telling_it_twice_counts_once():
    again = story("a", "Adobe lets Photoshop users turn off generative AI today")
    topics = group([story("a", "Adobe lets Photoshop users turn off generative AI"), again])

    assert [topic.sources for topic in topics] == [1]


def test_a_day_without_news_has_no_topics():
    assert group([]) == []


def test_latest_is_the_newest_story():
    old = story("a", "Adobe lets Photoshop users turn off generative AI")
    new = Story("x", "b", "en", old.title, "", NOW + timedelta(hours=2))

    assert group([old, new, *REST_OF_THE_DAY])[0].latest == new.published


def test_a_name_inside_japanese_or_chinese_is_found():
    found = together(
        story("a", "Google introduces Gemini Titanium, a model for defense"),
        story("b", "Googleの防御AI「Gemini Titanium」。ゼロデイ100件超を発見", language="ja"),
        story("c", "谷歌发布Gemini Titanium安全模型", language="zh"),
    )

    assert found == [{"a", "b", "c"}]


def test_the_same_story_without_spaces_between_words():
    found = together(
        story("a", "著作権侵害が指摘されていた海賊版サイトが閉鎖", language="ja"),
        story("b", "海賊版サイトが閉鎖、著作権侵害の訴訟で", language="ja"),
    )

    assert found == [{"a", "b"}]


def test_a_topic_that_grew_too_big_is_told_apart():
    glasses = [
        story(f"g{i}", f"Muse reaches the Meta smart glasses, part {i}") for i in range(9)
    ]
    india = [story(f"i{i}", f"Muse opens in India for shopping, part {i}") for i in range(9)]

    found = together(*glasses, *india)

    assert {s.source for s in glasses} in found
    assert {s.source for s in india} in found
