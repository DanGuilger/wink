"""Wink next to the clock, where it stays when its window is closed. Only on Windows."""

from collections.abc import Callable
from dataclasses import dataclass
from importlib import import_module
from pathlib import Path
from typing import Any

from wink.text import TEXT

NOTICE_MS = 10_000


@dataclass(frozen=True)
class Actions:
    open: Callable[[], None]
    leave: Callable[[], None]
    starts: Callable[[], bool]  # whether it opens with Windows
    turn_start: Callable[[bool], None]
    can_start: bool


class Tray:
    """The icon and its menu. Everything here runs in the window's own thread."""

    def __init__(self, icon: Path, actions: Actions) -> None:
        forms, drawing = windows("System.Windows.Forms"), windows("System.Drawing")
        menu = forms.ContextMenuStrip()

        def add(text: str, act: Callable[[], None]) -> Any:
            item = forms.ToolStripMenuItem(TEXT[text])
            item.Click += without_details(act)
            menu.Items.Add(item)
            return item

        add("tray.open", actions.open).Font = _bold(menu.Font)
        if actions.can_start:
            starts = add("tray.starts", lambda: actions.turn_start(not actions.starts()))

            def check(*_: object) -> None:
                starts.Checked = actions.starts()

            menu.Opening += check
        add("tray.leave", actions.leave)

        def clicked(_: object, click: Any) -> None:
            if click.Button == forms.MouseButtons.Left:
                actions.open()

        self._icon = forms.NotifyIcon()
        self._icon.Icon = drawing.Icon(str(icon), forms.SystemInformation.SmallIconSize)
        self._icon.Text = "Wink"
        self._icon.ContextMenuStrip = menu
        self._icon.MouseClick += clicked
        self._icon.BalloonTipClicked += without_details(actions.open)
        self._icon.Visible = True

    def say_where_it_is(self) -> None:
        self._icon.BalloonTipTitle = TEXT["tray.notice.title"]
        self._icon.BalloonTipText = TEXT["tray.notice"]
        self._icon.ShowBalloonTip(NOTICE_MS)

    def remove(self) -> None:
        """Windows keeps a dead icon there until the mouse goes over it."""
        self._icon.Visible = False
        self._icon.Dispose()


def without_details(act: Callable[[], None]) -> Callable[..., None]:
    """Windows tells who was clicked and how, and most of the time it does not matter."""

    def answer(*_: object) -> None:
        act()

    return answer


def _bold(font: Any) -> Any:
    drawing = windows("System.Drawing")
    return drawing.Font(font, drawing.FontStyle.Bold)


def windows(part: str) -> Any:
    """The parts of Windows that pywebview already loaded."""
    return import_module(part)
