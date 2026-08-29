"""Command line entry point: ``screenspy devices|preview|capture``."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

import cv2

from screenspy.camera.capture import Camera, OpenCVCamera, capture_still
from screenspy.camera.devices import DEFAULT_MAX_INDEX, enumerate_cameras
from screenspy.camera.profile import BACKENDS, DEFAULT_FOURCC, CameraProfile
from screenspy.camera.synthetic import SyntheticCamera
from screenspy.errors import ScreenSpyError
from screenspy.imaging.geometry import Size


def parse_resolution(value: str) -> Size:
    try:
        width, height = value.lower().split("x")
        return Size(int(width), int(height))
    except (ValueError, AttributeError) as error:
        raise argparse.ArgumentTypeError(
            f"resolution must look like 1920x1080, got {value!r}"
        ) from error


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="screenspy", description="ScreenSpy camera tools")
    parser.add_argument("--device", type=int, default=0, help="camera index (default: 0)")
    parser.add_argument(
        "--resolution",
        type=parse_resolution,
        default=None,
        help="requested capture resolution, e.g. 1920x1080 (default: 1920x1080)",
    )
    parser.add_argument(
        "--backend", choices=BACKENDS, default="auto", help="OpenCV capture backend"
    )
    parser.add_argument("--fourcc", default=DEFAULT_FOURCC, help="requested pixel format fourcc")
    parser.add_argument(
        "--strict-resolution",
        action="store_true",
        help="fail instead of accepting a resolution the camera substituted",
    )
    parser.add_argument(
        "--synthetic",
        action="store_true",
        help="use the generated test-pattern camera instead of real hardware",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)
    devices = subparsers.add_parser("devices", help="list webcams that respond")
    devices.add_argument("--max-index", type=int, default=DEFAULT_MAX_INDEX)
    subparsers.add_parser("preview", help="open the live preview window")
    capture = subparsers.add_parser("capture", help="capture one still frame")
    capture.add_argument("--output", required=True, help="path to write the captured frame to")
    return parser


def build_camera(args: argparse.Namespace) -> Camera:
    profile = CameraProfile(
        device_index=args.device,
        requested_resolution=args.resolution or CameraProfile().requested_resolution,
        fourcc=args.fourcc,
        backend=args.backend,
        strict_resolution=args.strict_resolution,
        name="synthetic camera" if args.synthetic else None,
    )
    return SyntheticCamera(profile) if args.synthetic else OpenCVCamera(profile)


def command_devices(args: argparse.Namespace) -> int:
    devices = enumerate_cameras(max_index=args.max_index)
    if not devices:
        print(
            f"no webcam responded on device indices 0..{args.max_index}",
            file=sys.stderr,
        )
        return 1
    for device in devices:
        print(device)
    return 0


def command_preview(args: argparse.Namespace) -> int:
    from screenspy.ui.preview import run_preview

    camera = build_camera(args)
    camera.open()
    print(f"{camera.profile.label} open at {camera.resolution}")
    run_preview(camera, on_capture=lambda frame: print(f"captured {frame.size} still"))
    return 0


def command_capture(args: argparse.Namespace) -> int:
    camera = build_camera(args)
    camera.open()
    try:
        frame = capture_still(camera)
    finally:
        camera.close()
    if not cv2.imwrite(args.output, frame.image):
        print(f"could not write {args.output}", file=sys.stderr)
        return 1
    print(f"captured {frame.size} from {frame.source_id} -> {args.output}")
    return 0


COMMANDS = {
    "devices": command_devices,
    "preview": command_preview,
    "capture": command_capture,
}


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return COMMANDS[args.command](args)
    except ScreenSpyError as error:
        print(f"screenspy: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
