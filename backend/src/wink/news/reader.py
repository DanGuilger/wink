"""Who Wink tells the day to, as far as this computer says. It stays on this computer."""

import ctypes
import locale
import sys
from dataclasses import dataclass

INTERFACE_LANGUAGE = "en"


@dataclass(frozen=True)
class Reader:
    languages: tuple[str, ...] = (INTERFACE_LANGUAGE,)  # the ones they read, best first
    country: str = ""  # an ISO code, or nothing when there is no telling


def of_this_computer() -> Reader:
    """Their language and country in the system's settings, until there is a profile."""
    language, _, country = _system_locale().partition("-")
    languages = dict.fromkeys((INTERFACE_LANGUAGE, language.lower() or INTERFACE_LANGUAGE))
    return Reader(tuple(languages), (_system_region() or country).upper())


def _system_locale() -> str:
    """Like pt-BR."""
    if sys.platform == "win32":
        name = ctypes.create_unicode_buffer(85)
        ctypes.windll.kernel32.GetUserDefaultLocaleName(name, len(name))
        return name.value
    name = (locale.getlocale()[0] or "").replace("_", "-")
    return "" if name == "C" else name


def _system_region() -> str:
    """Windows knows the country apart from the language."""
    if sys.platform == "win32":
        name = ctypes.create_unicode_buffer(10)
        ctypes.windll.kernel32.GetUserDefaultGeoName(name, len(name))
        return name.value if len(name.value) == 2 else ""  # or it is a continent
    return ""
