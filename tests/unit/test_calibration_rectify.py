"""Perspective correction: the frozen frame's monitor becomes a flat image."""

import cv2
import numpy as np
import pytest

from screenspy.calibration import ScreenProfile, perspective_matrix, rectified_size, rectify
from screenspy.errors import ImageError
from screenspy.imaging.frame import Frame
from screenspy.imaging.geometry import NormalizedPoint, Quad, Size

SCREEN_CONTENT = Size(800, 500)


def screen_content(size: Size = SCREEN_CONTENT) -> np.ndarray:
    """A flat 'monitor' with recognisable structure: corner blocks and text."""
    image = np.full((size.height, size.width, 3), 20, dtype=np.uint8)
    thickness = max(2, size.height // 25)
    image[:thickness, :] = (0, 0, 255)
    image[-thickness:, :] = (0, 255, 0)
    image[:, :thickness] = (255, 0, 0)
    image[:, -thickness:] = (0, 255, 255)
    cv2.putText(
        image,
        "SCREENSPY",
        (size.width // 8, size.height // 2),
        cv2.FONT_HERSHEY_SIMPLEX,
        size.height / 200,
        (255, 255, 255),
        2,
    )
    return image


def photograph(quad: Quad, frame_size: Size, content: np.ndarray | None = None) -> Frame:
    """Paste flat screen content into a frame as if photographed at an angle."""
    content = screen_content() if content is None else content
    height, width = content.shape[:2]
    source = np.array(
        [[0, 0], [width - 1, 0], [width - 1, height - 1], [0, height - 1]], dtype=np.float32
    )
    destination = np.array(quad.to_pixels(frame_size), dtype=np.float32)
    matrix = cv2.getPerspectiveTransform(source, destination)
    scene = np.full((frame_size.height, frame_size.width, 3), 60, dtype=np.uint8)
    warped = cv2.warpPerspective(content, matrix, (frame_size.width, frame_size.height))
    mask = cv2.warpPerspective(
        np.full((height, width), 255, dtype=np.uint8), matrix, (frame_size.width, frame_size.height)
    )
    scene[mask > 0] = warped[mask > 0]
    return Frame(image=scene, source_id="test camera")


ANGLED = Quad(
    NormalizedPoint(0.12, 0.18),
    NormalizedPoint(0.88, 0.10),
    NormalizedPoint(0.92, 0.86),
    NormalizedPoint(0.08, 0.80),
)


def similarity(first: np.ndarray, second: np.ndarray) -> float:
    """Correlation of two same-shaped images; 1.0 means identical structure."""
    a = first.astype(np.float64).ravel()
    b = second.astype(np.float64).ravel()
    return float(np.corrcoef(a, b)[0, 1])


def test_rectifying_an_angled_screen_recovers_the_flat_content():
    frame = photograph(ANGLED, Size(1920, 1080))
    profile = ScreenProfile(name="desk", corners=ANGLED, output_size=SCREEN_CONTENT)

    result = rectify(frame, profile)

    assert result.size == SCREEN_CONTENT
    assert similarity(result.image, screen_content()) > 0.95


def test_rectified_frame_keeps_the_source_provenance():
    frame = photograph(ANGLED, Size(1280, 720))
    result = rectify(frame, ScreenProfile(name="desk", corners=ANGLED))
    assert result.source_id == frame.source_id
    assert result.image is not frame.image


def test_output_size_is_derived_from_the_frame_when_not_pinned():
    profile = ScreenProfile(name="desk", corners=ANGLED)

    hd = rectify(photograph(ANGLED, Size(1920, 1080)), profile)
    uhd = rectify(photograph(ANGLED, Size(3840, 2160)), profile)

    assert hd.size.width == pytest.approx(uhd.size.width / 2, rel=0.02)
    assert hd.size.height == pytest.approx(uhd.size.height / 2, rel=0.02)


def test_one_calibration_serves_frames_of_different_resolutions():
    """The same normalized corners rectify a 1080p and a 4K view of one scene."""
    profile = ScreenProfile(name="desk", corners=ANGLED, output_size=SCREEN_CONTENT)

    from_hd = rectify(photograph(ANGLED, Size(1920, 1080)), profile)
    from_uhd = rectify(photograph(ANGLED, Size(3840, 2160)), profile)

    assert from_hd.size == from_uhd.size == SCREEN_CONTENT
    assert similarity(from_hd.image, from_uhd.image) > 0.95


def test_rectified_size_follows_the_camera_resolution():
    assert (
        rectified_size(ANGLED, Size(1920, 1080)).width
        > rectified_size(ANGLED, Size(1280, 720)).width
    )


def test_perspective_matrix_maps_the_corners_onto_the_rectangle():
    output = Size(400, 300)
    matrix = perspective_matrix(ANGLED, Size(1920, 1080), output)
    corners = np.array([[ANGLED.top_left.x * 1919, ANGLED.top_left.y * 1079]], dtype=np.float32)
    mapped = cv2.perspectiveTransform(corners.reshape(-1, 1, 2), matrix).reshape(-1, 2)
    assert mapped[0] == pytest.approx([0.0, 0.0], abs=0.5)


def test_a_screen_smaller_than_a_pixel_is_rejected():
    """A valid calibration applied to an absurdly small frame must fail loudly."""
    with pytest.raises(ImageError, match="smaller than a pixel"):
        rectified_size(ANGLED, Size(1, 1))
