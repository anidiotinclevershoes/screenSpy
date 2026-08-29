"""How a calibrated monitor is described.

The data model exists now so later work only has to add the transform, not
reshape the pipeline. Corners are normalized to the camera frame, so the same
profile stays valid if the camera is later run at 4K, and several profiles can
coexist when more than one monitor is calibrated.

The transform that uses this data lives in ``calibration.rectify``.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from screenspy.imaging.geometry import NormalizedPoint, Quad, Size


@dataclass(frozen=True)
class ScreenProfile:
    """One monitor as seen by one camera."""

    name: str
    corners: Quad
    output_size: Size | None = None
    """Pixel size of the corrected image; ``None`` means derive it from the
    captured frame so resolution is never hard-coded."""

    @classmethod
    def from_points(
        cls,
        name: str,
        points: Iterable[NormalizedPoint],
        output_size: Size | None = None,
    ) -> ScreenProfile:
        """Build a profile from four corners clicked in any order."""
        return cls(name=name, corners=Quad.from_points(points), output_size=output_size)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "corners": [[point.x, point.y] for point in self.corners.corners],
            "output_size": (
                None
                if self.output_size is None
                else [self.output_size.width, self.output_size.height]
            ),
        }

    @classmethod
    def from_dict(cls, data: dict) -> ScreenProfile:
        points = [NormalizedPoint(float(x), float(y)) for x, y in data["corners"]]
        if len(points) != 4:
            raise ValueError("a screen profile needs exactly four corners")
        output = data.get("output_size")
        return cls(
            name=data["name"],
            corners=Quad(*points),
            output_size=None if output is None else Size(int(output[0]), int(output[1])),
        )
