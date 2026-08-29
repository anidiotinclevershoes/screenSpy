"""Exercise the real OpenCV capture code path without a webcam.

``OpenCVCamera`` takes a capture factory, so a generated MJPG video file can
stand in for a device. This covers the parts fakes cannot: real decoding, real
frame buffers, and the fact that resolution is measured from decoded pixels.
"""

import cv2
import pytest

from screenspy.camera.capture import OpenCVCamera, capture_still
from screenspy.camera.profile import CameraProfile, ResolutionOutcome
from screenspy.camera.synthetic import render_test_pattern
from screenspy.errors import CameraOpenError
from screenspy.imaging.geometry import Size


@pytest.fixture
def video_file(tmp_path):
    def make(size: Size, frames: int = 12) -> str:
        path = tmp_path / f"clip_{size.width}x{size.height}.avi"
        writer = cv2.VideoWriter(
            str(path), cv2.VideoWriter_fourcc(*"MJPG"), 30.0, (size.width, size.height)
        )
        assert writer.isOpened(), "OpenCV could not create an MJPG writer"
        for tick in range(frames):
            writer.write(render_test_pattern(size, tick))
        writer.release()
        return str(path)

    return make


def camera_for(path: str, profile: CameraProfile | None = None) -> OpenCVCamera:
    return OpenCVCamera(
        profile or CameraProfile(), capture_factory=lambda index, flag: cv2.VideoCapture(path)
    )


@pytest.mark.parametrize("size", [Size(1920, 1080), Size(1280, 720), Size(3840, 2160)])
def test_resolution_is_measured_from_decoded_frames(video_file, size):
    with camera_for(video_file(size)) as camera:
        assert camera.resolution == size
        assert camera.read().size == size


def test_still_capture_matches_the_source_resolution(video_file):
    with camera_for(video_file(Size(1920, 1080))) as camera:
        still = capture_still(camera)
        assert still.size == Size(1920, 1080)
        assert still.image.mean() > 1


def test_1080p_request_is_reported_as_exact(video_file):
    with camera_for(video_file(Size(1920, 1080))) as camera:
        assert camera.resolution_outcome is ResolutionOutcome.EXACT


def test_a_missing_source_is_an_open_error(tmp_path):
    camera = OpenCVCamera(
        CameraProfile(),
        capture_factory=lambda index, flag: cv2.VideoCapture(str(tmp_path / "nope.avi")),
    )
    with pytest.raises(CameraOpenError):
        camera.open()
