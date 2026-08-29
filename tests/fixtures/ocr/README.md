# OCR regression corpus

Empty on purpose. When OCR lands, every real-world failure becomes a fixture
here rather than a bug fixed by feel.

## How to add a case

1. Save the captured image that failed as `<short-name>.png` — the corrected,
   cropped image handed to the OCR provider, not the raw camera frame.
2. Save the text you expected as `<short-name>.expected.txt`.
3. Optionally add `<short-name>.json` with notes: camera, lighting, monitor,
   font size, what went wrong.
4. Add the case to the OCR regression test, which will iterate this directory.

## Rules

- Images must contain nothing private: use scratch text you are happy to commit
  to a public repo. Never commit a capture of real work content.
- Keep them small (crop to the region that matters).
- A fixture is a permanent contract: never edit an expectation to make a test
  pass. Either the engine improved (update deliberately, in its own commit) or
  it regressed.
