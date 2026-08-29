"""A camera that generates frames instead of reading a device.

It exists so the whole pipeline (preview, freeze, hand-off to the next stage)
can be exercised on machines without a webcam, including CI. It implements the
same ``Camera`` protocol as the real one, so nothing downstream can tell the
difference.
"""

from __future__ import annotations

import itertools

import cv2
import numpy as np

from screenspy.camera.profile import CameraProfile, ResolutionOutcome
from screenspy.errors import CameraReadError
from screenspy.imaging.frame import Frame
from screenspy.imaging.geometry import Size

DEFAULT_TEXT_LINES = (
    "ScreenSpy synthetic camera",
    "The quick brown fox jumps over the lazy dog.",
    "0123456789 -- OCR target text",
)


def render_test_pattern(size: Size, tick: int = 0, lines=DEFAULT_TEXT_LINES) -> np.ndarray:
    """A monitor-like image: dark background, text, and a moving marker."""
    image = np.full((size.height, size.width, 3), 24, dtype=np.uint8)
    cv2.rectangle(image, (0, 0), (size.width - 1, size.height - 1), (90, 90, 90), 4)
    scale = size.height / 1080
    for row, text in enumerate(lines):
        origin = (int(60 * scale), int((160 + row * 90) * scale))
        cv2.putText(
            image,
            text,
            origin,
            cv2.FONT_HERSHEY_SIMPLEX,
            1.4 * scale,
            (235, 235, 235),
            max(1, int(3 * scale)),
            cv2.LINE_AA,
        )
    marker_x = int((tick * 17) % max(1, size.width - 40)) + 20
    cv2.circle(image, (marker_x, size.height - int(80 * scale)), int(18 * scale), (0, 180, 255), -1)
    return image


class SyntheticCamera:
    """Drop-in ``Camera`` producing a test pattern at the profile resolution."""

    def __init__(self, profile: CameraProfile | None = None, fail_after: int | None = None) -> None:
        self._profile = profile or CameraProfile(name="synthetic camera")
        self._resolution = self._profile.requested_resolution or Size(1920, 1080)
        self._fail_after = fail_after
        self._open = False
        self._ticks = itertools.count()
        self._reads = 0

    @property
    def profile(self) -> CameraProfile:
        return self._profile

    @property
    def is_open(self) -> bool:
        return self._open

    @property
    def resolution(self) -> Size:
        return self._resolution

    @property
    def resolution_outcome(self) -> ResolutionOutcome:
        return ResolutionOutcome.EXACT

    def open(self) -> None:
        self._open = True

    def read(self) -> Frame:
        if not self._open:
            raise CameraReadError("synthetic camera is not open")
        if self._fail_after is not None and self._reads >= self._fail_after:
            raise CameraReadError("synthetic camera was told to fail")
        self._reads += 1
        image = render_test_pattern(self._resolution, next(self._ticks))
        return Frame(image=image, source_id=self._profile.label)

    def close(self) -> None:
        self._open = False

    def __enter__(self) -> SyntheticCamera:
        self.open()
        return self

    def __exit__(self, *_exc_info: object) -> None:
        self.close()
