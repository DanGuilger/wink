import pytest

from wink.news import reader
from wink.news.reader import Reader, of_this_computer


@pytest.mark.parametrize(
    ("system", "region", "expected"),
    [
        ("pt-BR", "", Reader(("en", "pt"), "BR")),
        ("en-US", "BR", Reader(("en",), "BR")),  # Windows in English, in Brazil
        ("ja-JP", "JP", Reader(("en", "ja"), "JP")),
        ("", "", Reader(("en",), "")),
    ],
)
def test_knows_the_reader_from_the_system(
    monkeypatch: pytest.MonkeyPatch, system: str, region: str, expected: Reader
):
    monkeypatch.setattr(reader, "_system_locale", lambda: system)
    monkeypatch.setattr(reader, "_system_region", lambda: region)

    assert of_this_computer() == expected


def test_asks_the_real_system_without_failing():
    assert of_this_computer().languages[0] == "en"
