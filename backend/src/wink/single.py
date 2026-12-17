"""Keeps Wink to one open copy, and lets another one talk to it.

Opening Wink again brings back the one already open, and `Wink.exe --leave` sends it away.
"""

import sys
import threading
import time
from collections.abc import Callable
from typing import Any

NAME = "Local\\Wink.Open"  # one per person logged in to the computer
LEAVE = "Local\\Wink.Leave"
ALREADY_EXISTS = 183
FOREVER = 0xFFFFFFFF
ANY_PROGRAM = -1
MAY_RING = 0x0002
PATIENCE = 15.0  # seconds for the other copy to be gone


def is_first(when_opened_again: Callable[[], None], when_sent_away: Callable[[], None]) -> bool:
    """False if Wink is already open, after asking that copy to come forward."""
    if sys.platform != "win32":
        return True
    import ctypes

    kernel = _kernel()
    # The bells belong to the first copy. Windows takes them away when that copy closes.
    bell = kernel.CreateEventW(None, False, False, NAME)
    if ctypes.get_last_error() == ALREADY_EXISTS:
        # Only the program just clicked may let another one take the front.
        ctypes.windll.user32.AllowSetForegroundWindow(ANY_PROGRAM)
        kernel.SetEvent(bell)
        kernel.CloseHandle(bell)
        return False

    def listen(bell: Any, answer: Callable[[], None]) -> None:
        while True:
            kernel.WaitForSingleObject(bell, FOREVER)
            answer()

    for rung, answer in (
        (bell, when_opened_again),
        (kernel.CreateEventW(None, False, False, LEAVE), when_sent_away),
    ):
        threading.Thread(target=listen, args=(rung, answer), daemon=True).start()
    return True


def send_away() -> bool:
    """Ask the open copy to leave, and wait until it is gone. True if nobody is left."""
    if sys.platform != "win32":
        return True
    kernel = _kernel()
    end = time.monotonic() + PATIENCE
    while bell := kernel.OpenEventW(MAY_RING, False, LEAVE):
        kernel.SetEvent(bell)
        kernel.CloseHandle(bell)
        if time.monotonic() > end:
            return False
        time.sleep(0.2)
    return True


def _kernel() -> Any:
    assert sys.platform == "win32"
    import ctypes
    from ctypes import wintypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateEventW.restype = wintypes.HANDLE
    kernel.OpenEventW.restype = wintypes.HANDLE
    kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel.SetEvent.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    return kernel
