import pytest

from screenspy.camera.devices import CameraDevice, enumerate_cameras, require_camera
from screenspy.errors import NoCameraFoundError
from screenspy.imaging.geometry import Size


def fake_probe(available: dict[int, Size]):
    def probe(index: int) -> CameraDevice | None:
        if index not in available:
            return None
        return CameraDevice(index=index, resolution=available[index])

    return probe


def test_enumeration_returns_only_devices_that_responded():
    devices = enumerate_cameras(
        max_index=4, probe=fake_probe({0: Size(1920, 1080), 3: Size(640, 480)})
    )
    assert [device.index for device in devices] == [0, 3]
    assert devices[0].resolution == Size(1920, 1080)


def test_enumeration_does_not_stop_at_the_first_gap():
    devices = enumerate_cameras(max_index=3, probe=fake_probe({2: Size(1280, 720)}))
    assert [device.index for device in devices] == [2]


def test_no_cameras_is_an_explicit_failure_not_an_empty_success():
    with pytest.raises(NoCameraFoundError, match="no webcam responded"):
        require_camera(max_index=2, probe=fake_probe({}))


def test_require_camera_returns_the_first_device():
    device = require_camera(max_index=3, probe=fake_probe({1: Size(1920, 1080)}))
    assert device.index == 1


def test_device_converts_to_a_reusable_profile():
    profile = CameraDevice(index=2, resolution=Size(1920, 1080), name="C920").to_profile(
        backend="dshow"
    )
    assert (profile.device_index, profile.name, profile.backend) == (2, "C920", "dshow")
