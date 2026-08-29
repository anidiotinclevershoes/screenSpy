"""Camera discovery, configuration and capture."""

from screenspy.camera.capture import Camera, OpenCVCamera, capture_still
from screenspy.camera.devices import CameraDevice, enumerate_cameras
from screenspy.camera.profile import CameraProfile, ResolutionOutcome, evaluate_resolution
from screenspy.camera.synthetic import SyntheticCamera

__all__ = [
    "Camera",
    "CameraDevice",
    "CameraProfile",
    "OpenCVCamera",
    "ResolutionOutcome",
    "SyntheticCamera",
    "capture_still",
    "enumerate_cameras",
    "evaluate_resolution",
]
