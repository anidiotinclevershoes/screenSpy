# V1 scope

## The contract

Hotkey → freeze/capture webcam image → select monitor region → OCR locally →
copy text to clipboard.

Assumptions V1 is allowed to make: Windows, one 1080p webcam, one monitor in
view of that camera, everything local.

## Built

- Webcam discovery by index probing, with resolution reported per device.
- `CameraProfile` capture configuration: resolution request, MJPG fourcc,
  backend choice, warm-up frames, strict/lenient resolution handling.
- Opening a camera, measuring what it actually delivers, and failing loudly
  when it is absent, busy, or silent.
- Live preview window with freeze, resume and optional save.
- Full-resolution still capture exposed as a `Frame` to the next stage.
- Manual four-corner monitor calibration on the frozen frame, stored as a
  normalized `ScreenProfile`, with clear rejection of degenerate selections.
- Perspective correction producing a flat, front-on screen image at the
  frame's native detail.
- Synthetic camera and generated-video tests so all of the above runs without
  hardware.

## Not built yet, but in V1

| Stage | State |
| --- | --- |
| Region selection UI | protocol + trivial selectors |
| OCR engine (local, e.g. Tesseract/WinRT OCR) | provider seam only |
| Text clean-up | whitespace normalization only |
| Clipboard output | implemented (`TkClipboard`) but not yet wired to OCR |
| Global hotkey | not started |

## Explicitly not in V1

Cloud anything. Accounts/authentication. A database or capture history. AI/LLM
or vision models. Automatic monitor detection. Highlighted-text detection.
Multi-monitor capture. 4K-specific work. Telemetry of any kind. Installers and
auto-update. UI polish beyond what is needed to aim a camera.

## Privacy stance

Frames live in memory. Nothing is written to disk unless the user asks
(`capture --output`, or "Save still…"). No text or imagery is transmitted or
logged anywhere.

## Definition of done for V1

A user presses a hotkey, sees the frozen webcam view of their monitor, drags a
box around some text, and the text is on their clipboard within a couple of
seconds — with no network access and no configuration beyond a one-time manual
calibration.
