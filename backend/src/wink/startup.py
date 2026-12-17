"""Opens Wink with Windows, next to the clock, if the person said so."""

import sys

KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
NAME = "Wink"
HIDDEN = "--next-to-clock"


def is_possible() -> bool:
    """Only for Wink.exe. From the repository there is no program to start."""
    return sys.platform == "win32" and bool(getattr(sys, "frozen", False))


def is_on() -> bool:
    if sys.platform != "win32":
        return False
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY) as key:
            return winreg.QueryValueEx(key, NAME)[0] == _command()
    except FileNotFoundError:
        return False


def turn(on: bool) -> None:
    if sys.platform != "win32":
        return
    import winreg

    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, KEY) as key:
        if on:
            winreg.SetValueEx(key, NAME, 0, winreg.REG_SZ, _command())
        elif is_on():
            winreg.DeleteValue(key, NAME)


def _command() -> str:
    return f'"{sys.executable}" {HIDDEN}'
