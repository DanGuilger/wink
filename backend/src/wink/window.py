"""Wink's own window, drawn by the web engine the system already has."""

import logging
import os
import sys
from pathlib import Path

import webview
from webview import Window
from webview.errors import WebViewException
from webview.guilib import initialize

ICON = Path(__file__).with_name("wink.ico")

# Left alone, Edge's engine contacts Google and Microsoft even when all it shows is a
# local page. With this it can only find this computer.
ONLY_THIS_COMPUTER = '--host-resolver-rules="MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"'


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


def show(address: str) -> None:
    """Open the window and wait until the reader closes it."""
    global _open
    if sys.platform == "win32":
        import ctypes

        os.environ["WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS"] = ONLY_THIS_COMPUTER
        # A button of its own on the taskbar, instead of sharing Python's.
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Wink")

    webview.settings["ALLOW_FILE_URLS"] = False
    window = webview.create_window(  # pyright: ignore[reportUnknownMemberType]
        "Wink",
        address,
        width=1280,
        height=800,
        min_size=(400, 600),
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


def _remember(minimized: bool) -> None:
    global _minimized
    _minimized = minimized
