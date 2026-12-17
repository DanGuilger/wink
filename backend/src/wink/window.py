"""Wink's own window, drawn by the web engine the system already has."""

import logging
import os
import sys
import threading
from collections.abc import Callable
from importlib import import_module
from pathlib import Path
from typing import Any, cast

import webview
from webview import Window
from webview.errors import WebViewException
from webview.guilib import initialize
from webview.screen import Screen

from wink import startup
from wink.tray import Actions, Tray, windows, without_details

OnHide = Callable[[], bool]
CAN_START = startup.is_possible()
ICON = Path(__file__).with_name("wink.ico")

# Left alone, Edge's engine contacts Google and Microsoft even when all it shows is a
# local page. With this it can only find this computer.
ONLY_THIS_COMPUTER = '--host-resolver-rules="MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"'

SMALLEST = (400, 600)
ENOUGH = (1440, 960)  # the summary of the day fits without scrolling
AROUND = (80, 120)  # the taskbar, and some of what is behind

_open: Window | None = None
_minimized = False
_hidden = False  # next to the clock
_leaving = False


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


def show(address: str, hidden: bool = False, on_first_hide: OnHide = lambda: False) -> None:
    """Open the window, and wait until the reader sends Wink away.

    On Windows closing it only hides it: Wink stays next to the clock. `on_first_hide` says
    whether to tell the reader so.
    """
    global _open, _hidden, _leaving
    _hidden, _leaving = hidden, False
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
    window.events.loaded += _appear
    window.events.minimized += lambda: _remember(minimized=True)
    window.events.restored += lambda: _remember(minimized=False)
    if sys.platform == "win32":
        # Before its first page the window has no thread to ask anything of.
        window.events.loaded += once(lambda: _stay_next_to_clock(window, on_first_hide))
    _open = window
    webview.start(icon=str(ICON))
    _open = None


def is_open() -> bool:
    """Whether somebody may be looking at it."""
    return _open is not None and not _hidden


def bring_forward() -> None:
    """Put the window in front of the others, from wherever it is."""
    global _hidden
    if not _open:
        return
    if _hidden:
        _hidden = False
        _in_its_thread(_open, _unpack)  # it appears when the day is there
        return
    if _minimized:
        _open.restore()
    _open.show()


def leave() -> None:
    """Close Wink for real."""
    global _leaving
    _leaving = True
    if _open:
        _open.destroy()


def _appear() -> None:
    if _open and not _hidden:
        _open.show()


def _stay_next_to_clock(window: Window, on_first_hide: OnHide) -> None:
    reasons = windows("System.Windows.Forms").CloseReason

    def add(form: Any) -> None:
        tray = Tray(ICON, Actions(bring_forward, leave, startup.is_on, startup.turn, CAN_START))

        def closing(_: object, close: Any) -> None:
            global _hidden
            # Windows turning off, or an installer, must be able to close it.
            if _leaving or close.CloseReason != reasons.UserClosing:
                return
            close.Cancel = True
            _hidden = True
            _pack(form)
            if on_first_hide():
                tray.say_where_it_is()

        form.FormClosing += closing
        form.FormClosed += without_details(tray.remove)
        if _hidden:
            _pack(form)

    _in_its_thread(window, add)


def _pack(form: Any) -> None:
    """Hide the window and let go of its page, which is three quarters of Wink's memory."""
    form.Hide()
    form.browser.clear_user_data()
    form.browser.clear_user_data = lambda: None  # there is nothing left to clear on leaving


def _unpack(form: Any) -> None:
    form.browser = import_module("webview.platforms.edgechromium").EdgeChrome(
        form, form.pywebview_window, form.browser.user_data_folder
    )
    form.webview = form.browser.webview


def _in_its_thread(window: Window, act: Callable[[Any], None]) -> None:
    form: Any = window.native
    form.Invoke(windows("System").Action(lambda: act(form)))


def once(act: Callable[[], None]) -> Callable[[], None]:
    done = threading.Event()

    def first_time() -> None:
        if not done.is_set():
            done.set()
            act()

    return first_time


def _size_of(screen: Screen) -> tuple[int, int]:
    return int(screen.width), int(screen.height)


def _remember(minimized: bool) -> None:
    global _minimized
    _minimized = minimized
