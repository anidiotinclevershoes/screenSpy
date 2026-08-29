"""The seams downstream of the camera: they must be wired, not implemented."""

import pytest
from tests.conftest import make_frame

from screenspy.calibration import ScreenProfile
from screenspy.errors import OcrNotConfiguredError
from screenspy.imaging.geometry import NormalizedPoint, NormalizedRect, Quad, Size
from screenspy.imaging.transform import crop
from screenspy.ocr import NotConfiguredOcrProvider
from screenspy.output import MemoryClipboard
from screenspy.selection import FixedRegionSelector, WholeFrameSelector
from screenspy.textproc import normalize_ocr_text

QUAD = Quad(
    NormalizedPoint(0.05, 0.08),
    NormalizedPoint(0.94, 0.06),
    NormalizedPoint(0.95, 0.92),
    NormalizedPoint(0.06, 0.90),
)


def test_screen_profile_round_trips_without_pixel_assumptions():
    profile = ScreenProfile(name="desk monitor", corners=QUAD)
    restored = ScreenProfile.from_dict(profile.to_dict())
    assert restored == profile
    assert restored.output_size is None


def test_several_screen_profiles_can_coexist():
    profiles = [ScreenProfile(name=f"monitor {i}", corners=QUAD) for i in range(3)]
    assert len({profile.name for profile in profiles}) == 3


def test_screen_profile_corners_resolve_against_the_actual_frame_size():
    profile = ScreenProfile(name="m", corners=QUAD)
    assert profile.corners.to_pixels(Size(1920, 1080))[0] == (96, 86)
    assert profile.corners.to_pixels(Size(3840, 2160))[0] == (192, 173)


def test_selectors_produce_regions_a_frame_can_be_cropped_with():
    frame = make_frame(Size(1920, 1080))
    assert crop(frame, WholeFrameSelector().select(frame)).size == frame.size
    region = NormalizedRect(0.1, 0.1, 0.2, 0.2)
    assert crop(frame, FixedRegionSelector(region).select(frame)).size == Size(384, 216)


def test_missing_ocr_provider_refuses_rather_than_returning_empty_text():
    with pytest.raises(OcrNotConfiguredError):
        NotConfiguredOcrProvider().recognize(make_frame(Size(320, 240)))


def test_text_cleanup_is_deterministic_whitespace_only():
    raw = "Hello   world  \r\n\r\n\r\n  second line\t\t here \n"
    assert normalize_ocr_text(raw) == "Hello world\n\n second line here"


def test_clipboard_sink_records_what_would_be_copied():
    clipboard = MemoryClipboard()
    clipboard.copy_text("some text")
    assert clipboard.text == "some text"
