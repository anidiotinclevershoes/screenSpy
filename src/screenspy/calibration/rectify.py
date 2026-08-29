"""Turn the quadrilateral a camera sees into a flat, front-on screen image.

The corners live in normalized coordinates, so the same calibration rectifies a
1080p frame and a 4K frame of the same scene; only the output pixel count
changes. The output size is measured from the frame being rectified unless the
profile pins one.
"""

from __future__ import annotations

import cv2
import numpy as np

from screenspy.calibration.screen_profile import ScreenProfile
from screenspy.errors import ImageError
from screenspy.imaging.frame import Frame
from screenspy.imaging.geometry import Quad, Size


def rectified_size(quad: Quad, source: Size) -> Size:
    """Pixel size that preserves roughly the detail the camera actually resolved.

    Each output edge is the longer of the two source edges it came from, so
    rectification does not throw away pixels on the side of the screen nearest
    the camera.
    """
    top_left, top_right, bottom_right, bottom_left = _pixel_corners(quad, source)
    width = max(_distance(top_left, top_right), _distance(bottom_left, bottom_right))
    height = max(_distance(top_left, bottom_left), _distance(top_right, bottom_right))
    if width < 1.0 or height < 1.0:
        raise ImageError(
            f"the calibrated screen is smaller than a pixel in a {source} frame; "
            "recalibrate on a frame from this camera"
        )
    return Size(int(round(width)), int(round(height)))


def perspective_matrix(quad: Quad, source: Size, output: Size) -> np.ndarray:
    """The 3x3 transform mapping the calibrated quad onto a flat rectangle."""
    destination = np.array(
        [
            [0.0, 0.0],
            [output.width - 1.0, 0.0],
            [output.width - 1.0, output.height - 1.0],
            [0.0, output.height - 1.0],
        ],
        dtype=np.float32,
    )
    return cv2.getPerspectiveTransform(_pixel_corners(quad, source), destination)


def rectify(frame: Frame, profile: ScreenProfile) -> Frame:
    """Perspective-correct ``frame`` into a front-on image of the calibrated screen."""
    output = profile.output_size or rectified_size(profile.corners, frame.size)
    matrix = perspective_matrix(profile.corners, frame.size, output)
    warped = cv2.warpPerspective(
        frame.image,
        matrix,
        (output.width, output.height),
        flags=cv2.INTER_LINEAR,
    )
    return frame.derive(warped)


def _pixel_corners(quad: Quad, size: Size) -> np.ndarray:
    """Corners in continuous pixel coordinates; rounding here would cost accuracy."""
    return np.array(
        [[corner.x * (size.width - 1), corner.y * (size.height - 1)] for corner in quad.corners],
        dtype=np.float32,
    )


def _distance(first: np.ndarray, second: np.ndarray) -> float:
    return float(np.hypot(*(second - first)))
