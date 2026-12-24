"""WardSpire: Hebrew text in the order pygame should draw it.

pygame draws a string's characters from left to right, in the order they are stored, and
Hebrew is stored in reading order, right to left. `visual()` reorders a line the way a browser
would show it, following the Unicode Bidirectional Algorithm for a line that starts right to
left: Hebrew runs are reversed, Latin words and numbers inside them stay left to right, the
spaces and punctuation between take the direction around them, and brackets turn to face the
right way. "קומה 131 · 7" keeps its numbers apart, while "Pip, Rook" stays one English run.

This covers what the game writes: Hebrew sentences with names, numbers, keys and notation in
them, on one line and at one level. Hebrew needs no shaping, since its letters don't join. A
line with no Hebrew comes back as it is.

The game marks a run that must stay left to right, such as a signed number (+40), with the
isolates U+2066 and U+2069, as the browser pages do. Each is ordered as one block, and the marks
are taken out, since a font has no glyph for them.
"""

from __future__ import annotations

import re

LTR_ISOLATE, POP_ISOLATE = "\u2066", "\u2069"
# The right to left and left to right marks carry no glyph here
MARKS = "\u200e\u200f"
HEBREW = re.compile(r"[\u0590-\u05ff\ufb1d-\ufb4f]")
MIRRORED = str.maketrans("()[]{}<>", ")(][}{><")
_ISOLATE = re.compile(rf"{LTR_ISOLATE}[^{POP_ISOLATE}]*(?:{POP_ISOLATE}|$)")


def has_hebrew(text: str) -> bool:
    """Whether a text has a Hebrew letter in it."""
    return HEBREW.search(text) is not None


def _kind(char: str) -> str:
    """A character's bidirectional type, as far as the game's text needs it."""
    if HEBREW.match(char):
        return "R"
    if char.isdigit():
        return "EN"
    if char.isalpha():
        return "L"
    if char in "+-\u2212":
        return "ES"
    if char in "%\u00b0#$\u20aa":
        return "ET"
    if char in ",.:/":
        return "CS"
    return "ON"


def visual(text: str) -> str:
    """A line in the order to draw it from left to right."""
    text = text.translate({ord(mark): None for mark in MARKS})
    if not has_hebrew(text):
        return text.replace(LTR_ISOLATE, "").replace(POP_ISOLATE, "")
    # Units to order: single characters, and each isolate's text as one left to right block
    units: list[str] = []
    kinds: list[str] = []
    last = 0
    for match in _ISOLATE.finditer(text):
        for char in text[last : match.start()]:
            units.append(char)
            kinds.append(_kind(char))
        units.append(match.group().strip(LTR_ISOLATE + POP_ISOLATE))
        kinds.append("ISO")
        last = match.end()
    for char in text[last:]:
        units.append(char)
        kinds.append(_kind(char))
    count = len(kinds)
    # A sign or a separator between two digits belongs to the number (1,234, 1.5), and so do
    # the terminators right next to one (70%). What is left of them is neutral
    for i in range(1, count - 1):
        if kinds[i] in ("ES", "CS") and kinds[i - 1] == kinds[i + 1] == "EN":
            kinds[i] = "EN"
    for i in range(count):
        if kinds[i] == "ET":
            j = i
            while j < count and kinds[j] == "ET":
                j += 1
            if (i > 0 and kinds[i - 1] == "EN") or (j < count and kinds[j] == "EN"):
                for k in range(i, j):
                    kinds[k] = "EN"
    kinds = ["ON" if kind in ("ES", "CS", "ET") else kind for kind in kinds]
    # A number after a Latin word, with no Hebrew between, reads with it (Version 1.0)
    strong = "R"
    for i, kind in enumerate(kinds):
        if kind in ("L", "R"):
            strong = kind
        elif kind == "EN" and strong == "L":
            kinds[i] = "L"
    # Neutrals between two runs of the same direction take it, where a number counts as right
    # to left. Any other neutral takes the line's direction, right to left
    i = 0
    while i < count:
        if kinds[i] not in ("ON", "ISO"):
            i += 1
            continue
        j = i
        while j < count and kinds[j] in ("ON", "ISO"):
            j += 1
        before = "R" if i == 0 or kinds[i - 1] in ("R", "EN") else "L"
        after = "R" if j == count or kinds[j] in ("R", "EN") else "L"
        for k in range(i, j):
            if kinds[k] == "ON":
                kinds[k] = "L" if before == after == "L" else "R"
        i = j
    # Levels: 1 for right to left, 2 for left to right inside it. Reversing every run at
    # level 2, then the whole line, leaves those runs left to right and the rest reversed
    levels = [1 if kind == "R" else 2 for kind in kinds]
    order = list(range(count))
    i = 0
    while i < count:
        if levels[i] == 2:
            j = i
            while j < count and levels[j] == 2:
                j += 1
            order[i:j] = order[i:j][::-1]
            i = j
        else:
            i += 1
    order.reverse()
    return "".join(units[k].translate(MIRRORED) if levels[k] == 1 else units[k] for k in order)
