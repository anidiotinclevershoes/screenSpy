"""Camera configuration: what we ask a device for, and what we accept back.

Kept free of OpenCV calls so the negotiation rules are testable without
hardware. The only hardware-specific knowledge here is the backend name.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from screenspy.errors import UnsupportedResolutionError
from screenspy.imaging.geometry import Size

#: What V1 asks a webcam for. It is a request, not an assumption: whatever the
#: device actually delivers becomes the working resolution.
DEFAULT_RESOLUTION = Size(1920, 1080)

#: MJPG is what lets most USB webcams deliver 1080p at a usable frame rate;
#: without it many devices silently fall back to 5-10 fps YUY2.
DEFAULT_FOURCC = "MJPG"

BACKENDS = ("auto", "dshow", "msmf", "v4l2", "avfoundation")


class ResolutionOutcome(Enum):
    """How a device responded to the requested capture mode."""

    EXACT = "exact"
    HIGHER = "higher"
    LOWER = "lower"


@dataclass(frozen=True)
class CameraProfile:
    """A reusable description of how to open one camera.

    Multiple profiles may coexist (different cameras, or the same camera in a
    different mode); nothing here is global state.
    """

    device_index: int = 0
    name: str | None = None
    requested_resolution: Size | None = DEFAULT_RESOLUTION
    fourcc: str | None = DEFAULT_FOURCC
    backend: str = "auto"
    warmup_frames: int = 5
    strict_resolution: bool = False

    def __post_init__(self) -> None:
        if self.device_index < 0:
            raise ValueError(f"device_index must be >= 0, got {self.device_index}")
        if self.backend not in BACKENDS:
            raise ValueError(f"unknown backend {self.backend!r}; expected one of {BACKENDS}")
        if self.fourcc is not None and len(self.fourcc) != 4:
            raise ValueError(f"fourcc must be 4 characters, got {self.fourcc!r}")
        if self.warmup_frames < 0:
            raise ValueError("warmup_frames must be >= 0")

    @property
    def label(self) -> str:
        return self.name or f"camera {self.device_index}"

    def with_resolution(self, resolution: Size | None) -> CameraProfile:
        from dataclasses import replace

        return replace(self, requested_resolution=resolution)


def evaluate_resolution(
    requested: Size | None,
    actual: Size,
    *,
    strict: bool = False,
    label: str = "camera",
) -> ResolutionOutcome:
    """Compare the negotiated capture mode against what was requested.

    Webcams frequently accept a resolution request and quietly deliver
    something else. V1 works with whatever it actually got, but says so; with
    ``strict`` the mismatch is an error instead.
    """
    if requested is None or requested == actual:
        return ResolutionOutcome.EXACT
    if strict:
        raise UnsupportedResolutionError(
            f"{label} delivered {actual} after {requested} was requested"
        )
    return ResolutionOutcome.HIGHER if actual.pixels > requested.pixels else ResolutionOutcome.LOWER
