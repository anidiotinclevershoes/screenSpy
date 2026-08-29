# AGENTS.md — ScreenSpy

Read this before changing anything. It is the standing brief for every Devin
agent on this project.

## What ScreenSpy is (V1 contract)

Hotkey → freeze/capture webcam image → select monitor region → OCR locally →
copy text to clipboard.

V1 targets exactly: Windows, one 1080p webcam, one physical monitor in view of
that webcam, local processing only.

## V1 non-goals (do not build these)

No cloud, no login/accounts, no database, no capture history, no AI/LLM, no
automatic monitor detection, no highlighted-text detection, no multi-monitor
capture, no telemetry, no installer/update infrastructure, no UI polish work.

Manual calibration is preferred over clever automatic detection in V1.

## Engineering principles

- Reliability before cleverness; deterministic methods before AI.
- Prove before building; reuse before creating new code.
- One component owns one responsibility; no parallel implementations of the
  same behaviour.
- TDD / behaviour-first where practical. Every real-world failure should
  eventually become a regression fixture.
- New smart behaviour must keep the reliable manual fallback underneath.
- No big-bang rewrites once something works.
- Privacy by architecture: frames are not persisted unless the user explicitly
  saves one; no captured text or imagery leaves the machine.
- If a simpler and a more complex approach work equally well, take the simpler.

## Architecture boundaries

One responsibility per module, under `src/screenspy/`:

| Module | Responsibility |
| --- | --- |
| `camera/` | device discovery, capture profiles, opening cameras, reading frames |
| `imaging/` | `Frame`, resolution-independent geometry, pure transforms |
| `calibration/` | screen profile data (perspective correction not implemented yet) |
| `selection/` | choosing the region of a frame to read |
| `ocr/` | the OCR provider seam (no engine wired up yet) |
| `textproc/` | deterministic clean-up of recognized text |
| `output/` | clipboard and other sinks |
| `ui/` | Tk preview window |
| `cli.py` | `screenspy devices | preview | capture` |

Dependency direction is one way: `ui`/`cli` → everything; `camera` → `imaging`;
nothing depends on `ocr` internals. The OCR provider receives an
already-corrected, already-cropped `Frame` and knows nothing about cameras,
calibration, or which monitor the pixels came from.

## Resolution and future 4K / multi-screen constraint

- Never hard-code 1920×1080. 1080p is a *request* (`CameraProfile`); the
  working resolution is measured from a decoded frame.
- All regions and calibration corners are stored normalized (0..1), so they
  stay valid if the camera later runs at 4K.
- A calibrated monitor is a `ScreenProfile`; several may coexist later.
- Preview images may be downscaled; the captured still and anything sent to OCR
  must stay at native resolution.

Do not implement multi-monitor support. Just do not block it.

## Commands

```bash
python -m venv .venv && .venv/bin/pip install -e ".[dev]"   # Windows: .venv\Scripts\pip
pytest                     # unit tests; hardware tests excluded by default
pytest -m hardware         # requires a real webcam, run on the target machine
ruff check . && ruff format --check .
screenspy devices          # list webcams
screenspy preview          # live preview + freeze
screenspy capture --output still.png
screenspy --synthetic preview   # no webcam needed (generated test pattern)
```

## Testing rules

- CI must never require a webcam. Hardware tests live in `tests/hardware/` and
  are marked `hardware` (deselected by default via `pyproject.toml`).
- The `SyntheticCamera` and the generated-video capture tests exist so the real
  code paths can be exercised on machines without a camera. Use them instead of
  weakening the production code for testability.
- OCR regression fixtures go in `tests/fixtures/ocr/` — see the README there.

## Working conventions for agents

- Workflow: inspect → decide → implement → test → report.
- Future Devin agents use Batman villain names (this foundation was The
  Riddler). Say who you are in your report.
- Keep workstreams meaningful: V1 should take roughly 6–10 of them, not dozens
  of micro-tasks.
- In every completion report, in plain English: what you found, what you built,
  the resulting architecture, validation actually run, what you deliberately
  did not build, discoveries/risks, genuine tech debt, and any genuinely
  independent work another agent could safely pick up in parallel.
- Do not parallelize tightly coupled implementation just to look busy.
- Record real-world discoveries (especially Windows/webcam quirks) in
  `docs/KNOWN_DISCOVERIES.md`.
