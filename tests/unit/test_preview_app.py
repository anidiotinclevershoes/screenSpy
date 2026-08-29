"""Preview window behaviour, driven without a real camera.

Skipped where no display is available (e.g. headless CI); the camera and
imaging logic these tests sit on top of is covered without Tk elsewhere.
"""

import os

import pytest

from screenspy.camera.profile import CameraProfile
from screenspy.camera.synthetic import SyntheticCamera
from screenspy.imaging.geometry import Size

tk = pytest.importorskip("tkinter")

pytestmark = pytest.mark.skipif(
    not os.environ.get("DISPLAY") and os.name != "nt",
    reason="no display available for Tk",
)


@pytest.fixture
def app():
    from screenspy.ui.preview import PreviewApp

    root = tk.Tk()
    root.withdraw()
    camera = SyntheticCamera(CameraProfile(requested_resolution=Size(1920, 1080)))
    instance = PreviewApp(camera, master=root, preview_bounds=Size(320, 180))
    yield instance
    camera.close()
    root.destroy()


def test_capture_freezes_the_preview_and_keeps_full_resolution(app):
    app.start()
    frame = app.capture()
    assert frame.size == Size(1920, 1080)
    assert app.captured_frame is frame
    assert "frozen" in app.status.get()


def test_capture_notifies_the_next_pipeline_stage(app):
    captured = []
    app.on_capture = captured.append
    app.start()
    app.capture()
    assert captured and captured[0].size == Size(1920, 1080)


def test_resume_returns_to_live_preview(app):
    app.start()
    app.capture()
    app.resume()
    assert app.status.get().startswith("live")


def test_calibration_is_offered_only_once_a_frame_is_frozen(app):
    assert str(app.calibrate_button["state"]) == "disabled"
    app.start()
    app.capture()
    assert str(app.calibrate_button["state"]) == "normal"


def test_calibrating_from_the_preview_uses_the_frozen_full_resolution_frame(app):
    app.start()
    app.capture()
    window = app.calibrate()
    assert window is not None
    assert window.frame is app.captured_frame
    window.root.destroy()


def test_preview_image_is_downscaled_but_the_still_is_not(app):
    from screenspy.ui.preview import frame_to_photo

    frame = app.camera.__enter__().read()
    photo = frame_to_photo(frame, Size(320, 180))
    assert (photo.width(), photo.height()) == (320, 180)
    assert frame.size == Size(1920, 1080)
