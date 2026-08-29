"""Choosing which part of a frame to read.

Interactive selection is a later workstream; the interface and two trivial
non-interactive selectors exist now so the pipeline can be wired end to end.
"""

from __future__ import annotations

from typing import Protocol

from screenspy.imaging.frame import Frame
from screenspy.imaging.geometry import NormalizedRect

WHOLE_FRAME = NormalizedRect(0.0, 0.0, 1.0, 1.0)


class RegionSelector(Protocol):
    """Returns the region of a frame that should be read."""

    def select(self, frame: Frame) -> NormalizedRect: ...


class WholeFrameSelector:
    def select(self, frame: Frame) -> NormalizedRect:
        return WHOLE_FRAME


class FixedRegionSelector:
    """Always returns a preconfigured region; useful for tests and scripting."""

    def __init__(self, region: NormalizedRect) -> None:
        self._region = region

    def select(self, frame: Frame) -> NormalizedRect:
        return self._region
