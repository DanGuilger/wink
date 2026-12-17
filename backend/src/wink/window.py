"""Wink's own window, drawn by the web engine the system already has."""

import logging
import os
import sys
from pathlib import Path
from typing import cast

import webview
from webview import Window
from webview.errors import WebViewException
from webview.guilib import initialize
from webview.screen import Screen

ICON = Path(__file__).with_name("wink.ico")

# Left alone, Edge's engine contacts Google and Microsoft even when all it shows is a
# local page. With this it can only find this computer.
ONLY_THIS_COMPUTER = '--host-resolver-rules="MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"'

SMALLEST = (400, 600)
ENOUGH = (1440, 960)  # the summary of the day fits without scrolling
AROUND = (80, 120)  # the taskbar, and some of what is behind

_open: Window | None = None
_minimized = False


def can_open() -> bool:
    """Whether this computer has an engine able to show Wink."""
    log = logging.getLogger("pywebview")
    log.disabled = True  # on Linux it reports every engine it does not find
    try:
        engine = initialize()
    except WebViewException:
        return False
    finally:
        log.disabled = False
    # Without Edge's engine, Windows would offer Internet Explorer's.
    return getattr(engine, "renderer", None) != "mshtml"


def size_on(width: int, height: int) -> tuple[int, int]:
    """How large to open on a screen of this size."""
    return (
        max(SMALLEST[0], min(ENOUGH[0], width - AROUND[0])),
        max(SMALLEST[1], min(ENOUGH[1], height - AROUND[1])),
    )


def show(address: str) -> None:
    """Open the window and wait until the reader closes it."""
    global _open
    if sys.platform == "win32":
        import ctypes

        os.environ["WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS"] = ONLY_THIS_COMPUTER
        # A button of its own on the taskbar, instead of sharing Python's.
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Wink")

    webview.settings["ALLOW_FILE_URLS"] = False
    screens = cast("list[Screen]", webview.screens)
    width, height = size_on(*_size_of(screens[0])) if screens else ENOUGH
    window = webview.create_window(  # pyright: ignore[reportUnknownMemberType]
        "Wink",
        address,
        width=width,
        height=height,
        min_size=SMALLEST,
        hidden=True,  # until there is something to see
        text_select=True,
        zoomable=True,
    )
    assert window is not None
    window.events.loaded += window.show
    window.events.minimized += lambda: _remember(minimized=True)
    window.events.restored += lambda: _remember(minimized=False)
    _open = window
    webview.start(icon=str(ICON))
    _open = None


def bring_forward() -> None:
    """Put the window that is already open in front of the others."""
    if _open:
        if _minimized:
            _open.restore()
        _open.show()


def _size_of(screen: Screen) -> tuple[int, int]:
    return int(screen.width), int(screen.height)


def _remember(minimized: bool) -> None:
    global _minimized
    _minimized = minimized
