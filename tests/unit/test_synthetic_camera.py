import pytest

from screenspy.camera.capture import capture_still
from screenspy.camera.profile import CameraProfile
from screenspy.camera.synthetic import SyntheticCamera
from screenspy.errors import CameraReadError
from screenspy.imaging.geometry import Size


@pytest.mark.parametrize("size", [Size(1280, 720), Size(1920, 1080), Size(3840, 2160)])
def test_synthetic_camera_honours_whatever_resolution_it_is_given(size):
    with SyntheticCamera(CameraProfile(requested_resolution=size)) as camera:
        assert camera.read().size == size


def test_frames_change_over_time_so_a_frozen_preview_is_detectable():
    with SyntheticCamera() as camera:
        first, second = camera.read(), camera.read()
    assert not (first.image == second.image).all()


def test_reading_before_open_fails():
    with pytest.raises(CameraReadError):
        SyntheticCamera().read()


def test_capture_still_works_against_the_synthetic_camera():
    camera = SyntheticCamera()
    frame = capture_still(camera)
    assert frame.size == Size(1920, 1080)
    assert frame.source_id == "synthetic camera"


def test_simulated_read_failure_propagates():
    camera = SyntheticCamera(fail_after=1)
    camera.open()
    camera.read()
    with pytest.raises(CameraReadError):
        camera.read()
