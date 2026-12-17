import sys

import pytest

from wink import quiet, startup

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="these are about Windows")


def test_turns_on_and_off(monkeypatch: pytest.MonkeyPatch):
    assert sys.platform == "win32"
    import winreg

    monkeypatch.setattr(startup, "KEY", r"Software\Wink.Test")
    try:
        assert not startup.is_on()
        startup.turn(True)
        assert startup.is_on()
        startup.turn(False)
        startup.turn(False)  # twice is fine
        assert not startup.is_on()
    finally:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, startup.KEY)


def test_is_only_possible_for_the_installed_program():
    assert not startup.is_possible()


@pytest.mark.parametrize(
    ("battery", "taken", "bad"),
    [(False, False, False), (True, False, True), (False, True, True)],
)
def test_waits_on_battery_and_behind_a_full_screen(
    battery: bool, taken: bool, bad: bool, monkeypatch: pytest.MonkeyPatch
):
    quiet.is_a_bad_moment()  # the real questions to Windows do not fail
    monkeypatch.setattr(quiet, "_on_battery", lambda: battery)
    monkeypatch.setattr(quiet, "_screen_is_taken", lambda: taken)

    assert quiet.is_a_bad_moment() is bad
