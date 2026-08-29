"""Geometry expressed independently of any particular capture resolution.

Everything downstream of the camera (calibration corners, selected regions)
is stored in normalized 0..1 coordinates so that a 1080p capture today and a
4K capture later describe the same physical area.
"""

from __future__ import annotations

from dataclasses import dataclass

from screenspy.errors import ImageError


@dataclass(frozen=True)
class Size:
    """A pixel size. Always concrete, never assumed."""

    width: int
    height: int

    def __post_init__(self) -> None:
        if self.width <= 0 or self.height <= 0:
            raise ImageError(f"size must be positive, got {self.width}x{self.height}")

    @property
    def aspect_ratio(self) -> float:
        return self.width / self.height

    @property
    def pixels(self) -> int:
        return self.width * self.height

    def fit_within(self, bounds: Size) -> Size:
        """Largest size with this aspect ratio that fits inside ``bounds``.

        Used for preview scaling only; captured frames are never downscaled.
        """
        scale = min(bounds.width / self.width, bounds.height / self.height)
        return Size(max(1, int(self.width * scale)), max(1, int(self.height * scale)))

    def __str__(self) -> str:
        return f"{self.width}x{self.height}"


@dataclass(frozen=True)
class NormalizedPoint:
    """A point in 0..1 frame coordinates."""

    x: float
    y: float

    def __post_init__(self) -> None:
        for name, value in (("x", self.x), ("y", self.y)):
            if not 0.0 <= value <= 1.0:
                raise ImageError(f"{name} must be within 0..1, got {value}")

    def to_pixels(self, size: Size) -> tuple[int, int]:
        return (
            min(size.width - 1, int(round(self.x * size.width))),
            min(size.height - 1, int(round(self.y * size.height))),
        )


@dataclass(frozen=True)
class NormalizedRect:
    """An axis-aligned region in 0..1 frame coordinates."""

    x: float
    y: float
    width: float
    height: float

    def __post_init__(self) -> None:
        if self.width <= 0 or self.height <= 0:
            raise ImageError("normalized rect must have positive extent")
        if self.x < 0 or self.y < 0 or self.x + self.width > 1.0 or self.y + self.height > 1.0:
            raise ImageError("normalized rect must lie inside the 0..1 frame")

    @classmethod
    def from_pixels(
        cls, left: int, top: int, width: int, height: int, size: Size
    ) -> NormalizedRect:
        return cls(left / size.width, top / size.height, width / size.width, height / size.height)

    def to_pixels(self, size: Size) -> tuple[int, int, int, int]:
        """Return ``(left, top, width, height)`` clamped to at least one pixel."""
        left = int(round(self.x * size.width))
        top = int(round(self.y * size.height))
        width = max(1, int(round(self.width * size.width)))
        height = max(1, int(round(self.height * size.height)))
        width = min(width, size.width - left)
        height = min(height, size.height - top)
        return left, top, width, height


@dataclass(frozen=True)
class Quad:
    """Four normalized corners, ordered top-left, top-right, bottom-right, bottom-left.

    This is how a calibrated monitor will be stored: the camera sees the screen
    as an arbitrary quadrilateral, and calibration maps it back to a rectangle.
    """

    top_left: NormalizedPoint
    top_right: NormalizedPoint
    bottom_right: NormalizedPoint
    bottom_left: NormalizedPoint

    @property
    def corners(self) -> tuple[NormalizedPoint, ...]:
        return (self.top_left, self.top_right, self.bottom_right, self.bottom_left)

    def to_pixels(self, size: Size) -> list[tuple[int, int]]:
        return [corner.to_pixels(size) for corner in self.corners]
