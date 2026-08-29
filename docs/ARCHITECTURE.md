# Architecture

## The pipeline

```
webcam ──► Frame ──► [calibration: perspective correct] ──► [selection: crop]
                                                                   │
                                                                   ▼
 clipboard ◄── [textproc: clean up] ◄── [ocr: recognize] ◄── corrected Frame
```

Only the first arrow is implemented. Every later stage exists as a thin
interface plus, where it costs nothing, a trivial implementation
(`WholeFrameSelector`, `MemoryClipboard`), so the pipeline can be wired end to
end before the interesting parts exist.

## Modules

### `imaging/` — the shared vocabulary

- `Frame`: a BGR image plus `source_id` and `captured_at`. Its `size` comes
  from the array, so no stage can assume a resolution.
- `geometry`: `Size`, `NormalizedPoint`, `NormalizedRect`, `Quad`. Regions and
  corners are normalized 0..1, which is what makes a 1080p-calibrated screen
  still correct at 4K.
- `transform`: `crop`, `resize`, `fit_preview`. Pure functions; `fit_preview`
  only ever downscales, and only the preview uses it.

### `camera/` — the only module that talks to hardware

- `CameraProfile`: an immutable request — device index, resolution, fourcc,
  backend, warm-up frames, strict mode. Profiles are values, not global state,
  so several cameras or several modes can coexist.
- `evaluate_resolution`: separates "what we asked for" from "what we got".
  Webcams substitute modes constantly; V1 accepts the substitute and says so,
  or fails loudly under `strict_resolution`.
- `OpenCVCamera`: opens a device through an injectable capture factory, applies
  the profile, reads past warm-up frames, and **measures resolution from a
  decoded frame** rather than trusting the driver's property read-back.
- `enumerate_cameras`: OpenCV has no enumeration API, so discovery probes
  indices 0..N through an injectable probe.
- `SyntheticCamera`: same protocol, generated frames. Lets the UI, CLI and
  tests run with no hardware.

Everything downstream depends on the `Camera` protocol (`open`, `read`,
`close`, `resolution`, `is_open`), never on OpenCV.

### `calibration/` — where the screen is, and how to flatten it

`ScreenProfile` = a name, four normalized corners (`Quad`), and an optional
output size (`None` means "derive it from the frame"). Serializable, so
profiles can be saved later.

`rectify(frame, profile)` resolves those normalized corners against the frame's
actual size, then runs `cv2.getPerspectiveTransform` /`cv2.warpPerspective` and
returns a derived `Frame` holding the flat, front-on screen. Because the
corners are normalized, one calibration rectifies a 1080p and a 4K view of the
same scene; only the output pixel count changes. Each output edge is sized from
the longer of the two source edges it came from, so detail on the near side of
the screen is not thrown away.

`Quad` rejects selections that do not describe a monitor — coincident corners,
collinear points, self-crossing or non-convex order, near-zero area — with a
plain-English `ImageError` rather than a silently warped image.

### `selection/`, `ocr/`, `textproc/`, `output/`

Protocols with the smallest useful surface:

- `RegionSelector.select(frame) -> NormalizedRect`
- `OcrProvider.recognize(frame) -> OcrResult`
- `normalize_ocr_text(text) -> str`
- `ClipboardSink.copy_text(text)`

`NotConfiguredOcrProvider` raises rather than returning empty text, so a
missing engine can never look like a blank screen.

### `ui/` and `cli.py`

`PreviewApp` (Tk) drives one camera: live preview, freeze, resume, optional
save. On freeze it stores the full-resolution `Frame` and calls `on_capture` —
that callback is the hand-off point for the selection stage.

"Calibrate screen…" opens `CalibrationWindow` on the frozen frame. Four clicks
in any order become a `ScreenProfile`; the clicks land on a downscaled view but
are stored normalized, so the rectified image is computed from the native-
resolution still. The flattened screen appears beneath the frame.

The CLI is three verbs: `devices`, `preview`, `capture`.

## Rules that keep 4K and multi-screen possible

1. Resolution is measured, never assumed; `Frame.size` is the only authority.
2. Coordinates crossing a stage boundary are normalized, not pixels.
3. A calibrated screen is a value object, so a list of them is a trivial change.
4. OCR receives a corrected, cropped frame and no context about its origin.
5. Preview scaling is a display concern and never touches the captured still.

## Error handling

All failures derive from `ScreenSpyError` (`errors.py`): `CameraOpenError`
(device busy/absent), `CameraReadError` (opened but no frames — typically a
mid-session disconnect), `UnsupportedResolutionError`, `OcrNotConfiguredError`,
`ClipboardError`. Nothing returns a sentinel or an empty result to paper over a
failure; the CLI turns them into a message and a non-zero exit code, the UI
into a status line and a dialog.

## Dependencies

`numpy`, `opencv-python-headless`, `pillow`, plus stdlib `tkinter`. Dev adds
`pytest` and `ruff`. OpenCV is headless because the UI is Tk; nothing needs
`cv2.imshow` or Qt.
