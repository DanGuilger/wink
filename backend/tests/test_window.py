import os
import sys
import threading
import urllib.request
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
import webview
from webview.errors import WebViewException

from wink import __main__ as wink
from wink import single, window
from wink.news.newsroom import Newsroom
from wink.news.store import Store


@pytest.fixture(autouse=True)
def built_interface(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(wink, "INTERFACE", tmp_path)
    monkeypatch.setattr(wink, "home", lambda: tmp_path)

    async def stay_home(_: Newsroom) -> None:
        """Tests never touch the network."""

    monkeypatch.setattr(Newsroom, "work", stay_home)


@pytest.fixture
def opened(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """What Wink opened, instead of opening it."""
    log: list[str] = []

    def in_window(address: str, *_: object) -> None:
        log.append(f"window {address}")

    def in_browser(address: str) -> None:
        log.append(f"browser {address}")

    monkeypatch.setattr(window, "show", in_window)
    monkeypatch.setattr(wink.webbrowser, "open", in_browser)
    monkeypatch.setattr(wink, "wait", lambda: None)

    def is_first(*_: object) -> bool:
        return True

    monkeypatch.setattr(wink.single, "is_first", is_first)
    return log


def test_opens_its_own_window(opened: list[str], monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(window, "can_open", lambda: True)

    wink.main(["--port", "0"])

    assert [line.split(":")[0] for line in opened] == ["window http"]


def test_uses_the_browser_when_there_is_no_window(
    opened: list[str], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
    monkeypatch.setattr(window, "can_open", lambda: False)

    wink.main(["--port", "0"])

    assert [line.split(":")[0] for line in opened] == ["browser http"]
    assert "in your browser" in capsys.readouterr().out


def test_the_engine_answers_while_open_and_stops_after(tmp_path: Path):
    with wink.engine(0, Store(":memory:")) as address:
        with urllib.request.urlopen(f"{address}/api/status") as answer:
            assert answer.status == 200

    with pytest.raises(OSError):
        urllib.request.urlopen(f"{address}/api/status", timeout=1)


def test_says_when_the_port_is_taken(tmp_path: Path):
    with (
        wink.engine(0, Store(":memory:")) as address,
        pytest.raises(SystemExit, match="using port"),
    ):
        wink.main(["--no-window", "--port", address.rsplit(":", 1)[1]])


def test_a_second_copy_opens_nothing(opened: list[str], monkeypatch: pytest.MonkeyPatch):
    def is_not_first(*_: object) -> bool:
        return False

    monkeypatch.setattr(wink.single, "is_first", is_not_first)

    wink.main([])

    assert opened == []


@pytest.mark.skipif(sys.platform != "win32", reason="one copy at a time is for Windows")
def test_opening_again_calls_the_first_copy(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(single, "NAME", "Local\\Wink.Test.Open")
    monkeypatch.setattr(single, "LEAVE", "Local\\Wink.Test.Leave")
    monkeypatch.setattr(single, "PATIENCE", 0.3)
    called, sent_away = threading.Event(), threading.Event()
    assert single.send_away()  # nobody to send away

    assert single.is_first(called.set, sent_away.set)
    assert not single.is_first(called.set, sent_away.set)

    assert called.wait(timeout=5)
    assert not sent_away.is_set()
    assert not single.send_away()  # it was asked, but this one never goes
    assert sent_away.wait(timeout=5)


def test_asks_for_the_build_first(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(wink, "INTERFACE", tmp_path / "missing")

    with pytest.raises(SystemExit, match="pnpm build"):
        wink.main([])


@pytest.mark.parametrize(("renderer", "usable"), [("edgechromium", True), ("mshtml", False)])
def test_never_settles_for_internet_explorer(
    renderer: str, usable: bool, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(window, "initialize", lambda: SimpleNamespace(renderer=renderer))

    assert window.can_open() is usable


def test_a_system_without_any_engine_has_no_window(monkeypatch: pytest.MonkeyPatch):
    def fail() -> None:
        raise WebViewException("no engine")

    monkeypatch.setattr(window, "initialize", fail)

    assert not window.can_open()


@pytest.mark.skipif(sys.platform != "win32", reason="only Edge's engine goes online by itself")
def test_the_window_can_only_reach_this_computer(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS", "")
    rules_at_start: list[str] = []

    def start(**_: Any) -> None:
        rules_at_start.append(os.environ["WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS"])

    monkeypatch.setattr(webview, "start", start)

    window.show("http://127.0.0.1:1")

    assert rules_at_start == ['--host-resolver-rules="MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"']


@pytest.mark.parametrize(
    ("screen", "size"),
    [((1920, 1080), (1440, 960)), ((1366, 768), (1286, 648)), ((640, 480), (560, 600))],
)
def test_opens_as_large_as_the_day_needs_and_the_screen_allows(
    screen: tuple[int, int], size: tuple[int, int]
):
    assert window.size_on(*screen) == size
