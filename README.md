# ScreenSpy

Read text off a screen your computer cannot see. A webcam points at a monitor
(a work laptop, a locked-down VDI session, a machine you cannot copy from);
ScreenSpy freezes a frame, you pick the region, it OCRs it locally and puts the
text on your clipboard.

Everything happens on your machine. No cloud, no account, no capture history.

**Status: early.** Working today: discover webcams, open one at 1080p, preview
it live, freeze a full-resolution still, mark the monitor's four corners on
that still, and get back a flat, front-on image of the screen. Region
selection, OCR and clipboard output are defined boundaries with no
implementation yet — see `docs/V1_SCOPE.md`.

## Requirements

- Windows 10/11 (Linux/macOS work for development)
- Python 3.10+
- A USB webcam, ideally 1080p

## Setup

```powershell
git clone https://github.com/anidiotinclevershoes/screenspy.git
cd screenspy
python -m venv .venv
.venv\Scripts\pip install -e ".[dev]"
```

On Linux/macOS use `.venv/bin/pip` instead.

## Use

```bash
screenspy devices                          # which webcams respond, and at what resolution
screenspy preview                          # live preview; capture a still, then calibrate the screen
screenspy capture --output still.png       # one full-resolution still, no UI
screenspy --synthetic preview              # generated test pattern; no webcam required
```

Useful options: `--device 1` (pick a camera), `--resolution 1280x720`,
`--backend dshow|msmf` (Windows capture backend), `--strict-resolution` (fail
instead of accepting a mode the camera substituted).

In the preview window, "Capture still" freezes the frame and "Calibrate
screen..." lets you click the monitor's four corners in any order; the
perspective-corrected screen appears below. The corners are stored as fractions
of the frame, so the same calibration works on a higher-resolution frame of the
same view.

Nothing is written to disk unless you ask for it (`capture --output`, or
"Save still..." in the preview window).

## Tests

```bash
pytest                # unit tests, no webcam needed
pytest -m hardware    # only on a machine with a webcam attached
ruff check . && ruff format --check .
```

## Docs

- `docs/ARCHITECTURE.md` — module boundaries and how the pipeline fits together
- `docs/V1_SCOPE.md` — what V1 is and is not
- `docs/KNOWN_DISCOVERIES.md` — webcam/Windows behaviour learned the hard way
- `AGENTS.md` — the brief for agents working on this repo
