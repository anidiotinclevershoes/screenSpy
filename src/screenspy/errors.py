"""Error hierarchy shared by every ScreenSpy component.

Failures are always raised, never swallowed: a silent failure in the capture
path is indistinguishable from a bad camera aim, which makes the tool
untrustworthy.
"""


class ScreenSpyError(Exception):
    """Base class for all ScreenSpy errors."""


class CameraError(ScreenSpyError):
    """Base class for camera/device failures."""


class NoCameraFoundError(CameraError):
    """No usable capture device was discovered."""


class CameraOpenError(CameraError):
    """The requested device exists but could not be opened (busy/permissions)."""


class CameraReadError(CameraError):
    """The device is open but did not deliver a usable frame."""


class UnsupportedResolutionError(CameraError):
    """The device refused the requested capture mode and strict mode is on."""


class ImageError(ScreenSpyError):
    """Invalid image/geometry input."""


class OcrNotConfiguredError(ScreenSpyError):
    """An OCR provider was requested before one has been plugged in."""


class ClipboardError(ScreenSpyError):
    """The clipboard could not be written."""
