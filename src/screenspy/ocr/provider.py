"""The seam an OCR engine plugs into.

An OCR provider receives an already-corrected, already-cropped frame. It knows
nothing about cameras, calibration or which physical monitor the pixels came
from, which is what keeps multi-monitor support a later change rather than a
rewrite. No engine is wired up in this workstream.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from screenspy.errors import OcrNotConfiguredError
from screenspy.imaging.frame import Frame


@dataclass(frozen=True)
class OcrResult:
    """Recognized text plus whatever the engine could tell us about it."""

    text: str
    lines: tuple[str, ...] = ()
    confidence: float | None = None
    engine: str = "unknown"
    details: dict = field(default_factory=dict)


class OcrProvider(Protocol):
    """Turns pixels into text. Local implementations only for V1."""

    @property
    def name(self) -> str: ...

    def recognize(self, frame: Frame) -> OcrResult: ...


class NotConfiguredOcrProvider:
    """Placeholder that fails loudly rather than returning empty text."""

    @property
    def name(self) -> str:
        return "not-configured"

    def recognize(self, frame: Frame) -> OcrResult:
        raise OcrNotConfiguredError(
            "no OCR provider is configured; ScreenSpy V1 foundation stops at frame capture"
        )
