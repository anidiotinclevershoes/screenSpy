import numpy as np
import pytest
from tests.conftest import make_frame, make_image

from screenspy.errors import ImageError
from screenspy.imaging.frame import Frame
from screenspy.imaging.geometry import NormalizedRect, Size
from screenspy.imaging.transform import crop, fit_preview, resize


def test_frame_reports_its_own_size_rather_than_an_assumed_one():
    for size in (Size(1920, 1080), Size(1280, 720), Size(3840, 2160)):
        assert make_frame(size).size == size


def test_frame_rejects_non_bgr_images():
    with pytest.raises(ImageError):
        Frame(image=np.zeros((10, 10), dtype=np.uint8))


def test_frame_copy_detaches_from_the_driver_buffer():
    frame = make_frame(Size(64, 48))
    copy = frame.copy()
    frame.image[0, 0] = 255
    assert copy.image[0, 0][0] != 255


def test_crop_keeps_native_resolution_pixels():
    frame = make_frame(Size(1920, 1080))
    cropped = crop(frame, NormalizedRect(0.5, 0.0, 0.5, 0.5))
    assert cropped.size == Size(960, 540)
    assert cropped.source_id == frame.source_id


def test_crop_of_a_4k_frame_yields_proportionally_more_pixels():
    region = NormalizedRect(0.25, 0.25, 0.25, 0.25)
    hd = crop(make_frame(Size(1920, 1080)), region).size
    uhd = crop(make_frame(Size(3840, 2160)), region).size
    assert uhd.width == hd.width * 2 and uhd.height == hd.height * 2


def test_fit_preview_only_downscales():
    small = make_image(Size(320, 240))
    assert fit_preview(small, Size(960, 540)).shape == small.shape
    assert fit_preview(make_image(Size(3840, 2160)), Size(960, 540)).shape[:2] == (540, 960)


def test_resize_returns_the_requested_size():
    assert resize(make_image(Size(100, 50)), Size(200, 100)).shape[:2] == (100, 200)
