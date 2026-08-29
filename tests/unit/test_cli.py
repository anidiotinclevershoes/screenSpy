import argparse

import cv2
import pytest

from screenspy import cli
from screenspy.camera.devices import CameraDevice
from screenspy.camera.synthetic import SyntheticCamera
from screenspy.errors import NoCameraFoundError
from screenspy.imaging.geometry import Size


def test_resolution_parsing_accepts_any_mode():
    assert cli.parse_resolution("3840x2160") == Size(3840, 2160)
    with pytest.raises(argparse.ArgumentTypeError):
        cli.parse_resolution("1080p")


def test_synthetic_flag_selects_the_generated_camera():
    args = cli.build_parser().parse_args(["--synthetic", "--resolution", "1280x720", "preview"])
    camera = cli.build_camera(args)
    assert isinstance(camera, SyntheticCamera)
    assert camera.resolution == Size(1280, 720)


def test_devices_command_lists_what_it_found(monkeypatch, capsys):
    monkeypatch.setattr(
        cli, "enumerate_cameras", lambda max_index: [CameraDevice(0, Size(1920, 1080))]
    )
    assert cli.main(["devices"]) == 0
    assert "[0] camera 0 (1920x1080)" in capsys.readouterr().out


def test_devices_command_reports_when_there_is_no_camera(monkeypatch, capsys):
    monkeypatch.setattr(cli, "enumerate_cameras", lambda max_index: [])
    assert cli.main(["devices"]) == 1
    assert "no webcam responded" in capsys.readouterr().err


def test_camera_errors_exit_non_zero_with_a_message(monkeypatch, capsys):
    def explode(**_kwargs):
        raise NoCameraFoundError("nothing plugged in")

    monkeypatch.setattr(cli, "enumerate_cameras", explode)
    assert cli.main(["devices"]) == 2
    assert "screenspy: nothing plugged in" in capsys.readouterr().err


def test_capture_command_writes_a_full_resolution_still(tmp_path, capsys):
    output = tmp_path / "still.png"
    exit_code = cli.main(
        ["--synthetic", "--resolution", "1920x1080", "capture", "--output", str(output)]
    )
    assert exit_code == 0
    assert "captured 1920x1080" in capsys.readouterr().out
    assert cv2.imread(str(output)).shape[:2] == (1080, 1920)
