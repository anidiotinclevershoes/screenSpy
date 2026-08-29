"""Discovering which capture devices exist.

OpenCV has no enumeration API, so discovery means probing indices until they
stop opening. The probe is injectable so the scan logic can be tested without
hardware.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace

from screenspy.camera.capture import OpenCVCamera
from screenspy.camera.profile import CameraProfile
from screenspy.errors import CameraError, NoCameraFoundError
from screenspy.imaging.geometry import Size

#: How many device indices to probe. Windows rarely assigns above this.
DEFAULT_MAX_INDEX = 5

DeviceProbe = Callable[[int], "CameraDevice | None"]


@dataclass(frozen=True)
class CameraDevice:
    """A device that was opened successfully at least once."""

    index: int
    resolution: Size
    name: str | None = None

    @property
    def label(self) -> str:
        return self.name or f"camera {self.index}"

    def to_profile(self, **overrides) -> CameraProfile:
        return CameraProfile(device_index=self.index, name=self.name, **overrides)

    def __str__(self) -> str:
        return f"[{self.index}] {self.label} ({self.resolution})"


def probe_device(index: int, profile: CameraProfile | None = None) -> CameraDevice | None:
    """Open one index briefly and report what it delivered, or ``None``.

    OpenCV device names are not exposed by the cross-platform API, so devices
    are identified by index; a friendly name can be attached later by the UI.
    """
    camera = OpenCVCamera(replace(profile or CameraProfile(), device_index=index))
    try:
        camera.open()
        return CameraDevice(index=index, resolution=camera.resolution)
    except CameraError:
        return None
    finally:
        camera.close()


def enumerate_cameras(
    max_index: int = DEFAULT_MAX_INDEX,
    probe: DeviceProbe = probe_device,
) -> list[CameraDevice]:
    """Probe indices ``0..max_index`` and return the devices that responded."""
    return [device for index in range(max_index + 1) if (device := probe(index)) is not None]


def require_camera(
    max_index: int = DEFAULT_MAX_INDEX,
    probe: DeviceProbe = probe_device,
) -> CameraDevice:
    """First available device, or a clear error explaining that there is none."""
    devices = enumerate_cameras(max_index=max_index, probe=probe)
    if not devices:
        raise NoCameraFoundError(
            f"no webcam responded on device indices 0..{max_index}; "
            "check that a camera is connected and not in use by another application"
        )
    return devices[0]
