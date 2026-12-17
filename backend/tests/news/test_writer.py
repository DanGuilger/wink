import asyncio
import json
import re
from dataclasses import replace
from typing import Any

import httpx2
import pytest

from wink.news import model
from wink.news.articles import words_of
from wink.news.model import Model, NoAnswer
from wink.news.story import Story
from wink.news.writer import SHORTEST, Account, invented, paragraphs, tell_each, tell_topic

SOURCES = [
    Account(
        "The Wire",
        "Lumen promises updates",
        "Lumen, led by Ana Reyes, will update its phones for seven years. It costs $1,200"
        " and starts on March 3.",
    )
]


def answering(*answers: dict[str, Any], doubting: str = "nothing at all") -> Model:
    """A model that gives these answers, and then doubts of the sentences with these words."""
    queue = list(answers)

    def answer(request: httpx2.Request) -> httpx2.Response:
        asked = json.loads(request.content)["messages"][1]["content"]
        if "say whether it is supported" in asked:
            sentences = re.findall(r"^SENTENCE (\d+): (.*)", asked, re.M)
            said = json.dumps({f"sentence_{i}": doubting not in s for i, s in sentences})
        else:
            said = json.dumps(queue.pop(0) if len(queue) > 1 else queue[0])
        return httpx2.Response(200, json={"choices": [{"message": {"content": said}}]})

    return Model("gemma4:e4b", transport=httpx2.MockTransport(answer))


def telling(**changes: str) -> dict[str, str]:
    long = (
        "Lumen will update its phones for seven years, and Ana Reyes says the plan starts in"
        " March for every phone it sells from then on,"
        " at a cost of $1,200 that Lumen itself pays."
    )
    return {
        "title": "Lumen promises updates.",
        "happened": long,
        "context": "Ana Reyes leads Lumen.",
        "ahead": "Phones last longer.",
    } | changes


@pytest.mark.parametrize(
    ("told", "strange"),
    [
        ("Lumen will charge $1200 from March 3.", []),
        ("The company says that Reyes agreed.", []),
        ("It costs $1,500 now.", ["1,500"]),
        ("The plan came from Marcus Webb.", ["Marcus", "Webb"]),
        ("Lumen's phones arrive in the US in March.", []),
        ("The Chamber of Deputies and Lumen signed a Law.", []),
        ("Lumen agrees to pay billion.", ["pay billion"]),
        ("Lumen sold a million phones.", []),
    ],
)
def test_finds_what_is_not_in_the_sources(told: str, strange: list[str]):
    assert invented(told, SOURCES[0][2]) == strange


def test_tells_a_topic_in_paragraphs():
    writing = asyncio.run(tell_topic(answering(telling()), SOURCES))

    assert writing.title == "Lumen promises updates"
    assert len(writing.text) == 3


def test_asks_again_when_something_was_made_up():
    lie = telling(context="Marcus Webb paid 40 million.")

    writing = asyncio.run(tell_topic(answering(lie, telling()), SOURCES))

    assert "Webb" not in " ".join(writing.text)


def test_gives_up_on_a_model_that_keeps_making_things_up():
    with pytest.raises(NoAnswer):
        asyncio.run(tell_topic(answering(telling(ahead="Marcus Webb left.")), SOURCES))


def test_a_sentence_the_sources_do_not_support_is_told_again():
    swapped = telling(context="Phones lead Ana Reyes. Ana Reyes leads Lumen.")
    model = answering(swapped, telling(), doubting="Phones lead")

    writing = asyncio.run(tell_topic(model, SOURCES))

    assert writing.text[1] == "Ana Reyes leads Lumen."


def test_a_title_gets_back_the_amount_it_lost():
    said = telling(title="eu makes Lumen pay billion", happened="Lumen pays $1.2 billion.")
    source = SOURCES[0]._replace(text=SOURCES[0].text + " It is 1.2 billion.")

    writing = asyncio.run(tell_topic(answering(said), [source]))

    assert writing.title == "EU makes Lumen pay $1.2 billion"


def test_a_sentence_left_in_the_middle_is_not_shown():
    cut = telling(context="Ana Reyes leads Lumen. She changed the name of the plan from")

    writing = asyncio.run(tell_topic(answering(cut), SOURCES))

    assert writing.text[1] == "Ana Reyes leads Lumen."


def test_a_model_that_cannot_see_its_mistakes_is_not_asked():
    swapped = telling(context="Phones lead Ana Reyes.")
    small = replace(answering(swapped, doubting="Phones lead"), name="gemma4:e2b")

    writing = asyncio.run(tell_topic(small, SOURCES))

    assert writing.text[1] == "Phones lead Ana Reyes."


