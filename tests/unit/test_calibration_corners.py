"""Corner selections that do not describe a monitor must be rejected clearly."""

import pytest

from screenspy.calibration import ScreenProfile
from screenspy.errors import ImageError
from screenspy.imaging.geometry import NormalizedPoint, Quad

TL = NormalizedPoint(0.1, 0.1)
TR = NormalizedPoint(0.9, 0.1)
BR = NormalizedPoint(0.9, 0.9)
BL = NormalizedPoint(0.1, 0.9)


def test_a_sensible_quad_is_accepted_and_knows_its_area():
    assert Quad(TL, TR, BR, BL).area == pytest.approx(0.64)


def test_self_crossing_corners_are_rejected():
    with pytest.raises(ImageError, match="self-crossing"):
        Quad(TL, TR, BL, BR)


def test_counter_clockwise_corners_are_rejected():
    with pytest.raises(ImageError, match="self-crossing"):
        Quad(TR, TL, BL, BR)


def test_collinear_corners_are_rejected():
    with pytest.raises(ImageError, match="self-crossing"):
        Quad(
            NormalizedPoint(0.1, 0.5),
            NormalizedPoint(0.5, 0.5),
            NormalizedPoint(0.9, 0.5),
            NormalizedPoint(0.5, 0.9),
        )


def test_duplicate_corners_are_rejected():
    with pytest.raises(ImageError, match="same place"):
        Quad(TL, TL, BR, BL)


def test_a_degenerate_pinprick_selection_is_rejected():
    with pytest.raises(ImageError, match="almost no area"):
        Quad(
            NormalizedPoint(0.500, 0.500),
            NormalizedPoint(0.510, 0.500),
            NormalizedPoint(0.510, 0.510),
            NormalizedPoint(0.500, 0.510),
        )


def test_corners_clicked_in_any_order_are_sorted():
    quad = Quad.from_points([BR, BL, TR, TL])
    assert quad.corners == (TL, TR, BR, BL)


def test_from_points_needs_exactly_four_corners():
    with pytest.raises(ImageError, match="exactly four corners"):
        Quad.from_points([TL, TR, BR])


def test_screen_profile_from_clicked_points_round_trips():
    profile = ScreenProfile.from_points("desk", [BL, TR, TL, BR])
    assert ScreenProfile.from_dict(profile.to_dict()) == profile
    assert profile.corners.top_left == TL
