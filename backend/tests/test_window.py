import os
import sys
import urllib.request
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
import webview
from webview.errors import WebViewException

from wink import __main__ as wink
from wink import window


@pytest.fixture(autouse=True)
def built_interface(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(wink, "INTERFACE", tmp_path)


@pytest.fixture
def opened(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """What Wink opened, instead of opening it."""
    log: list[str] = []

    def in_window(address: str) -> None:
        log.append(f"window {address}")

    def in_browser(address: str) -> None:
        log.append(f"browser {address}")

    monkeypatch.setattr(window, "show", in_window)
    monkeypatch.setattr(wink.webbrowser, "open", in_browser)
    monkeypatch.setattr(wink, "wait", lambda: None)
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


def test_the_engine_answers_while_open_and_stops_after():
    with wink.engine(0) as address:
        with urllib.request.urlopen(f"{address}/api/status") as answer:
            assert answer.status == 200

    with pytest.raises(OSError):
        urllib.request.urlopen(f"{address}/api/status", timeout=1)


def test_a_second_copy_says_wink_is_already_open():
    with wink.engine(0) as address, pytest.raises(SystemExit, match="already open"):
        wink.main(["--port", address.rsplit(":", 1)[1]])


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
