"""Shared fakes. No test in ``tests/unit`` may touch real hardware."""

from __future__ import annotations

import numpy as np
import pytest

from screenspy.imaging.frame import Frame
from screenspy.imaging.geometry import Size

HD = Size(1920, 1080)


def make_image(size: Size, value: int = 128) -> np.ndarray:
    return np.full((size.height, size.width, 3), value, dtype=np.uint8)


def make_frame(size: Size = HD, source_id: str = "test") -> Frame:
    return Frame(image=make_image(size), source_id=source_id)


class FakeVideoCapture:
    """Stands in for ``cv2.VideoCapture`` with configurable failure modes."""

    def __init__(
        self,
        delivered: Size | None = HD,
        opened: bool = True,
        fail_reads_after: int | None = None,
    ) -> None:
        self.delivered = delivered
        self._opened = opened
        self._fail_reads_after = fail_reads_after
        self.reads = 0
        self.released = False
        self.properties: dict[int, float] = {}

    def isOpened(self) -> bool:  # noqa: N802 - mirrors the OpenCV API
        return self._opened

    def read(self):
        if self._fail_reads_after is not None and self.reads >= self._fail_reads_after:
            self.reads += 1
            return False, None
        self.reads += 1
        assert self.delivered is not None
        return True, make_image(self.delivered)

    def set(self, prop_id: int, value: float) -> bool:
        self.properties[prop_id] = value
        return True

    def release(self) -> None:
        self.released = True
        self._opened = False


@pytest.fixture
def fake_capture_factory():
    """Builds a capture factory returning a preconfigured fake device."""

    def factory(**kwargs):
        capture = FakeVideoCapture(**kwargs)

        def make(index: int, backend_flag: int):
            capture.opened_with = (index, backend_flag)
            return capture

        make.capture = capture
        return make

    return factory
