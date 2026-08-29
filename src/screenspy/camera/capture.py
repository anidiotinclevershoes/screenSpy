"""Opening a camera and getting real frames out of it."""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

import cv2

from screenspy.camera.profile import CameraProfile, ResolutionOutcome, evaluate_resolution
from screenspy.errors import CameraOpenError, CameraReadError
from screenspy.imaging.frame import Frame
from screenspy.imaging.geometry import Size

_BACKEND_FLAGS = {
    "auto": getattr(cv2, "CAP_ANY", 0),
    "dshow": getattr(cv2, "CAP_DSHOW", 700),
    "msmf": getattr(cv2, "CAP_MSMF", 1400),
    "v4l2": getattr(cv2, "CAP_V4L2", 200),
    "avfoundation": getattr(cv2, "CAP_AVFOUNDATION", 1200),
}


@runtime_checkable
class Camera(Protocol):
    """What the rest of the pipeline is allowed to know about a camera."""

    @property
    def profile(self) -> CameraProfile: ...

    @property
    def is_open(self) -> bool: ...

    @property
    def resolution(self) -> Size: ...

    def open(self) -> None: ...

    def read(self) -> Frame: ...

    def close(self) -> None: ...


class VideoCaptureLike(Protocol):
    """The slice of ``cv2.VideoCapture`` this module depends on."""

    def isOpened(self) -> bool: ...  # noqa: N802 - mirrors the OpenCV API

    def read(self) -> tuple[bool, Any]: ...

    def set(self, prop_id: int, value: float) -> bool: ...

    def release(self) -> None: ...


def _default_capture_factory(index: int, backend_flag: int) -> VideoCaptureLike:
    return cv2.VideoCapture(index, backend_flag)


def fourcc_code(fourcc: str) -> int:
    """Encode a fourcc string. The helper moved onto ``VideoWriter`` in OpenCV 5."""
    encode = getattr(cv2, "VideoWriter_fourcc", None) or cv2.VideoWriter.fourcc
    return int(encode(*fourcc))


class OpenCVCamera:
    """A single webcam, opened through OpenCV.

    The resolution it reports is measured from a real frame rather than read
    back from the driver: several webcams accept a resolution request, report
    it back happily, and then deliver something else entirely.
    """

    def __init__(self, profile: CameraProfile | None = None, capture_factory=None) -> None:
        self._profile = profile or CameraProfile()
        self._capture_factory = capture_factory or _default_capture_factory
        self._capture: VideoCaptureLike | None = None
        self._resolution: Size | None = None
        self._outcome: ResolutionOutcome | None = None

    @property
    def profile(self) -> CameraProfile:
        return self._profile

    @property
    def is_open(self) -> bool:
        return self._capture is not None

    @property
    def resolution(self) -> Size:
        if self._resolution is None:
            raise CameraOpenError(f"{self._profile.label} is not open")
        return self._resolution

    @property
    def resolution_outcome(self) -> ResolutionOutcome | None:
        return self._outcome

    def open(self) -> None:
        if self.is_open:
            return
        backend_flag = _BACKEND_FLAGS[self._profile.backend]
        capture = self._capture_factory(self._profile.device_index, backend_flag)
        if capture is None or not capture.isOpened():
            if capture is not None:
                capture.release()
            raise CameraOpenError(
                f"could not open {self._profile.label} "
                f"(device index {self._profile.device_index}); "
                "it may be unplugged or in use by another application"
            )
        self._capture = capture
        try:
            self._configure(capture)
            frame = self._read_first_frame()
        except Exception:
            self.close()
            raise
        self._resolution = frame.size
        self._outcome = evaluate_resolution(
            self._profile.requested_resolution,
            frame.size,
            strict=self._profile.strict_resolution,
            label=self._profile.label,
        )

    def _configure(self, capture: VideoCaptureLike) -> None:
        profile = self._profile
        if profile.fourcc:
            capture.set(cv2.CAP_PROP_FOURCC, fourcc_code(profile.fourcc))
        if profile.requested_resolution is not None:
            capture.set(cv2.CAP_PROP_FRAME_WIDTH, profile.requested_resolution.width)
            capture.set(cv2.CAP_PROP_FRAME_HEIGHT, profile.requested_resolution.height)

    def _read_first_frame(self) -> Frame:
        """Read past the warm-up frames many webcams emit black or half-exposed."""
        attempts = max(1, self._profile.warmup_frames)
        last_error: CameraReadError | None = None
        frame: Frame | None = None
        for _ in range(attempts):
            try:
                frame = self.read()
            except CameraReadError as error:
                last_error = error
        if frame is None:
            raise last_error or CameraReadError(f"{self._profile.label} delivered no frames")
        return frame

    def read(self) -> Frame:
        if self._capture is None:
            raise CameraReadError(f"{self._profile.label} is not open")
        ok, image = self._capture.read()
        if not ok or image is None:
            raise CameraReadError(
                f"{self._profile.label} returned no frame; the device may have been disconnected"
            )
        return Frame(image=image, source_id=self._profile.label)

    def close(self) -> None:
        if self._capture is not None:
            self._capture.release()
        self._capture = None
        self._resolution = None
        self._outcome = None

    def __enter__(self) -> OpenCVCamera:
        self.open()
        return self

    def __exit__(self, *_exc_info: object) -> None:
        self.close()


def capture_still(camera: Camera, settle_frames: int = 2) -> Frame:
    """Freeze a full-resolution still frame.

    The still is taken from the native capture stream and copied out of the
    driver's buffer, so it is never the downscaled preview image.
    """
    if not camera.is_open:
        camera.open()
    frame = camera.read()
    for _ in range(max(0, settle_frames)):
        frame = camera.read()
    return frame.copy()
