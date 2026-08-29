import pytest

from screenspy.errors import ImageError
from screenspy.imaging.geometry import NormalizedPoint, NormalizedRect, Quad, Size


def test_size_rejects_non_positive_dimensions():
    with pytest.raises(ImageError):
        Size(0, 1080)


def test_fit_within_preserves_aspect_ratio_for_any_source_resolution():
    for source in (Size(1920, 1080), Size(3840, 2160), Size(1280, 720)):
        fitted = source.fit_within(Size(960, 540))
        assert fitted == Size(960, 540)
        assert fitted.aspect_ratio == pytest.approx(source.aspect_ratio)


def test_fit_within_does_not_upscale_beyond_bounds():
    assert Size(4096, 2160).fit_within(Size(800, 800)) == Size(800, 421)


def test_normalized_rect_maps_to_pixels_at_any_resolution():
    region = NormalizedRect(0.25, 0.5, 0.5, 0.25)
    assert region.to_pixels(Size(1920, 1080)) == (480, 540, 960, 270)
    assert region.to_pixels(Size(3840, 2160)) == (960, 1080, 1920, 540)


def test_normalized_rect_round_trips_from_pixels():
    size = Size(1920, 1080)
    region = NormalizedRect.from_pixels(100, 200, 640, 360, size)
    assert region.to_pixels(size) == (100, 200, 640, 360)


def test_normalized_rect_must_stay_inside_the_frame():
    with pytest.raises(ImageError):
        NormalizedRect(0.8, 0.0, 0.5, 0.5)


def test_normalized_point_rejects_out_of_range_values():
    with pytest.raises(ImageError):
        NormalizedPoint(1.2, 0.5)


def test_quad_corners_scale_with_frame_size():
    quad = Quad(
        NormalizedPoint(0.1, 0.1),
        NormalizedPoint(0.9, 0.1),
        NormalizedPoint(0.9, 0.9),
        NormalizedPoint(0.1, 0.9),
    )
    assert quad.to_pixels(Size(1920, 1080))[0] == (192, 108)
    assert quad.to_pixels(Size(3840, 2160))[0] == (384, 216)
