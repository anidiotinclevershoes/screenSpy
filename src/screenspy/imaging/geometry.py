"""Geometry expressed independently of any particular capture resolution.

Everything downstream of the camera (calibration corners, selected regions)
is stored in normalized 0..1 coordinates so that a 1080p capture today and a
4K capture later describe the same physical area.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from screenspy.errors import ImageError

MIN_QUAD_AREA = 1e-3
"""Smallest fraction of the frame a calibrated quad may cover. Anything below
this is a mis-click rather than a monitor."""

MIN_CORNER_SEPARATION = 1e-3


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

    def __post_init__(self) -> None:
        self._reject_coincident_corners()
        self._reject_non_convex_or_crossing()
        if self.area < MIN_QUAD_AREA:
            raise ImageError(
                f"the four corners enclose almost no area ({self.area:.5f} of the frame); "
                "they do not describe a monitor"
            )

    def _reject_coincident_corners(self) -> None:
        points = self.corners
        for first in range(4):
            for second in range(first + 1, 4):
                a, b = points[first], points[second]
                if (
                    abs(a.x - b.x) < MIN_CORNER_SEPARATION
                    and abs(a.y - b.y) < MIN_CORNER_SEPARATION
                ):
                    raise ImageError(
                        f"corners {first + 1} and {second + 1} are in the same place; "
                        "pick four distinct monitor corners"
                    )

    def _reject_non_convex_or_crossing(self) -> None:
        points = self.corners
        crosses = [
            _cross(points[index], points[(index + 1) % 4], points[(index + 2) % 4])
            for index in range(4)
        ]
        if any(value <= 0 for value in crosses):
            raise ImageError(
                "the four corners do not form a convex quadrilateral in "
                "top-left, top-right, bottom-right, bottom-left order; "
                "the outline is self-crossing or the points are collinear"
            )

    @property
    def corners(self) -> tuple[NormalizedPoint, ...]:
        return (self.top_left, self.top_right, self.bottom_right, self.bottom_left)

    @property
    def area(self) -> float:
        """Shoelace area as a fraction of the whole frame."""
        points = self.corners
        total = 0.0
        for index in range(4):
            current, following = points[index], points[(index + 1) % 4]
            total += current.x * following.y - following.x * current.y
        return abs(total) / 2.0

    def to_pixels(self, size: Size) -> list[tuple[int, int]]:
        return [corner.to_pixels(size) for corner in self.corners]

    @classmethod
    def from_points(cls, points: Iterable[NormalizedPoint]) -> Quad:
        """Order four clicked points into top-left, top-right, bottom-right, bottom-left.

        The user should not have to click the corners in a prescribed order, so
        they are sorted here; genuinely bad selections still fail validation.
        """
        ordered: Sequence[NormalizedPoint] = list(points)
        if len(ordered) != 4:
            raise ImageError(f"a monitor needs exactly four corners, got {len(ordered)}")
        top, bottom = _split_top_and_bottom(ordered)
        top_left, top_right = sorted(top, key=lambda point: point.x)
        bottom_left, bottom_right = sorted(bottom, key=lambda point: point.x)
        return cls(top_left, top_right, bottom_right, bottom_left)


def _cross(origin: NormalizedPoint, first: NormalizedPoint, second: NormalizedPoint) -> float:
    """Z component of the cross product; positive turns are clockwise on screen."""
    return (first.x - origin.x) * (second.y - origin.y) - (first.y - origin.y) * (
        second.x - origin.x
    )


def _split_top_and_bottom(
    points: Sequence[NormalizedPoint],
) -> tuple[list[NormalizedPoint], list[NormalizedPoint]]:
    by_height = sorted(points, key=lambda point: point.y)
    return list(by_height[:2]), list(by_height[2:])
