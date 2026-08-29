import pytest

from screenspy.camera.profile import (
    DEFAULT_RESOLUTION,
    CameraProfile,
    ResolutionOutcome,
    evaluate_resolution,
)
from screenspy.errors import UnsupportedResolutionError
from screenspy.imaging.geometry import Size


def test_default_profile_requests_1080p_without_requiring_it():
    profile = CameraProfile()
    assert profile.requested_resolution == DEFAULT_RESOLUTION
    assert profile.strict_resolution is False


@pytest.mark.parametrize(
    "kwargs",
    [
        {"device_index": -1},
        {"backend": "directshow"},
        {"fourcc": "MJP"},
        {"warmup_frames": -1},
    ],
)
def test_profile_rejects_nonsense_configuration(kwargs):
    with pytest.raises(ValueError):
        CameraProfile(**kwargs)


def test_profiles_are_independent_values():
    base = CameraProfile(device_index=1)
    uhd = base.with_resolution(Size(3840, 2160))
    assert base.requested_resolution == DEFAULT_RESOLUTION
    assert uhd.requested_resolution == Size(3840, 2160)
    assert uhd.device_index == 1


def test_label_falls_back_to_the_device_index():
    assert CameraProfile(device_index=2).label == "camera 2"
    assert CameraProfile(name="Logitech C920").label == "Logitech C920"


def test_exact_match_when_the_camera_honours_the_request():
    outcome = evaluate_resolution(Size(1920, 1080), Size(1920, 1080))
    assert outcome is ResolutionOutcome.EXACT


def test_substituted_resolution_is_reported_not_ignored():
    assert evaluate_resolution(Size(1920, 1080), Size(1280, 720)) is ResolutionOutcome.LOWER
    assert evaluate_resolution(Size(1920, 1080), Size(3840, 2160)) is ResolutionOutcome.HIGHER


def test_strict_mode_turns_a_substituted_resolution_into_an_error():
    with pytest.raises(UnsupportedResolutionError) as error:
        evaluate_resolution(Size(1920, 1080), Size(640, 480), strict=True, label="camera 0")
    assert "640x480" in str(error.value)


def test_no_request_means_whatever_the_camera_gives_is_correct():
    assert evaluate_resolution(None, Size(640, 480), strict=True) is ResolutionOutcome.EXACT
