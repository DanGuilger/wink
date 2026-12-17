"""Chooses how much of a story to show.

A topic has to say enough to judge it without opening it, and little enough to take in
at a glance: about ten seconds of reading, which is 40 words.
"""

import re

GLANCE_WORDS = 40
ENOUGH_WORDS = 14  # a shorter first sentence rarely says what happened
END = re.compile(
    r"(?<=[.!?…])(?<!U\.S\.)(?<!U\.K\.)[\"”’)]?\s+(?=[\"“‘(]?[^\W\d_]*[A-ZÀ-Ý0-9])"
)
LEFTOVERS = re.compile(
    r"""
    \s*( \[(…|\.\.\.|&hellip;)\] | (Continue|Keep)\ reading.*$ | Read\ (more|the\ full).*$
       | The\ post\ .*\ appeared\ first\ on\ .*$ | O\ post\ .*\ apareceu\ primeiro\ em\ .*$
       | Leia\ (mais|também).*$ | Comments?$ | \bmore…$ )
    """,
    re.VERBOSE,
)


def glance(summary: str, title: str = "") -> str:
    """The first sentences that fit, whole. Empty when there is nothing to add."""
    text = LEFTOVERS.sub("", summary).strip()
    if title and text.casefold().startswith(title.casefold()):
        text = text[len(title) :].lstrip(" .:–—-")
    if not text:
        return ""
    taken: list[str] = []
    words = 0
    for sentence in END.split(text):
        length = len(sentence.split())
        if taken and words + length > GLANCE_WORDS:
            break
        if not taken and length > GLANCE_WORDS:
            return " ".join(sentence.split()[:GLANCE_WORDS]).rstrip(" ,;:–—-") + "…"
        taken.append(sentence)
        words += length
        if words >= ENOUGH_WORDS and len(taken) >= 2:
            break
    result = " ".join(taken)
    return result if result.endswith((".", "!", "?", "…", "”", '"')) else result + "…"
