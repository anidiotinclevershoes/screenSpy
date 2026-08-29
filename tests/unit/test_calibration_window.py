"""Corner picking through the Tk window. Skipped where no display exists."""

import os

import pytest
from tests.unit.test_calibration_rectify import ANGLED, photograph

from screenspy.imaging.geometry import Size

tk = pytest.importorskip("tkinter")

pytestmark = pytest.mark.skipif(
    not os.environ.get("DISPLAY") and os.name != "nt",
    reason="no display available for Tk",
)


@pytest.fixture
def window():
    from screenspy.ui.calibrate import CalibrationWindow

    root = tk.Tk()
    root.withdraw()
    frame = photograph(ANGLED, Size(1920, 1080))
    instance = CalibrationWindow(frame, master=root, view_bounds=Size(480, 270))
    yield instance
    root.destroy()


def click_corners(window, quad=ANGLED):
    for corner in quad.corners:
        window.add_point(
            round(corner.x * (window.view_size.width - 1)),
            round(corner.y * (window.view_size.height - 1)),
        )


def test_four_clicks_produce_a_rectified_full_resolution_screen(window):
    click_corners(window)
    rectified = window.apply()
    assert rectified is not None
    assert window.profile is not None
    assert rectified.size.width > 1000  # derived from the 1080p frame, not the 480px view
    assert "rectified" in window.status.get()


def test_clicks_are_stored_normalized_so_they_survive_the_downscaled_view(window):
    click_corners(window)
    assert window.profile is None
    window.apply()
    assert window.profile.corners.top_left.x == pytest.approx(ANGLED.top_left.x, abs=0.01)
    assert window.profile.corners.top_left.y == pytest.approx(ANGLED.top_left.y, abs=0.01)


def test_the_calibration_is_handed_to_the_next_stage(window):
    handed = []
    window.on_calibrated = lambda profile, frame: handed.append((profile, frame))
    click_corners(window)
    window.apply()
    assert handed and handed[0][1].size == window.rectified.size


def test_a_degenerate_selection_is_reported_not_applied(window):
    for _ in range(4):
        window.add_point(100, 100)
    assert window.apply() is None
    assert window.profile is None
    assert "invalid calibration" in window.status.get()


def test_reset_clears_the_selection(window):
    click_corners(window)
    window.apply()
    window.reset()
    assert window.points == []
    assert window.profile is None
    assert str(window.rectify_button["state"]) == "disabled"


def test_a_fifth_click_is_ignored(window):
    click_corners(window)
    window.add_point(5, 5)
    assert len(window.points) == 4
