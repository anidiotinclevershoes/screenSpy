import cv2
import pytest

from screenspy.camera.capture import OpenCVCamera, capture_still
from screenspy.camera.profile import CameraProfile, ResolutionOutcome
from screenspy.errors import CameraOpenError, CameraReadError, UnsupportedResolutionError
from screenspy.imaging.geometry import Size


def test_open_measures_resolution_from_a_real_frame(fake_capture_factory):
    factory = fake_capture_factory(delivered=Size(1280, 720))
    camera = OpenCVCamera(CameraProfile(), capture_factory=factory)
    camera.open()
    assert camera.resolution == Size(1280, 720)
    assert camera.resolution_outcome is ResolutionOutcome.LOWER


def test_open_requests_the_configured_mode(fake_capture_factory):
    factory = fake_capture_factory()
    OpenCVCamera(
        CameraProfile(device_index=2, requested_resolution=Size(1920, 1080), backend="dshow"),
        capture_factory=factory,
    ).open()
    assert factory.capture.properties[cv2.CAP_PROP_FRAME_WIDTH] == 1920
    assert factory.capture.properties[cv2.CAP_PROP_FRAME_HEIGHT] == 1080
    assert cv2.CAP_PROP_FOURCC in factory.capture.properties
    assert factory.capture.opened_with == (2, cv2.CAP_DSHOW)


def test_unavailable_device_raises_instead_of_returning_a_dead_camera(fake_capture_factory):
    camera = OpenCVCamera(CameraProfile(), capture_factory=fake_capture_factory(opened=False))
    with pytest.raises(CameraOpenError, match="in use by another application"):
        camera.open()
    assert camera.is_open is False


def test_a_camera_that_opens_but_never_delivers_frames_fails_loudly(fake_capture_factory):
    factory = fake_capture_factory(fail_reads_after=0)
    camera = OpenCVCamera(CameraProfile(), capture_factory=factory)
    with pytest.raises(CameraReadError, match="no frame"):
        camera.open()
    assert camera.is_open is False
    assert factory.capture.released is True


def test_strict_mode_rejects_a_substituted_resolution_at_open(fake_capture_factory):
    camera = OpenCVCamera(
        CameraProfile(strict_resolution=True),
        capture_factory=fake_capture_factory(delivered=Size(640, 480)),
    )
    with pytest.raises(UnsupportedResolutionError):
        camera.open()


def test_reading_a_closed_camera_is_an_error():
    with pytest.raises(CameraReadError, match="not open"):
        OpenCVCamera().read()


def test_resolution_is_unavailable_before_open():
    with pytest.raises(CameraOpenError):
        _ = OpenCVCamera().resolution


def test_context_manager_releases_the_device(fake_capture_factory):
    factory = fake_capture_factory()
    with OpenCVCamera(CameraProfile(), capture_factory=factory):
        pass
    assert factory.capture.released is True


def test_capture_still_returns_a_detached_full_resolution_frame(fake_capture_factory):
    factory = fake_capture_factory(delivered=Size(1920, 1080))
    camera = OpenCVCamera(CameraProfile(), capture_factory=factory)
    frame = capture_still(camera, settle_frames=2)
    assert frame.size == Size(1920, 1080)
    assert frame.image.base is None


def test_capture_still_opens_the_camera_when_needed(fake_capture_factory):
    camera = OpenCVCamera(CameraProfile(), capture_factory=fake_capture_factory())
    assert capture_still(camera).size == Size(1920, 1080)
    assert camera.is_open


def test_capture_still_surfaces_a_mid_session_disconnect(fake_capture_factory):
    factory = fake_capture_factory(fail_reads_after=6)
    camera = OpenCVCamera(CameraProfile(warmup_frames=3), capture_factory=factory)
    camera.open()
    with pytest.raises(CameraReadError, match="disconnected"):
        capture_still(camera, settle_frames=10)
