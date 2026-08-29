"""Pure image transforms. No camera, no UI, no OCR knowledge."""

from __future__ import annotations

import cv2
import numpy as np

from screenspy.imaging.frame import Frame
from screenspy.imaging.geometry import NormalizedRect, Size


def crop(frame: Frame, region: NormalizedRect) -> Frame:
    """Crop a frame to a normalized region, at the frame's native resolution."""
    left, top, width, height = region.to_pixels(frame.size)
    return frame.derive(frame.image[top : top + height, left : left + width].copy())


def resize(image: np.ndarray, size: Size) -> np.ndarray:
    """Resize an image, choosing an interpolation appropriate to the direction.

    Only for display/preview: OCR must run on native-resolution pixels.
    """
    height, width = image.shape[:2]
    shrinking = size.width < width or size.height < height
    interpolation = cv2.INTER_AREA if shrinking else cv2.INTER_LINEAR
    return cv2.resize(image, (size.width, size.height), interpolation=interpolation)


def fit_preview(image: np.ndarray, bounds: Size) -> np.ndarray:
    """Scale an image down to fit ``bounds``, preserving aspect ratio.

    Never upscales: a preview larger than the captured frame would only invent
    detail and disguise a low-resolution capture mode.
    """
    height, width = image.shape[:2]
    source = Size(width, height)
    if width <= bounds.width and height <= bounds.height:
        return image
    return resize(image, source.fit_within(bounds))
