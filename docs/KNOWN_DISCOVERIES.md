# Known discoveries

Real things learned while building ScreenSpy. Add to this as you hit them, and
mark whether something was **verified here** or is a **working assumption**
still to be confirmed on real hardware.

## OpenCV has no camera enumeration API — verified

`cv2` exposes no way to list devices or read their names cross-platform. The
only portable discovery is opening indices in turn and seeing which respond
(`camera/devices.py`). Consequences:

- Probing is slow-ish (each index opens and reads a frame) and can briefly
  light up the camera LED.
- Devices are identified by index only. Index order is not guaranteed stable
  across reboots or replugs, so a saved profile should be re-validated on load.
- Friendly device names need a platform API (Windows: DirectShow/WinRT device
  enumeration, e.g. via `pygrabber`) — not pulled in for this workstream.

## The driver's reported resolution cannot be trusted — working assumption

`CAP_PROP_FRAME_WIDTH/HEIGHT` read-back is widely reported to echo the
requested value even when the device delivers something else. `OpenCVCamera`
therefore measures resolution from a decoded frame instead. This costs one
frame at open time and removes a whole class of "why is my OCR blurry"
mysteries. Confirm on the target webcam and record the result here.

## MJPG matters for 1080p over USB — working assumption

Uncompressed YUY2 at 1080p exceeds practical USB 2.0 bandwidth, so many
webcams silently drop to ~5 fps unless MJPG is requested. `CameraProfile`
requests MJPG by default. If a specific camera behaves worse with MJPG, set
`fourcc=None` in its profile rather than changing the default.

## Windows capture backends — working assumption, untested here

OpenCV can open Windows cameras through DirectShow (`--backend dshow`) or Media
Foundation (`--backend msmf`). They differ in which resolutions they expose and
how quickly they open; MSMF has a reputation for slow first opens. Both are
selectable per profile so a bad default never blocks a user. Record which one
works best on the reference camera once tested.

## Cameras need warm-up frames — working assumption

The first frames after opening are frequently black or badly exposed while
auto-exposure settles. `CameraProfile.warmup_frames` (default 5) reads past
them at open, and `capture_still` reads a couple more before freezing.

## The Tk clipboard must be flushed before exit — working assumption

On Windows, clipboard contents set by a Tk app can be lost when the process
exits. `TkClipboard` calls `update()` after appending; if text still fails to
survive, the fallback is to keep the Tk root alive briefly or use a native
clipboard call.

## Development environment has no camera — verified

The Devin build box is Linux with no `/dev/video*` device, so no real webcam
frame has ever passed through this code. Everything hardware-adjacent was
proven with `SyntheticCamera` and with real `cv2.VideoCapture` decoding of
generated MJPG video files. The `pytest -m hardware` suite exists for the first
person with a webcam to run — do that before trusting any of the assumptions
above.
