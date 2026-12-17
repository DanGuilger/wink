"""Tells when Wink should wait: the model uses the same computer the person is using."""

import ctypes
import sys

ON_BATTERY = 0
# What SHQueryUserNotificationState answers while something takes the whole screen.
BUSY, FULL_SCREEN_GAME, PRESENTING = 2, 3, 4


class PowerStatus(ctypes.Structure):
    _fields_ = (
        ("line", ctypes.c_ubyte),
        ("battery", ctypes.c_ubyte),
        ("percent", ctypes.c_ubyte),
        ("saver", ctypes.c_ubyte),
        ("seconds", ctypes.c_ulong),
        ("seconds_full", ctypes.c_ulong),
    )


def is_a_bad_moment() -> bool:
    """On battery, or with a game, a film or a presentation filling the screen."""
    return _on_battery() or _screen_is_taken()


def _on_battery() -> bool:
    if sys.platform != "win32":
        return False
    status = PowerStatus()
    ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(status))
    return status.line == ON_BATTERY


def _screen_is_taken() -> bool:
    if sys.platform != "win32":
        return False
    state = ctypes.c_int()
    ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(state))
    return state.value in (BUSY, FULL_SCREEN_GAME, PRESENTING)