def test_a_sentence_that_stays_wrong_is_taken_out():
    swapped = telling(context="Phones lead Ana Reyes. Ana Reyes leads Lumen.")

    writing = asyncio.run(tell_topic(answering(swapped, doubting="Phones lead"), SOURCES))

    assert "Phones lead" not in " ".join(writing.text)
    assert writing.text[1] == "Ana Reyes leads Lumen."


def test_a_wrong_title_is_never_shown():
    with pytest.raises(NoAnswer):
        asyncio.run(tell_topic(answering(telling(), doubting="promises updates"), SOURCES))


def test_the_summary_leaves_out_what_is_not_supported():
    said = day_of("Lumen changed.", "Tessel showed one.", "Lumen again.", "Tessel again.")
    said["story_1"]["more"] = "Phones pay Lumen. It costs more."

    told = " ".join(asyncio.run(tell_day(answering(said, doubting="Phones pay"), TOPICS)))

    assert "Phones pay" not in told
    assert told.startswith("**Lumen changed.** It costs more.")


def test_reference_marks_do_not_reach_the_page():
    said = telling(context="Ana Reyes leads Lumen [1], they say (source 1).")

    writing = asyncio.run(tell_topic(answering(said), SOURCES))

    assert writing.text[1] == "Ana Reyes leads Lumen, they say."


def test_a_first_paragraph_that_says_too_little_is_asked_again():
    brief = telling(happened="Lumen did it.")

    writing = asyncio.run(tell_topic(answering(brief, telling()), SOURCES))

    assert len(writing.text[0].split()) >= SHORTEST


def test_a_brief_true_text_is_better_than_none():
    writing = asyncio.run(tell_topic(answering(telling(happened="Lumen did it.")), SOURCES))

    assert writing.text[0] == "Lumen did it."


def test_numbers_and_countries_survive_translation():
    material = "Alemania pagará 8,5 millones a 1.200 escuelas."

    assert invented("It pays Germany 8.5 million for 1,200 schools.", material) == []
    assert invented("It pays Germany 85 thousand.", material) == ["85"]
    french = "Entre 18 000 et 20\u202f000 entreprises, et 5 de plus."
    assert invented("Between 18,000 and 20,000 companies.", french) == []
    assert invented("About 19,000 companies.", french) == ["19,000"]


@pytest.mark.parametrize(
    ("told", "strange"),
    [
        ("It is worth $8.5 billion.", []),
        ("It kept 6,793,067 photos, about 6.79 million.", []),
        ("It reaches 350,000 homes.", []),
        ("It is worth $85 billion.", []),  # 85 is there, and the unit is beyond this check
        ("It reaches 450,000 homes.", ["450,000"]),
    ],
)
def test_reads_numbers_as_east_asia_counts(told: str, strange: list[str]):
    assert invented(told, "85億ドル、写真679万3067件、35万世帯") == strange


def test_a_translated_name_is_not_made_up():
    brazilian = [Account("Jornal", "Muda o Imposto de Renda", "Lumen e Ana Reyes.", "pt")]
    said = telling(
        title="Income Tax changes",
        happened="Lumen and the Income Tax.",
        context="Ana Reyes leads Lumen.",
        ahead="It changes.",
    )

    writing = asyncio.run(tell_topic(answering(said), brazilian, frozenset({"income"})))
    assert writing.title == "Income Tax changes"

    with pytest.raises(NoAnswer):  # an English source would have said it
        english = [brazilian[0]._replace(language="en")]
        asyncio.run(tell_topic(answering(said), english, frozenset({"income"})))


def test_knows_the_big_names_in_other_alphabets():
    assert invented("The plan of Microsoft and TSMC.", "微軟與台積電的計畫") == []
    assert invented("The plan of Microsoft and Apple.", "微軟與台積電的計畫") == ["Apple"]


def test_a_language_without_spaces_is_cut_short_too():
    asked: list[str] = []

    class Listening(Model):
        async def fill(self, system: str, request: str, *_: Any, **__: Any) -> dict[str, Any]:
            asked.append(request)
            return telling()

    endless = Account("新聞", "長い記事", "長い記事です。" * 2000 + SOURCES[0].text, "ja")
    with pytest.raises(NoAnswer):
        asyncio.run(tell_topic(Listening("fake"), [endless]))

    assert len(asked[0]) < 3000


def test_names_keep_their_capitals():
    sources = [Account("Post", "Apple and Micron", "So iOS and Micron met Apple in Spain.")]
    said = telling(
        title="iOS brings apple and micron to spain", happened="Yes.", context="Q.", ahead="Q."
    )

    writing = asyncio.run(tell_topic(answering(said), sources))

    assert writing.title == "iOS brings Apple and Micron to Spain"


