"""The single image container passed between pipeline stages."""

from __future__ import annotations

import time
from dataclasses import dataclass, field, replace

import numpy as np

from screenspy.errors import ImageError
from screenspy.imaging.geometry import Size


@dataclass(frozen=True)
class Frame:
    """A captured image plus the provenance the next stage needs.

    ``image`` is a BGR ``uint8`` array as produced by OpenCV. Its dimensions are
    the source of truth for size; nothing in ScreenSpy assumes 1920x1080.
    """

    image: np.ndarray
    source_id: str = "unknown"
    captured_at: float = field(default_factory=time.time)

    def __post_init__(self) -> None:
        if not isinstance(self.image, np.ndarray):
            raise ImageError("frame image must be a numpy array")
        if self.image.ndim != 3 or self.image.shape[2] != 3:
            raise ImageError(f"frame image must be HxWx3 BGR, got shape {self.image.shape}")
        if self.image.size == 0:
            raise ImageError("frame image is empty")

    @property
    def size(self) -> Size:
        height, width = self.image.shape[:2]
        return Size(width, height)

    @property
    def width(self) -> int:
        return self.image.shape[1]

    @property
    def height(self) -> int:
        return self.image.shape[0]

    def copy(self) -> Frame:
        """Detach from any buffer the camera driver may reuse."""
        return replace(self, image=self.image.copy())

    def derive(self, image: np.ndarray) -> Frame:
        """A new frame carrying the same provenance but a transformed image."""
        return replace(self, image=image)
