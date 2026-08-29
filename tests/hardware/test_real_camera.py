"""Tests that need a webcam physically connected.

Excluded from the default run and from CI. Run them on the target machine:

    pytest -m hardware

Add any real-world camera failure you hit here (or as a saved fixture under
``tests/fixtures``) so it becomes a regression check.
"""

import pytest

from screenspy.camera.capture import OpenCVCamera, capture_still
from screenspy.camera.devices import enumerate_cameras, require_camera
from screenspy.camera.profile import DEFAULT_RESOLUTION, CameraProfile, ResolutionOutcome

pytestmark = pytest.mark.hardware


def test_at_least_one_camera_is_discoverable():
    devices = enumerate_cameras()
    assert devices, "no webcam responded; connect one before running hardware tests"
    for device in devices:
        print(device)


def test_camera_opens_and_delivers_frames_at_its_negotiated_resolution():
    profile = require_camera().to_profile()
    with OpenCVCamera(profile) as camera:
        frame = camera.read()
        assert frame.size == camera.resolution
        print(f"{camera.profile.label}: {camera.resolution} ({camera.resolution_outcome})")


def test_1080p_is_available_on_this_camera():
    """Informational: reports rather than fails when the device substitutes a mode."""
    profile = require_camera().to_profile(requested_resolution=DEFAULT_RESOLUTION)
    with OpenCVCamera(profile) as camera:
        if camera.resolution_outcome is not ResolutionOutcome.EXACT:
            pytest.skip(f"camera delivered {camera.resolution} instead of {DEFAULT_RESOLUTION}")
        assert camera.resolution == DEFAULT_RESOLUTION


def test_still_capture_returns_a_full_resolution_frame():
    with OpenCVCamera(CameraProfile()) as camera:
        still = capture_still(camera)
        assert still.size == camera.resolution
        assert still.image.mean() > 1, "frame is entirely black; check lens cap/exposure warm-up"