def test_initials_keep_their_capitals():
    sources = [
        Account("The Wire", "Lumen CEO quits", "The CEO of Lumen quits over AI. She is 40.")
    ]
    said = telling(title="Lumen ceo quits over ai", happened="She quits.")

    writing = asyncio.run(tell_topic(answering(said | dict(context="Q.", ahead="Q.")), sources))

    assert writing.title == "Lumen CEO quits over AI"


async def tell_day(model: Model, topics: list[list[Account]]) -> list[str]:
    told = await tell_each(model, topics)
    return paragraphs([told[i] for i in sorted(told)])


def day_of(*stories: str) -> dict[str, Any]:
    return {
        f"story_{i}": {"news": news, "more": "it costs more."}
        for i, news in enumerate(stories, 1)
    }


TOPICS = [SOURCES, [Account("Post", "Tessel shows a battery", "Tessel showed a battery.")]] * 2


def test_tells_the_day_two_topics_to_a_paragraph_with_the_news_marked():
    said = day_of("Lumen *changed*", "tessel showed one.", "Lumen again.", "Tessel again.")

    told = asyncio.run(tell_day(answering(said), TOPICS))

    assert told == [
        "**Lumen changed.** It costs more. **Tessel showed one.** It costs more.",
        "**Lumen again.** It costs more. **Tessel again.** It costs more.",
    ]


def test_asks_again_only_for_the_story_that_went_wrong():
    said = day_of("Lumen changed.", "Then Marcus left.", "Lumen again.", "Tessel again.")

    told = " ".join(asyncio.run(tell_day(answering(said, day_of("Tessel moved.")), TOPICS)))

    assert "Marcus" not in told
    assert told.index("Lumen changed.") < told.index("Tessel moved.") < told.index("again")


def test_one_story_gone_wrong_does_not_cost_the_whole_day():
    said = day_of("Lumen changed.", "Then Marcus left.", "Lumen again.", "Tessel again.")

    told = asyncio.run(tell_day(answering(said, day_of("Then Marcus left.")), TOPICS))

    assert len(" ".join(told).split("**")) == 7


def test_what_is_only_reported_is_not_told_as_a_fact():
    rumor = [Account("Post", "Tessel is reportedly closing", "Tessel would close, people say.")]
    said = day_of("Lumen changed.", "Tessel is closing.", "Lumen again.", "Lumen moved.")
    again = day_of("Tessel is reportedly closing.")

    told = asyncio.run(tell_day(answering(said, again), [SOURCES, rumor, SOURCES, SOURCES]))

    assert "**Tessel is reportedly closing.**" in told[0]


@pytest.mark.parametrize(
    ("here", "chosen"),
    [
        (["qwen3.5:2b", "gemma4:e2b"], ["gemma4:e2b"]),
        (["gemma4:e2b", "gemma4:e4b"], ["gemma4:e4b", "gemma4:e2b"]),
        (["something-huge:70b"], []),
        ([], []),
    ],
)
def test_knows_which_models_are_better(here: list[str], chosen: list[str]):
    def answer(_: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, json={"data": [{"id": name} for name in here]})

    found = asyncio.run(model.find(transport=httpx2.MockTransport(answer)))

    assert [one.name for one in found] == chosen


def test_no_runtime_means_no_model():
    def refuse(_: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("nobody home")

    assert asyncio.run(model.find(transport=httpx2.MockTransport(refuse))) == []


def story(link: str, summary: str = "Short.", body: str = "") -> Story:
    from datetime import UTC, datetime

    return Story(link, "a", "en", "Title", summary, datetime.now(UTC), body)


def test_reads_the_page_only_when_the_feed_says_little():
    visited: list[str] = []
    paragraph = "<p>" + "The whole story is told here in many words. " * 12 + "</p>"

    def answer(request: httpx2.Request) -> httpx2.Response:
        visited.append(request.url.path)
        if request.url.path == "/closed":
            return httpx2.Response(403)
        page = f"<html><body><nav>Menu</nav><article>{paragraph}</article></body></html>"
        return httpx2.Response(200, text=page)

    stories = [
        story("https://x.example/open"),
        story("https://x.example/closed", summary="All there is."),
        story("https://x.example/full", body="word " * 200),
    ]

    words = asyncio.run(words_of(stories, httpx2.MockTransport(answer)))

    assert sorted(visited) == ["/closed", "/open"]
    assert "whole story" in words["https://x.example/open"]
    assert words["https://x.example/closed"] == "All there is."
