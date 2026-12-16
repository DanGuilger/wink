"""Keeps Wink to one open copy: opening it again brings back the window already open."""

import sys
import threading
from collections.abc import Callable

NAME = "Local\\Wink.Open"  # one per person logged in to the computer
ALREADY_EXISTS = 183
FOREVER = 0xFFFFFFFF
ANY_PROGRAM = -1


def is_first(when_opened_again: Callable[[], None]) -> bool:
    """False if Wink is already open, after asking that copy to come forward."""
    if sys.platform != "win32":
        return True
    import ctypes
    from ctypes import wintypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateEventW.restype = wintypes.HANDLE
    kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel.SetEvent.argtypes = [wintypes.HANDLE]

    # The bell belongs to the first copy. Windows takes it away when that copy closes.
    bell = kernel.CreateEventW(None, False, False, NAME)
    if ctypes.get_last_error() == ALREADY_EXISTS:
        # Only the program just clicked may let another one take the front.
        ctypes.windll.user32.AllowSetForegroundWindow(ANY_PROGRAM)
        kernel.SetEvent(bell)
        return False

    def listen() -> None:
        while True:
            kernel.WaitForSingleObject(bell, FOREVER)
            when_opened_again()

    threading.Thread(target=listen, daemon=True).start()
    return True
