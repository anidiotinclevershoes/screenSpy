"""Tidying recognized text before it reaches the clipboard.

Deterministic string handling only. Anything that guesses at intent belongs in
a later workstream with regression fixtures behind it.
"""

from __future__ import annotations

import re

_TRAILING_SPACE = re.compile(r"[ \t]+$", re.MULTILINE)
_REPEATED_BLANK_LINES = re.compile(r"\n{3,}")
_INTERNAL_RUNS = re.compile(r"[ \t]{2,}")


def normalize_ocr_text(text: str, *, collapse_spaces: bool = True) -> str:
    """Normalize line endings and whitespace without altering the words."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    if collapse_spaces:
        normalized = _INTERNAL_RUNS.sub(" ", normalized)
    normalized = _TRAILING_SPACE.sub("", normalized)
    normalized = _REPEATED_BLANK_LINES.sub("\n\n", normalized)
    return normalized.strip()
